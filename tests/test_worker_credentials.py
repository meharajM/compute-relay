from __future__ import annotations

import base64
import contextlib
import io
import json
import os
import pathlib
import shutil
import struct
import sys
import tempfile
import unittest
import uuid
from types import ModuleType, SimpleNamespace
from unittest.mock import patch

from app import worker_credentials as credentials
from app import worker_protocol

WORKER_HELPER_PATH = (
    pathlib.Path(__file__).resolve().parents[1] / "packaging" / "linux" / "worker_helper.py"
)
worker_helper = ModuleType("compute_relay_test_worker_helper")
worker_helper.__file__ = str(WORKER_HELPER_PATH)
worker_helper.__package__ = ""
exec(
    compile(WORKER_HELPER_PATH.read_bytes(), str(WORKER_HELPER_PATH), "exec"),
    worker_helper.__dict__,
)


def public_key(seed: bytes = b"k" * 32) -> str:
    blob = struct.pack(">I", 11) + b"ssh-ed25519" + struct.pack(">I", 32) + seed
    return "ssh-ed25519 " + base64.b64encode(blob).decode("ascii")


def run_worker_protocol(frame, stdout, stderr, **kwargs):
    read_fd, write_fd = os.pipe()
    try:
        remaining = memoryview(frame)
        while remaining:
            remaining = remaining[os.write(write_fd, remaining):]
        os.close(write_fd)
        write_fd = -1
        with os.fdopen(read_fd, "rb", buffering=0) as stdin:
            read_fd = -1
            return worker_protocol.main(stdin, stdout, stderr, **kwargs)
    finally:
        if read_fd >= 0:
            os.close(read_fd)
        if write_fd >= 0:
            os.close(write_fd)


class WorkerCredentialTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        gid = os.getgid()
        self.store = credentials.CredentialStore(
            root=self.temp.name, root_uid=os.getuid(), root_gid=gid, service_gid=gid,
        )
        self.store.initialize_layout()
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

    def test_add_retries_after_registry_commit_but_before_key_file_update(self):
        runtime = "/runtime/python3"
        dispatcher = "/app/worker_protocol.py"
        original_write = self.store._atomic_write

        def crash_after_registry_commit(path, data, **kwargs):
            if path == self.store.authorized_keys:
                raise SystemExit("simulated process crash")
            return original_write(path, data, **kwargs)

        with patch.object(self.store, "_atomic_write", side_effect=crash_after_registry_commit):
            with self.assertRaisesRegex(SystemExit, "simulated process crash"):
                self.store.add_credential(public_key(), runtime=runtime, dispatcher=dispatcher)
        registry = json.loads(self.store.credentials_file.read_text(encoding="utf-8"))
        self.assertEqual(len(registry["credentials"]), 1)
        self.assertEqual(self.store.authorized_keys.read_text(encoding="utf-8"), "")

        retried = self.store.add_credential(public_key(), runtime=runtime, dispatcher=dispatcher)
        self.assertFalse(retried["created"])
        self.assertEqual(retried["credential_id"], next(iter(registry["credentials"])))
        self.assertEqual(len(self.store.authorized_keys.read_text(encoding="utf-8").splitlines()), 1)

    def test_orphan_revoke_removes_only_the_exact_generated_key(self):
        runtime = "/runtime/python3"
        dispatcher = "/app/worker_protocol.py"
        added = self.store.add_credential(public_key(), runtime=runtime, dispatcher=dispatcher)
        registry = json.loads(self.store.credentials_file.read_text(encoding="utf-8"))
        del registry["credentials"][added["credential_id"]]
        self.store.credentials_file.write_text(json.dumps(registry) + "\n", encoding="utf-8")
        result = self.store.revoke_credential(added["credential_id"], runtime=runtime, dispatcher=dispatcher)
        self.assertTrue(result["revoked"])
        self.assertEqual(self.store.authorized_keys.read_text(encoding="utf-8"), "")

    def test_orphan_revoke_rejects_command_key_and_comment_collisions(self):
        runtime = "/runtime/python3"
        dispatcher = "/app/worker_protocol.py"
        added = self.store.add_credential(public_key(), runtime=runtime, dispatcher=dispatcher)
        credential_id = added["credential_id"]
        original = self.store.authorized_keys.read_text(encoding="utf-8").strip()
        active = self.store.add_credential(public_key(b"j" * 32), runtime=runtime, dispatcher=dispatcher)
        active_line = next(line for line in self.store.authorized_keys.read_text(encoding="utf-8").splitlines()
                           if line.endswith("compute-relay:" + active["credential_id"]))
        registry = json.loads(self.store.credentials_file.read_text(encoding="utf-8"))
        del registry["credentials"][credential_id]
        self.store.credentials_file.write_text(json.dumps(registry) + "\n", encoding="utf-8")
        collisions = (
            original.replace(runtime, "/attacker/python3"),
            original.replace(public_key().split()[1], "!!!"),
            original.replace("compute-relay:" + credential_id, "compute-relay:" + str(uuid.uuid4())),
            original.replace(public_key().split()[1], public_key(b"j" * 32).split()[1]),
        )
        for line in collisions:
            with self.subTest(line=line[-60:]):
                self.store.authorized_keys.write_text(line + "\n" + active_line + "\n", encoding="utf-8")
                before = self.store.authorized_keys.read_bytes()
                with self.assertRaises(credentials.CredentialError):
                    self.store.revoke_credential(credential_id, runtime=runtime, dispatcher=dispatcher)
                self.assertEqual(self.store.authorized_keys.read_bytes(), before)

    def test_registry_and_authorized_keys_limits_reject_before_writes(self):
        old_registry = self.store.credentials_file.read_bytes()
        old_keys = self.store.authorized_keys.read_bytes()
        oversized_registry = {"version": 1, "credentials": {
            f"id-{index}": {"fingerprint": "other", "host_id": "unused", "filler": "x" * 200}
            for index in range(6000)
        }}
        with patch.object(self.store, "_read_registry", return_value=oversized_registry), \
             patch.object(self.store, "_assert_keys_match_registry"), \
             patch.object(self.store, "_atomic_write") as write:
            with self.assertRaises(credentials.CredentialError):
                self.store.add_credential(public_key(), runtime="/runtime/python3", dispatcher="/app/worker_protocol.py")
            write.assert_not_called()
        self.assertEqual(self.store.credentials_file.read_bytes(), old_registry)
        self.assertEqual(self.store.authorized_keys.read_bytes(), old_keys)

        with self.assertRaises(credentials.CredentialError):
            self.store._write_keys(["x" * credentials.MAX_CREDENTIALS_BYTES])
        self.assertEqual(self.store.credentials_file.read_bytes(), old_registry)
        self.assertEqual(self.store.authorized_keys.read_bytes(), old_keys)

    def test_add_preflights_authorized_keys_limit_before_registry_write(self):
        old_registry = self.store.credentials_file.read_bytes()
        old_keys = self.store.authorized_keys.read_bytes()
        with patch.object(credentials, "forced_key_line", return_value="x" * credentials.MAX_CREDENTIALS_BYTES), \
             patch.object(self.store, "_atomic_write") as write:
            with self.assertRaises(credentials.CredentialError):
                self.store.add_credential(public_key(), runtime="/runtime/python3", dispatcher="/app/worker_protocol.py")
            write.assert_not_called()
        self.assertEqual(self.store.credentials_file.read_bytes(), old_registry)
        self.assertEqual(self.store.authorized_keys.read_bytes(), old_keys)

    def test_registry_and_authorized_keys_are_root_managed_and_not_service_writable(self):
        cred_info = self.store.credentials_file.stat()
        key_info = self.store.authorized_keys.stat()
        ssh_info = self.store.ssh_dir.stat()
        self.assertEqual(cred_info.st_uid, os.getuid())
        self.assertEqual(cred_info.st_gid, os.getgid())
        self.assertEqual(cred_info.st_mode & 0o777, 0o640)
        self.assertEqual(key_info.st_uid, self.store.root_uid)
        self.assertEqual(key_info.st_gid, self.store.service_gid)
        self.assertEqual(key_info.st_mode & 0o777, 0o640)
        self.assertEqual(ssh_info.st_uid, os.getuid())
        self.assertEqual(ssh_info.st_gid, os.getgid())
        self.assertEqual(ssh_info.st_mode & 0o777, 0o710)
        self.assertEqual(self.store.lock_file.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.store.identity_file.stat().st_mode & 0o777, 0o640)

    def test_identity_marker_is_root_owned_and_rejects_uid_or_gid_mismatch(self):
        self.store.validate_identity_marker(os.getuid(), os.getgid())
        marker = {"version": 1, "uid": os.getuid() + 1, "gid": os.getgid()}
        self.store.identity_file.write_text(json.dumps(marker), encoding="utf-8")
        with self.assertRaises(credentials.CredentialError):
            self.store.validate_identity_marker(os.getuid(), os.getgid())

    def test_symlink_and_unsafe_mode_state_fail_closed(self):
        for name in ("credentials_file", "authorized_keys"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as root:
                store = self._initialized_store(root)
                target = pathlib.Path(root) / "target"
                target.write_text("must stay", encoding="utf-8")
                path = getattr(store, name)
                path.unlink()
                path.symlink_to(target)
                with self.assertRaises((credentials.CredentialError, OSError)):
                    store.load_credential(str(uuid.uuid4()))
                self.assertEqual(target.read_text(encoding="utf-8"), "must stay")
        with tempfile.TemporaryDirectory() as root:
            store = self._initialized_store(root)
            os.chmod(store.credentials_file, 0o666)
            with self.assertRaises(credentials.CredentialError):
                store.load_credential(str(uuid.uuid4()))

    def _initialized_store(self, root):
        gid = os.getgid()
        store = credentials.CredentialStore(
            root=root, root_uid=os.getuid(), root_gid=gid, service_gid=gid,
        )
        store.initialize_layout()
        store.create_identity_marker(os.getuid(), gid)
        return store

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

    def test_marked_identity_setup_does_not_recreate_missing_state(self):
        for name in ("home", "ssh_dir", "authorized_keys", "config_dir", "credentials_file", "lock_file", "identity_file"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as root:
                store = self._initialized_store(root)
                missing = getattr(store, name)
                if name in ("home", "ssh_dir", "config_dir"):
                    shutil.rmtree(missing)
                else:
                    missing.unlink()
                group = SimpleNamespace(gr_gid=os.getgid(), gr_mem=[])
                user = SimpleNamespace(pw_uid=os.getuid(), pw_gid=os.getgid(),
                                       pw_dir=worker_helper.RELAY_HOME, pw_shell="/bin/sh")
                with patch.object(worker_helper.grp, "getgrnam", return_value=group), \
                     patch.object(worker_helper.pwd, "getpwnam", return_value=user), \
                     patch.object(worker_helper, "_relay_group", return_value=group), \
                     patch.object(worker_helper, "_relay_user", return_value=user), \
                     patch.object(worker_helper, "relay_store", return_value=store):
                    with self.assertRaises((OSError, credentials.CredentialError)):
                        worker_helper.ensure_relay_identity("/runtime/python3", "/app/worker_protocol.py")
                self.assertFalse(os.path.lexists(missing))

    def test_marked_identity_setup_does_not_repair_mismatched_state(self):
        os.chmod(self.store.ssh_dir, 0o700)
        group = SimpleNamespace(gr_gid=os.getgid(), gr_mem=[])
        user = SimpleNamespace(pw_uid=os.getuid(), pw_gid=os.getgid(),
                               pw_dir=worker_helper.RELAY_HOME, pw_shell="/bin/sh")
        with patch.object(worker_helper.grp, "getgrnam", return_value=group), \
             patch.object(worker_helper.pwd, "getpwnam", return_value=user), \
             patch.object(worker_helper, "_relay_group", return_value=group), \
             patch.object(worker_helper, "_relay_user", return_value=user), \
             patch.object(worker_helper, "relay_store", return_value=self.store):
            with self.assertRaises(credentials.CredentialError):
                worker_helper.ensure_relay_identity("/runtime/python3", "/app/worker_protocol.py")
        self.assertEqual(self.store.ssh_dir.stat().st_mode & 0o777, 0o700)

    def test_clean_setup_refuses_existing_unmarked_relay_state(self):
        with patch.object(worker_helper.grp, "getgrnam", side_effect=KeyError("missing")), \
             patch.object(worker_helper.pwd, "getpwnam", side_effect=KeyError("missing")), \
             patch.object(worker_helper, "relay_store", return_value=self.store), \
             patch.object(worker_helper, "_relay_group") as create_group:
            with self.assertRaises(credentials.CredentialError):
                worker_helper.ensure_relay_identity("/runtime/python3", "/app/worker_protocol.py")
            create_group.assert_not_called()

    def test_clean_identity_setup_initializes_state_and_marker(self):
        with tempfile.TemporaryDirectory() as root:
            store = credentials.CredentialStore(
                root=root, root_uid=os.getuid(), root_gid=os.getgid(), service_gid=os.getgid(),
            )
            group = SimpleNamespace(gr_gid=os.getgid(), gr_mem=[])
            user = SimpleNamespace(pw_uid=os.getuid(), pw_gid=os.getgid(),
                                   pw_dir=worker_helper.RELAY_HOME, pw_shell="/bin/sh")
            with patch.object(worker_helper.grp, "getgrnam", side_effect=KeyError("missing")), \
                 patch.object(worker_helper.pwd, "getpwnam", side_effect=KeyError("missing")), \
                 patch.object(worker_helper, "_relay_group", return_value=group), \
                 patch.object(worker_helper, "_relay_user", return_value=user), \
                 patch.object(worker_helper, "relay_store", return_value=store):
                self.assertEqual(worker_helper.ensure_relay_identity("/runtime/python3", "/app/worker_protocol.py"),
                                 (user, group))
            store.validate_identity_marker(os.getuid(), os.getgid())
            store.validate_layout()

    def test_worker_import_validation_rejects_symlinks_and_writable_resources(self):
        for unsafe in ("module", "initializer", "app_directory", "app_directory_symlink", "module_mode"):
            with self.subTest(unsafe=unsafe), tempfile.TemporaryDirectory() as root:
                app = pathlib.Path(root) / "app"
                app.mkdir()
                app.chmod(0o755)
                for name in ("relay_app.py", "worker_protocol.py", "worker_credentials.py"):
                    resource = app / name
                    resource.write_text("# trusted test file\n", encoding="utf-8")
                    resource.chmod(0o644)
                target = pathlib.Path(root) / "target.py"
                target.write_text("# target\n", encoding="utf-8")
                target.chmod(0o644)
                if unsafe == "module":
                    (app / "worker_credentials.py").unlink()
                    (app / "worker_credentials.py").symlink_to(target)
                elif unsafe == "initializer":
                    (app / "__init__.py").symlink_to(target)
                elif unsafe == "module_mode":
                    os.chmod(app / "worker_credentials.py", 0o666)
                elif unsafe == "app_directory_symlink":
                    real_app = pathlib.Path(root) / "real-app"
                    app.rename(real_app)
                    app.symlink_to(real_app)
                else:
                    os.chmod(app, 0o777)
                with self.assertRaises(RuntimeError):
                    worker_helper.validate_worker_credentials_import(root, owner_uid=os.getuid())

    def test_root_store_loads_exact_source_with_conflicting_app_packages_on_sys_path(self):
        with tempfile.TemporaryDirectory() as root:
            app = pathlib.Path(root) / "app"
            app.mkdir()
            app.chmod(0o755)
            for name in ("relay_app.py", "worker_protocol.py"):
                resource = app / name
                resource.write_text("# test\n", encoding="utf-8")
                resource.chmod(0o644)
            (app / "worker_credentials.py").write_text(
                "class CredentialStore:\n    def __init__(self, **kwargs):\n        self.origin = 'trusted'\n", encoding="utf-8",
            )
            (app / "worker_credentials.py").chmod(0o644)
            conflict = pathlib.Path(root) / "conflict"
            conflict_app = conflict / "app"
            conflict_app.mkdir(parents=True)
            (conflict_app / "__init__.py").write_text("raise RuntimeError('shadow package executed')\n", encoding="utf-8")
            (conflict_app / "worker_credentials.py").write_text(
                "raise RuntimeError('shadow module executed')\n", encoding="utf-8",
            )
            saved_modules = {name: module for name, module in sys.modules.items()
                             if name == "app" or name.startswith("app.")}
            saved_path = sys.path[:]
            saved_bytecode = sys.dont_write_bytecode
            try:
                for conflict_first in (True, False):
                    for name in tuple(sys.modules):
                        if name == "app" or name.startswith("app."):
                            del sys.modules[name]
                    sys.path[:] = ([str(conflict), root] if conflict_first else [root, str(conflict)])
                    store = worker_helper.relay_store(0, app / "worker_protocol.py", owner_uid=os.getuid())
                    self.assertEqual(store.origin, "trusted")
                    self.assertNotIn("app", sys.modules)
                    self.assertFalse((app / "__pycache__").exists())
            finally:
                for name in tuple(sys.modules):
                    if name == "app" or name.startswith("app."):
                        del sys.modules[name]
                sys.modules.update(saved_modules)
                sys.path[:] = saved_path
                sys.dont_write_bytecode = saved_bytecode

    def test_fixed_helper_actions_add_and_revoke_credentials(self):
        class Stdin:
            def __init__(self, frame):
                self.buffer = io.BytesIO(frame)

        runtime = pathlib.Path("/runtime/python3")
        app = pathlib.Path("/package/app/relay_app.py")
        credential_module = SimpleNamespace(
            MAX_HELPER_FRAME=credentials.MAX_HELPER_FRAME,
            parse_helper_frame=credentials.parse_helper_frame,
        )
        with patch.object(worker_helper.os, "geteuid", return_value=0), \
             patch.object(worker_helper, "_relay_group", return_value=SimpleNamespace(gr_gid=os.getgid())), \
             patch.object(worker_helper, "_relay_user", return_value=SimpleNamespace(pw_uid=os.getuid())), \
             patch.object(worker_helper.grp, "getgrnam", return_value=SimpleNamespace(gr_gid=os.getgid())), \
             patch.object(worker_helper, "relay_store", return_value=self.store), \
             patch.object(worker_helper, "trusted_install", return_value=(runtime, app)), \
             patch.object(worker_helper, "validate_runtime", return_value=runtime), \
             patch.object(worker_helper, "validate_protocol_script", return_value=pathlib.Path("/package/app/worker_protocol.py")), \
             patch.object(worker_helper, "ensure_relay_sshd_policy") as ensure_policy, \
             patch.object(worker_helper, "load_worker_credentials", return_value=credential_module):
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
            ensure_policy.assert_called_once_with()
        self.assertIsNone(self.store.load_credential(credential_id))

    def test_identity_ensure_helper_reports_machine_readable_success(self):
        output = io.StringIO()
        runtime = pathlib.Path("/package/runtime/bin/python3")
        app = pathlib.Path("/package/app/relay_app.py")
        with patch.object(worker_helper.os, "geteuid", return_value=0), \
             patch.object(worker_helper, "trusted_install", return_value=(runtime, app)), \
             patch.object(worker_helper, "validate_runtime", return_value=runtime), \
             patch.object(worker_helper, "validate_protocol_script", return_value=app.with_name("worker_protocol.py")), \
             patch.object(worker_helper, "ensure_relay_sshd_policy") as ensure_policy, \
             patch.object(worker_helper, "ensure_relay_identity") as ensure, \
             patch.object(worker_helper.sys, "argv", ["helper", "identity-ensure"]), \
             patch("sys.stdout", output):
            worker_helper.main()

        ensure.assert_called_once_with(runtime, app.with_name("worker_protocol.py"))
        ensure_policy.assert_called_once_with()
        self.assertEqual(json.loads(output.getvalue()), {"ok": True, "identity_ready": True})

    def test_inference_access_is_bound_to_one_existing_fingerprint_and_can_be_removed(self):
        paths = {"runtime": "/runtime/python3", "dispatcher": "/app/worker_protocol.py"}
        owner = self.store.add_credential(public_key(), **paths)
        other = self.store.add_credential(public_key(b"x" * 32), **paths)
        cid = owner["credential_id"]
        before = self.store.authorized_keys.read_bytes()
        with self.assertRaises(credentials.CredentialError):
            self.store.set_inference(cid, other["fingerprint"], True, **paths)
        for enabled in (True, True, False, False):
            grants = credentials.INFERENCE_GRANTS if enabled else credentials.INITIAL_GRANTS
            self.assertEqual(self.store.set_inference(cid, owner["fingerprint"], enabled, **paths),
                             {"credential_id": cid, "grants": grants})
            self.assertEqual(self.store.load_credential(cid)["grants"], grants)
            self.assertEqual(self.store.load_credential(other["credential_id"])["grants"], ["worker.status"])
        epoch = self.store.load_credential(cid)["inference_epoch"]
        self.store.set_inference(cid, owner["fingerprint"], True, **paths)
        self.assertNotEqual(self.store.load_credential(cid)["inference_epoch"], epoch)
        self.store.set_inference(cid, owner["fingerprint"], True, **paths)
        next_epoch = self.store.load_credential(cid)["inference_epoch"]
        self.store.set_inference(cid, owner["fingerprint"], True, **paths)
        self.assertEqual(self.store.load_credential(cid)["inference_epoch"], next_epoch)
        self.assertEqual(self.store.authorized_keys.read_bytes(), before)
        self.store.revoke_credential(cid, **paths)
        with self.assertRaises(credentials.CredentialError):
            self.store.set_inference(cid, owner["fingerprint"], True, **paths)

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
        run_worker_protocol(status, output, io.StringIO(), credential_id=credential_id,
                            credential_loader=self.store.load_credential)
        status_response = json.loads(output.getvalue())
        self.assertTrue(status_response["ok"])
        self.assertIn("status", status_response["result"])
        models = json.dumps({
            "protocol_version": 1, "request_id": str(uuid.uuid4()),
            "operation": "models.list", "payload": {},
        }).encode() + b"\n"
        output = io.BytesIO()
        run_worker_protocol(models, output, io.StringIO(), credential_id=credential_id,
                            credential_loader=self.store.load_credential)
        self.assertEqual(json.loads(output.getvalue())["error"]["code"], "unauthorized")
        self.store.revoke_credential(
            credential_id, runtime="/runtime/python3", dispatcher="/app/worker_protocol.py",
        )
        output = io.BytesIO()
        run_worker_protocol(status, output, io.StringIO(), credential_id=credential_id,
                            credential_loader=self.store.load_credential)
        self.assertEqual(json.loads(output.getvalue())["error"]["code"], "unauthorized")


if __name__ == "__main__":
    unittest.main()
