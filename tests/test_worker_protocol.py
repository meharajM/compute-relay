from __future__ import annotations

import io
import importlib.machinery
import importlib.util
import json
import grp
import os
import pathlib
import pwd
import py_compile
import subprocess
import sys
import tempfile
import time
import unittest
import uuid
import struct
from types import SimpleNamespace
from unittest.mock import patch

from app import worker_protocol as protocol


def request_frame(**overrides) -> bytes:
    request = {
        "protocol_version": 1,
        "request_id": str(uuid.uuid4()),
        "operation": "worker.status",
        "payload": {},
    }
    request.update(overrides)
    return json.dumps(request, separators=(",", ":")).encode("utf-8") + b"\n"


def run_main_from_pipe(frame, stdout, stderr, **kwargs):
    read_fd, write_fd = os.pipe()
    try:
        remaining = memoryview(frame)
        while remaining:
            remaining = remaining[os.write(write_fd, remaining):]
        os.close(write_fd)
        write_fd = -1
        with os.fdopen(read_fd, "rb", buffering=0) as stdin:
            read_fd = -1
            return protocol.main(stdin, stdout, stderr, **kwargs)
    finally:
        if read_fd >= 0:
            os.close(read_fd)
        if write_fd >= 0:
            os.close(write_fd)


class WorkerProtocolTests(unittest.TestCase):
    def test_valid_status_frame_returns_bounded_aggregate_status(self):
        request = protocol.parse_request_frame(request_frame())
        response = protocol.dispatch_request(request, {"grants": ["worker.status"]})
        self.assertEqual(response["request_id"], request["request_id"])
        self.assertTrue(response["ok"])
        self.assertEqual(set(response["result"]), {"status"})
        status = response["result"]["status"]
        self.assertEqual(set(status), {
            "platform", "cpu_count", "load", "memory_total_mib", "memory_available_mib",
            "swap_free_mib", "disk_free_gib", "battery", "sampled_at",
        })
        self.assertNotIn("hostname", status)
        self.assertNotIn("top_processes", status)
        self.assertIsNone(status["battery"])

    def test_main_writes_exactly_one_response_line_for_valid_request(self):
        stdout, stderr = io.BytesIO(), io.StringIO()
        credential_id = str(uuid.uuid4())
        result = run_main_from_pipe(request_frame(), stdout, stderr,
                                    credential_id=credential_id,
                                    credential_loader=lambda value: {"grants": ["worker.status"]})
        self.assertEqual(result, 0)
        lines = stdout.getvalue().splitlines()
        self.assertEqual(len(lines), 1)
        self.assertTrue(json.loads(lines[0])["ok"])
        self.assertEqual(set(json.loads(lines[0])["result"]["status"]), {
            "platform", "cpu_count", "load", "memory_total_mib", "memory_available_mib",
            "swap_free_mib", "disk_free_gib", "battery", "sampled_at",
        })
        self.assertEqual(stderr.getvalue(), "")

    def test_missing_newline_crlf_and_extra_json_are_rejected(self):
        valid = request_frame()
        for bad in (valid[:-1], valid[:-1] + b"\r\n", valid[:-1] + b" {}\n", valid + b"\n"):
            with self.subTest(bad_suffix=bad[-8:]):
                with self.assertRaises(protocol.ProtocolError):
                    protocol.parse_request_frame(bad)

    def test_invalid_utf8_duplicate_keys_and_non_object_root_are_rejected(self):
        for bad in (
            b'{"protocol_version":1,"request_id":"\xff"}\n',
            b'{"protocol_version":1,"protocol_version":1}\n',
            b'[]\n',
            b'{"x":NaN}\n',
            b'{"x":1e999}\n',
            b'{"x":"\\ud800"}\n',
        ):
            with self.subTest(bad=bad[:30]):
                with self.assertRaises(protocol.ProtocolError):
                    protocol.parse_request_frame(bad)

    def test_frame_size_limit_is_inclusive_of_final_newline(self):
        base = request_frame()
        exact = base[:-1] + b" " * (protocol.MAX_REQUEST_BYTES - len(base)) + b"\n"
        self.assertEqual(len(exact), protocol.MAX_REQUEST_BYTES)
        self.assertEqual(protocol.parse_request_frame(exact)["operation"], "worker.status")
        with self.assertRaisesRegex(protocol.ProtocolError, "16 MiB"):
            protocol.parse_request_frame(exact + b" ")

    def test_dispatcher_rejects_oversized_frame_before_parsing(self):
        stdout, stderr = io.BytesIO(), io.StringIO()
        with patch.object(protocol, "MAX_REQUEST_BYTES", 32):
            run_main_from_pipe(b"x" * 33, stdout, stderr)
        response = json.loads(stdout.getvalue())
        self.assertEqual(response["error"]["code"], "request_too_large")
        self.assertEqual(stdout.getvalue().count(b"\n"), 1)

    def test_incomplete_open_frame_times_out_with_one_error_response(self):
        read_fd, write_fd = os.pipe()
        stdout, stderr = io.BytesIO(), io.StringIO()
        started = time.monotonic()
        try:
            os.write(write_fd, b'{"protocol_version":1')
            with os.fdopen(read_fd, "rb", buffering=0) as stdin:
                read_fd = -1
                with patch.object(protocol, "REQUEST_READ_TIMEOUT_SECONDS", 0.02):
                    protocol.main(stdin, stdout, stderr)
        finally:
            if read_fd >= 0:
                os.close(read_fd)
            os.close(write_fd)
        self.assertLess(time.monotonic() - started, 1)
        response = json.loads(stdout.getvalue())
        self.assertEqual(response["error"]["code"], "request_timeout")
        self.assertEqual(stdout.getvalue().count(b"\n"), 1)
        self.assertEqual(stderr.getvalue(), "worker protocol request rejected\n")

    def test_nonselectable_input_fails_closed(self):
        stdout, stderr = io.BytesIO(), io.StringIO()
        protocol.main(io.BytesIO(request_frame()), stdout, stderr)
        response = json.loads(stdout.getvalue())
        self.assertEqual(response["error"]["code"], "invalid_request")
        self.assertEqual(stdout.getvalue().count(b"\n"), 1)

    def test_depth_object_array_and_decoded_text_limits(self):
        nested = "[" * 33 + "0" + "]" * 33
        for bad in (
            request_frame(payload={"x": json.loads(nested)}),
            request_frame(payload={str(index): index for index in range(129)}),
            request_frame(payload={"x": list(range(257))}),
            request_frame(extra="x" * (protocol.MAX_TEXT_BYTES + 1)),
        ):
            with self.subTest(size=len(bad)):
                with self.assertRaises(protocol.ProtocolError):
                    protocol.parse_request_frame(bad)

    def test_bad_version_uuid_operation_and_envelope_are_rejected(self):
        bad_frames = (
            request_frame(protocol_version=2),
            request_frame(protocol_version=True),
            request_frame(request_id="not-a-uuid"),
            request_frame(operation="worker.unknown"),
            request_frame(untrusted_host_id="host-a"),
            request_frame(payload={"code": "print(1)"}),
        )
        for bad in bad_frames:
            with self.subTest(bad=bad[:100]):
                with self.assertRaises(protocol.ProtocolError):
                    protocol.parse_request_frame(bad)

    def test_task_id_is_required_only_for_task_read_cancel_and_artifact(self):
        task_id = uuid.uuid4().hex
        for operation in ("task.get", "task.cancel", "task.artifact.read"):
            with self.subTest(operation=operation):
                with self.assertRaises(protocol.ProtocolError):
                    protocol.parse_request_frame(request_frame(operation=operation))
                parsed = protocol.parse_request_frame(request_frame(operation=operation, task_id=task_id))
                self.assertEqual(parsed["task_id"], task_id)
                with self.assertRaises(protocol.ProtocolError):
                    protocol.parse_request_frame(request_frame(operation=operation, task_id="../other"))
        for operation in ("worker.status", "models.list", "task.submit"):
            with self.subTest(operation=operation):
                self.assertEqual(protocol.parse_request_frame(request_frame(operation=operation))["operation"], operation)
                with self.assertRaises(protocol.ProtocolError):
                    protocol.parse_request_frame(request_frame(operation=operation, task_id=task_id))

    def test_all_known_operations_fail_closed_without_process_side_effects(self):
        with patch.dict(os.environ, {"SSH_ORIGINAL_COMMAND": "python -c 'open('/tmp/pwn','w')'"}), \
             patch.object(subprocess, "Popen") as popen, patch.object(os, "system") as system:
            for operation in sorted(protocol.OPERATIONS):
                request = protocol.parse_request_frame(request_frame(
                    operation=operation,
                    **({"payload": {"submission_id": str(uuid.uuid4()), "digest": "a" * 64}}
                       if operation == "task.lookup" else {}),
                    **({"task_id": uuid.uuid4().hex} if operation in protocol.TASK_ID_OPERATIONS else {}),
                ))
                response = protocol.dispatch_request(request, {"grants": sorted(protocol.OPERATIONS)})
                if operation == "worker.status":
                    self.assertTrue(response["ok"])
                    self.assertEqual(set(response["result"]), {"status"})
                else:
                    self.assertEqual(response["error"]["code"], "capability_unavailable")
            popen.assert_not_called()
            system.assert_not_called()

    def test_unknown_revoked_and_ungranted_credentials_are_unauthorized(self):
        credential_id = str(uuid.uuid4())
        for loader in (lambda _: None, lambda _: {"grants": ["worker.status"]}):
            stdout, stderr = io.BytesIO(), io.StringIO()
            run_main_from_pipe(request_frame(operation="models.list"), stdout, stderr,
                               credential_id=credential_id, credential_loader=loader)
            response = json.loads(stdout.getvalue())
            self.assertEqual(response["error"]["code"], "unauthorized")
            self.assertEqual(stderr.getvalue(), "")

    def test_invalid_forced_credential_argument_is_unauthorized(self):
        self.assertIsNone(protocol._credential_id_from_argv([]))
        self.assertIsNone(protocol._credential_id_from_argv(["--credential-id", "../escape"]))
        self.assertIsNone(protocol._credential_id_from_argv(["--credential-id", str(uuid.uuid1())]))

    def test_credential_auth_ignores_poisoned_pyc_and_conflicting_import_path(self):
        with tempfile.TemporaryDirectory() as root:
            install = pathlib.Path(root) / "install"
            app = install / "app"
            app.mkdir(parents=True)
            install.chmod(0o755)
            app.chmod(0o755)
            dispatcher = app / "worker_protocol.py"
            dispatcher.write_text("# forced dispatcher\n", encoding="utf-8")
            dispatcher.chmod(0o644)
            source = app / "worker_credentials.py"
            trusted_source = (
                "class CredentialStore:\n"
                "    def __init__(self, **kwargs): pass\n"
                "    def validate_identity_marker(self, uid, gid): pass\n"
                "    def load_credential(self, credential_id): return {'grants': ['worker.status']}\n"
            )
            poison_source = "raise RuntimeError('poisoned bytecode executed')\n"
            source_size = max(len(poison_source.encode("utf-8")), len(trusted_source.encode("utf-8")))
            poison_source = poison_source.ljust(source_size)
            trusted_source = trusted_source.ljust(source_size)
            source.write_text(poison_source, encoding="utf-8")
            source.chmod(0o644)
            timestamp = int(source.stat().st_mtime)
            py_compile.compile(str(source), doraise=True,
                               invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
            pyc = pathlib.Path(importlib.util.cache_from_source(str(source)))
            source.write_text(trusted_source, encoding="utf-8")
            os.utime(source, (timestamp, timestamp))
            trusted_bytes = trusted_source.encode("utf-8")
            self.assertEqual(len(trusted_bytes), len(poison_source.encode("utf-8")))
            self.assertEqual(source.stat().st_size, len(trusted_bytes))
            cache_header = pyc.read_bytes()[:16]
            self.assertEqual(cache_header[:4], importlib.util.MAGIC_NUMBER)
            self.assertEqual(struct.unpack("<I", cache_header[4:8])[0], 0)
            self.assertEqual(struct.unpack("<II", cache_header[8:16]),
                             (int(source.stat().st_mtime), source.stat().st_size))
            self.assertTrue(pyc.is_file())
            poisoned_spec = importlib.machinery.PathFinder.find_spec("worker_credentials", [str(app)])
            self.assertEqual(pathlib.Path(poisoned_spec.cached), pyc)

            conflict_root = pathlib.Path(root) / "conflict"
            conflict = conflict_root / "app"
            conflict.mkdir(parents=True)
            (conflict / "__init__.py").write_text("# conflicting regular package\n", encoding="utf-8")
            (conflict / "worker_credentials.py").write_text(
                "raise RuntimeError('conflicting module executed')\n", encoding="utf-8",
            )
            credential_id = str(uuid.uuid4())
            group = SimpleNamespace(gr_gid=os.getgid())
            user = SimpleNamespace(pw_uid=os.getuid(), pw_gid=os.getgid())
            saved_path = sys.path[:]
            saved_modules = {name: module for name, module in sys.modules.items()
                             if name == "app" or name.startswith("app.") or name == "worker_credentials"}
            try:
                path_cases = (
                    [str(app)],
                    [str(conflict_root), str(install)],
                    [str(install), str(conflict_root)],
                )
                for index, search_path in enumerate(path_cases):
                    for name in saved_modules:
                        sys.modules.pop(name, None)
                    sys.path[:] = search_path
                    if index in (1, 2):
                        package_spec = importlib.machinery.PathFinder.find_spec("app", sys.path)
                        self.assertEqual(pathlib.Path(package_spec.origin), conflict / "__init__.py")
                    with patch.object(protocol, "__file__", str(dispatcher)), \
                         patch.object(protocol, "__package__", ""), \
                         patch.object(grp, "getgrnam", return_value=group), \
                         patch.object(pwd, "getpwnam", return_value=user), \
                         patch.object(os, "geteuid", return_value=user.pw_uid):
                        credential = protocol._load_credential(credential_id, owner_uid=os.getuid())
                        self.assertEqual(credential, {"grants": ["worker.status"]})
                        self.assertNotIn("app", sys.modules)
                        self.assertNotIn("worker_credentials", sys.modules)
                        stdout, stderr = io.BytesIO(), io.StringIO()
                        run_main_from_pipe(request_frame(), stdout, stderr,
                                           credential_id=credential_id,
                                           credential_loader=lambda value: protocol._load_credential(
                                               value, owner_uid=os.getuid()))
                        response = json.loads(stdout.getvalue())
                        self.assertTrue(response["ok"])
                        self.assertIn("status", response["result"])
                        self.assertEqual(stderr.getvalue(), "")
            finally:
                for name in tuple(sys.modules):
                    if name == "app" or name.startswith("app.") or name == "worker_credentials":
                        del sys.modules[name]
                sys.modules.update(saved_modules)
                sys.path[:] = saved_path

    def test_malformed_request_returns_one_bounded_error_and_generic_stderr(self):
        stdout, stderr = io.BytesIO(), io.StringIO()
        run_main_from_pipe(b"not-json\n", stdout, stderr)
        response = json.loads(stdout.getvalue())
        self.assertFalse(response["ok"])
        self.assertEqual(response["error"]["code"], "invalid_request")
        self.assertLessEqual(len(stdout.getvalue()), protocol.MAX_RESPONSE_BYTES)
        self.assertEqual(stdout.getvalue().count(b"\n"), 1)
        self.assertEqual(stderr.getvalue(), "worker protocol request rejected\n")

    def test_request_read_deadline_returns_typed_timeout(self):
        read_fd, write_fd = os.pipe()
        os.close(write_fd)
        with os.fdopen(read_fd, "rb") as source, patch.object(protocol, "REQUEST_READ_TIMEOUT_SECONDS", 0):
            stdout, stderr = io.BytesIO(), io.StringIO()
            protocol.main(source, stdout, stderr)
        self.assertEqual(json.loads(stdout.getvalue())["error"]["code"], "request_timeout")
        self.assertEqual(stderr.getvalue(), "worker protocol request rejected\n")


if __name__ == "__main__":
    unittest.main()
