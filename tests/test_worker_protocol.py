from __future__ import annotations

import io
import json
import os
import subprocess
import unittest
import uuid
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


class WorkerProtocolTests(unittest.TestCase):
    def test_valid_frame_parses_and_fails_closed(self):
        request = protocol.parse_request_frame(request_frame())
        response = protocol.dispatch_request(request, {"grants": ["worker.status"]})
        self.assertEqual(response["request_id"], request["request_id"])
        self.assertEqual(response["error"]["code"], "capability_unavailable")

    def test_main_writes_exactly_one_response_line_for_valid_request(self):
        stdout, stderr = io.BytesIO(), io.StringIO()
        credential_id = str(uuid.uuid4())
        result = protocol.main(io.BytesIO(request_frame()), stdout, stderr,
                               credential_id=credential_id,
                               credential_loader=lambda value: {"grants": ["worker.status"]})
        self.assertEqual(result, 0)
        lines = stdout.getvalue().splitlines()
        self.assertEqual(len(lines), 1)
        self.assertEqual(json.loads(lines[0])["error"]["code"], "capability_unavailable")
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
                    **({"task_id": uuid.uuid4().hex} if operation in protocol.TASK_ID_OPERATIONS else {}),
                ))
                response = protocol.dispatch_request(request, {"grants": sorted(protocol.OPERATIONS)})
                self.assertEqual(response["error"]["code"], "capability_unavailable")
            popen.assert_not_called()
            system.assert_not_called()

    def test_unknown_revoked_and_ungranted_credentials_are_unauthorized(self):
        credential_id = str(uuid.uuid4())
        for loader in (lambda _: None, lambda _: {"grants": ["worker.status"]}):
            stdout, stderr = io.BytesIO(), io.StringIO()
            protocol.main(io.BytesIO(request_frame(operation="models.list")), stdout, stderr,
                          credential_id=credential_id, credential_loader=loader)
            response = json.loads(stdout.getvalue())
            self.assertEqual(response["error"]["code"], "unauthorized")
            self.assertEqual(stderr.getvalue(), "")

    def test_invalid_forced_credential_argument_is_unauthorized(self):
        self.assertIsNone(protocol._credential_id_from_argv([]))
        self.assertIsNone(protocol._credential_id_from_argv(["--credential-id", "../escape"]))
        self.assertIsNone(protocol._credential_id_from_argv(["--credential-id", str(uuid.uuid1())]))

    def test_malformed_request_returns_one_bounded_error_and_generic_stderr(self):
        stdout, stderr = io.BytesIO(), io.StringIO()
        protocol.main(io.BytesIO(b"not-json\n"), stdout, stderr)
        response = json.loads(stdout.getvalue())
        self.assertFalse(response["ok"])
        self.assertEqual(response["error"]["code"], "invalid_request")
        self.assertLessEqual(len(stdout.getvalue()), protocol.MAX_RESPONSE_BYTES)
        self.assertEqual(stdout.getvalue().count(b"\n"), 1)
        self.assertEqual(stderr.getvalue(), "worker protocol request rejected\n")


if __name__ == "__main__":
    unittest.main()
