from __future__ import annotations

import base64
import contextlib
import io
import json
import os
import pathlib
import struct
import tempfile
import unittest
import uuid
from types import SimpleNamespace
from unittest.mock import patch

from app import worker_credentials as credentials
from app import worker_protocol
from packaging.linux import worker_helper


def public_key(seed: bytes = b"k" * 32) -> str:
    blob = struct.pack(">I", 11) + b"ssh-ed25519" + struct.pack(">I", 32) + seed
    return "ssh-ed25519 " + base64.b64encode(blob).decode("ascii")


class WorkerCredentialTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        gid = os.getgid()
        self.store = credentials.CredentialStore(
            root=self.temp.name, root_uid=os.getuid(), root_gid=gid, service_gid=gid,
        )
        self.store.ensure_layout()
        self.store.create_identity_marker(os.getuid(), gid)

    def test_key_requires_one_well_formed_ed25519_public_key(self):
        normalized, fingerprint = credentials.validate_ed25519_public_key(public_key())
        self.assertEqual(normalized, public_key())
        self.assertTrue(fingerprint.startswith("SHA256:"))
        for invalid in (
            "ssh-rsa abc",
            public_key() + " comment",
            "ssh-ed25519 !!!",
            "ssh-ed25519 " + base64.b64encode(b"not-an-ssh-key").decode(),
        ):
            with self.subTest(invalid=invalid[:30]):
                with self.assertRaises(credentials.CredentialError):
                    credentials.validate_ed25519_public_key(invalid)

    def test_forced_key_uses_restrict_fixed_command_and_server_id(self):
        credential_id = str(uuid.uuid4())
        line = credentials.forced_key_line(
            public_key(), credential_id,
            "/opt/Compute Relay/runtime/bin/python3",
            "/opt/Compute Relay/app/worker_protocol.py",
        )
        self.assertTrue(line.startswith("restrict,command=\""))
        self.assertIn(" -B ", line)
        self.assertIn("--credential-id " + credential_id, line)
        self.assertIn("ssh-ed25519 ", line)
        self.assertTrue(line.endswith("compute-relay:" + credential_id))
        self.assertNotIn("shell", line)
        with self.assertRaises(credentials.CredentialError):
            credentials.forced_key_line(public_key(), "../../etc/passwd", "python3", "worker_protocol.py")

    def test_add_is_idempotent_grants_status_only_and_revoke_removes_key_and_record(self):
        runtime = "/opt/Compute Relay/runtime/bin/python3"
        dispatcher = "/opt/Compute Relay/app/worker_protocol.py"
        added = self.store.add_credential(public_key(), runtime=runtime, dispatcher=dispatcher)
        self.assertTrue(added["created"])
        self.assertEqual(added["grants"], ["worker.status"])
        record = self.store.load_credential(added["credential_id"])
        self.assertEqual(record["host_id"], added["host_id"])
        self.assertEqual(record["fingerprint"], added["fingerprint"])
        self.assertEqual(record["grants"], ["worker.status"])
        second_add = self.store.add_credential(public_key(), runtime=runtime, dispatcher=dispatcher)
        self.assertFalse(second_add["created"])
        self.assertEqual(second_add["credential_id"], added["credential_id"])
        lines = self.store.authorized_keys.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 1)
        self.assertIn("restrict,command=", lines[0])
        self.assertIsNotNone(self.store.load_credential(added["credential_id"]))
        self.assertEqual(self.store.revoke_credential(
            added["credential_id"], runtime=runtime, dispatcher=dispatcher,
        ), {"credential_id": added["credential_id"], "revoked": True})
        self.assertIsNone(self.store.load_credential(added["credential_id"]))
        self.assertEqual(self.store.authorized_keys.read_text(encoding="utf-8"), "")
        self.assertFalse(self.store.revoke_credential(
            added["credential_id"], runtime=runtime, dispatcher=dispatcher,
        )["revoked"])

    def test_revoke_retries_after_key_was_removed_before_registry_cleanup(self):
        runtime = "/runtime/python3"
        dispatcher = "/app/worker_protocol.py"
        added = self.store.add_credential(public_key(), runtime=runtime, dispatcher=dispatcher)
        # Simulate a crash after removing the key but before deleting its registry record.
        self.store._write_keys([])
        result = self.store.revoke_credential(added["credential_id"], runtime=runtime, dispatcher=dispatcher)
        self.assertTrue(result["revoked"])
        self.assertIsNone(self.store.load_credential(added["credential_id"]))

    def test_registry_and_authorized_keys_are_root_managed_and_not_service_writable(self):
        cred_info = self.store.credentials_file.stat()
        key_info = self.store.authorized_keys.stat()
        ssh_info = self.store.ssh_dir.stat()
        self.assertEqual(cred_info.st_uid, os.getuid())
        self.assertEqual(cred_info.st_gid, os.getgid())
        self.assertEqual(cred_info.st_mode & 0o777, 0o640)
        self.assertEqual(key_info.st_mode & 0o777, 0o600)
        self.assertEqual(ssh_info.st_mode & 0o777, 0o700)
        self.assertEqual(self.store.lock_file.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.store.identity_file.stat().st_mode & 0o777, 0o640)

    def test_identity_marker_is_root_owned_and_rejects_uid_or_gid_mismatch(self):
        self.store.validate_identity_marker(os.getuid(), os.getgid())
        marker = {"version": 1, "uid": os.getuid() + 1, "gid": os.getgid()}
        self.store.identity_file.write_text(json.dumps(marker), encoding="utf-8")
        with self.assertRaises(credentials.CredentialError):
            self.store.validate_identity_marker(os.getuid(), os.getgid())

    def test_symlink_and_unsafe_mode_state_fail_closed(self):
        target = pathlib.Path(self.temp.name) / "target"
        target.write_text("must stay", encoding="utf-8")
        self.store.credentials_file.unlink()
        self.store.credentials_file.symlink_to(target)
        with self.assertRaises((credentials.CredentialError, OSError)):
            self.store.load_credential(str(uuid.uuid4()))
        self.store.credentials_file.unlink()
        self.store.ensure_layout()
        self.store.authorized_keys.unlink()
        self.store.authorized_keys.symlink_to(target)
        with self.assertRaises(credentials.CredentialError):
            self.store.load_credential(str(uuid.uuid4()))
        self.store.authorized_keys.unlink()
        self.store.ensure_layout()
        os.chmod(self.store.credentials_file, 0o666)
        with self.assertRaises(credentials.CredentialError):
            self.store.load_credential(str(uuid.uuid4()))
        self.assertEqual(target.read_text(encoding="utf-8"), "must stay")

    def test_unmanaged_authorized_key_is_rejected(self):
        self.store.authorized_keys.write_text(public_key() + " unmanaged\n", encoding="utf-8")
        with self.assertRaises(credentials.CredentialError):
            self.store.validate_key_bindings(runtime="/runtime/python3", dispatcher="/app/worker_protocol.py")

    def test_helper_frame_is_bounded_closed_and_rejects_paths_and_identity_claims(self):
        valid = json.dumps({"action": "credential-add", "public_key": public_key()}).encode() + b"\n"
        self.assertEqual(credentials.parse_helper_frame(valid)["action"], "credential-add")
        for frame in (
            valid[:-1], valid + b"\n", valid[:-1] + b"\r\n",
            b'{"action":"credential-add","action":"credential-revoke"}\n',
            json.dumps({"action": "credential-revoke", "credential_id": str(uuid.uuid4()), "path": "/tmp/x"}).encode() + b"\n",
            json.dumps({"action": "credential-add", "public_key": public_key(), "host_id": str(uuid.uuid4())}).encode() + b"\n",
            b'{"action":"credential-add","public_key":"x","x":' + b"[" * 33 + b"0" + b"]" * 33 + b"}\n",
            b"[" * 1000 + b"0" + b"]" * 1000 + b"\n",
            b"x" * (credentials.MAX_HELPER_FRAME + 1),
        ):
            with self.subTest(length=len(frame)):
                with self.assertRaises(credentials.CredentialError):
                    credentials.parse_helper_frame(frame)

    def test_mismatched_existing_group_or_user_is_refused_without_repair(self):
        wrong_group = SimpleNamespace(gr_gid=1001, gr_mem=[])
        with patch.object(worker_helper.grp, "getgrnam", return_value=wrong_group), \
             patch.object(worker_helper, "run") as run:
            with self.assertRaisesRegex(RuntimeError, "mismatched compute-relay group"):
                worker_helper._relay_group()
            run.assert_not_called()

        group = SimpleNamespace(gr_gid=995, gr_mem=[])
        user = SimpleNamespace(pw_uid=500, pw_gid=995, pw_dir="/home/other", pw_shell="/bin/bash")
        with patch.object(worker_helper.grp, "getgrnam", return_value=group), \
             patch.object(worker_helper.pwd, "getpwnam", return_value=user), \
             patch.object(worker_helper, "run") as run:
            with self.assertRaisesRegex(RuntimeError, "mismatched compute-relay account"):
                worker_helper._relay_user(group)
            run.assert_not_called()

    def test_existing_identity_must_be_locked_and_have_no_supplementary_groups(self):
        group = SimpleNamespace(gr_gid=995, gr_mem=[])
        user = SimpleNamespace(pw_uid=500, pw_gid=995, pw_dir="/var/lib/compute-relay", pw_shell="/bin/sh")
        locked = SimpleNamespace(returncode=0, stdout="compute-relay L 1970-01-01 0 99999 7 -1\n")
        with patch.object(worker_helper.pwd, "getpwnam", return_value=user), \
             patch.object(worker_helper.os, "getgrouplist", return_value=[995]), \
             patch.object(worker_helper.subprocess, "run", return_value=locked):
            self.assertIs(worker_helper._relay_user(group), user)
        with patch.object(worker_helper.pwd, "getpwnam", return_value=user), \
             patch.object(worker_helper.os, "getgrouplist", return_value=[995, 27]), \
             patch.object(worker_helper.subprocess, "run", return_value=locked):
            with self.assertRaisesRegex(RuntimeError, "supplementary groups"):
                worker_helper._relay_user(group)

    def test_partial_existing_identity_is_not_repaired(self):
        group = SimpleNamespace(gr_gid=995, gr_mem=[])
        with patch.object(worker_helper.grp, "getgrnam", return_value=group), \
             patch.object(worker_helper.pwd, "getpwnam", side_effect=KeyError("missing")), \
             patch.object(worker_helper, "run") as run:
            with self.assertRaisesRegex(RuntimeError, "incomplete or unrelated"):
                worker_helper.ensure_relay_identity("/runtime/python3", "/app/worker_protocol.py")
            run.assert_not_called()

    def test_fixed_helper_actions_add_and_revoke_credentials(self):
        class Stdin:
            def __init__(self, frame):
                self.buffer = io.BytesIO(frame)

        runtime = pathlib.Path("/runtime/python3")
        app = pathlib.Path("/package/app/relay_app.py")
        with patch.object(worker_helper.os, "geteuid", return_value=0), \
             patch.object(worker_helper, "_relay_group", return_value=SimpleNamespace(gr_gid=os.getgid())), \
             patch.object(worker_helper, "_relay_user", return_value=SimpleNamespace(pw_uid=os.getuid())), \
             patch.object(worker_helper.grp, "getgrnam", return_value=SimpleNamespace(gr_gid=os.getgid())), \
             patch.object(worker_helper, "relay_store", return_value=self.store), \
             patch.object(worker_helper, "trusted_install", return_value=(runtime, app)), \
             patch.object(worker_helper, "validate_runtime", return_value=runtime), \
             patch.object(worker_helper, "validate_protocol_script", return_value=pathlib.Path("/package/app/worker_protocol.py")):
            add_frame = json.dumps({"action": "credential-add", "public_key": public_key()}).encode() + b"\n"
            with patch.object(worker_helper.sys, "argv", ["helper", "credential-add"]), \
                 patch.object(worker_helper.sys, "stdin", Stdin(add_frame)), \
                 contextlib.redirect_stdout(io.StringIO()) as output:
                worker_helper.main()
            response = json.loads(output.getvalue())
            self.assertTrue(response["ok"])
            credential_id = response["credential_id"]
            revoke_frame = json.dumps({"action": "credential-revoke", "credential_id": credential_id}).encode() + b"\n"
            with patch.object(worker_helper.sys, "argv", ["helper", "credential-revoke"]), \
                 patch.object(worker_helper.sys, "stdin", Stdin(revoke_frame)), \
                 contextlib.redirect_stdout(io.StringIO()) as output:
                worker_helper.main()
            self.assertTrue(json.loads(output.getvalue())["revoked"])
        self.assertIsNone(self.store.load_credential(credential_id))

    def test_protocol_authorization_uses_registry_grants_and_revocation(self):
        added = self.store.add_credential(
            public_key(), runtime="/runtime/python3", dispatcher="/app/worker_protocol.py",
        )
        credential_id = added["credential_id"]
        status = json.dumps({
            "protocol_version": 1, "request_id": str(uuid.uuid4()),
            "operation": "worker.status", "payload": {},
        }).encode() + b"\n"
        output = io.BytesIO()
        worker_protocol.main(io.BytesIO(status), output, io.StringIO(), credential_id=credential_id,
                             credential_loader=self.store.load_credential)
        self.assertEqual(json.loads(output.getvalue())["error"]["code"], "capability_unavailable")
        models = json.dumps({
            "protocol_version": 1, "request_id": str(uuid.uuid4()),
            "operation": "models.list", "payload": {},
        }).encode() + b"\n"
        output = io.BytesIO()
        worker_protocol.main(io.BytesIO(models), output, io.StringIO(), credential_id=credential_id,
                             credential_loader=self.store.load_credential)
        self.assertEqual(json.loads(output.getvalue())["error"]["code"], "unauthorized")
        self.store.revoke_credential(
            credential_id, runtime="/runtime/python3", dispatcher="/app/worker_protocol.py",
        )
        output = io.BytesIO()
        worker_protocol.main(io.BytesIO(status), output, io.StringIO(), credential_id=credential_id,
                             credential_loader=self.store.load_credential)
        self.assertEqual(json.loads(output.getvalue())["error"]["code"], "unauthorized")


if __name__ == "__main__":
    unittest.main()
