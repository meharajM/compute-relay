import json
from pathlib import Path
import tempfile
import unittest
import uuid
from unittest.mock import patch

import compute_handoff
from app.host_inference import inference_request, validate_result


class HostInferenceTests(unittest.TestCase):
    def test_receipt_lookup_is_pinned_and_never_submits(self):
        config = {"managed_pairing": True, "selected_role": "host", "role_running": True,
                  "worker_host_fingerprint": "SHA256:" + "a" * 43}
        payload = {"op": "task.lookup", "submission_id": str(uuid.uuid4()), "digest": "b" * 64,
                   "worker_fingerprint": config["worker_host_fingerprint"]}
        with patch.object(compute_handoff, "_exchange_worker_frame",
                          return_value={"ok": True, "id": "c" * 32}) as exchange:
            self.assertTrue(compute_handoff.request_worker(config, payload)["ok"])
            self.assertEqual(exchange.call_args.args[1]["operation"], "task.lookup")
            exchange.reset_mock()
            result = compute_handoff.request_worker(config, {**payload, "worker_fingerprint": "other"})
            self.assertEqual(result["code"], "worker_changed")
            exchange.assert_not_called()

    def test_submit_uses_exact_model_and_canonical_request_id(self):
        request_id = str(uuid.uuid4())
        request = inference_request({
            "op": "task.submit", "model": "worker model 1", "text": "review this",
            "max_tokens": 48, "timeout": 20, "request_id": request_id,
        })
        self.assertEqual(request["request_id"], request_id)
        self.assertEqual(request["operation"], "task.submit")
        self.assertEqual(request["payload"], {
            "kind": "generate", "model": "worker model 1", "text": "review this",
            "max_tokens": 48, "timeout": 20,
        })
        with self.assertRaisesRegex(ValueError, "UUIDv4"):
            inference_request({"op": "task.submit", "model": "small", "text": "x", "request_id": "A" * 36})
        with self.assertRaisesRegex(ValueError, "Unknown model submission field"):
            inference_request({"op": "task.submit", "model": "small", "text": "x", "command": "id"})

    def test_task_status_checks_id_progress_sequence_and_final_result(self):
        request = inference_request({"op": "task.get", "task_id": "a" * 32, "after": 2})
        valid = {
            "id": "a" * 32, "state": "succeeded", "sequence": 3, "text": "✓",
            "result": "AB✓", "error": None, "cleanup_complete": True,
        }
        validate_result(request, valid)
        for result in (
            {**valid, "id": "b" * 32},
            {**valid, "sequence": 4},
            {**valid, "result": "different"},
            {**valid, "cleanup_complete": False},
        ):
            with self.subTest(result=result), self.assertRaises(ValueError):
                validate_result(request, result)

    def test_tool_discovery_keeps_status_and_controls_separate_from_readiness(self):
        base = {"managed_pairing": True, "selected_role": "host", "role_running": True}
        with patch.object(compute_handoff, "request_worker", return_value={"ok": False, "code": "unauthorized"}) as probe:
            tools = compute_handoff.available_tools(base, None)
        self.assertEqual([tool["name"] for tool in tools], ["remote_status", "remote_models"])
        probe.assert_called_once_with(base, {"op": "worker.capabilities"}, discovery=True)

        with patch.object(compute_handoff, "request_worker", return_value={"ok": True, "models": ["small"]}):
            tools = compute_handoff.available_tools(base, None)
        self.assertEqual([tool["name"] for tool in tools], [
            "remote_status", "remote_models", "remote_model_submit", "remote_task_status", "remote_task_cancel",
        ])

        with patch.object(compute_handoff, "request_worker") as probe:
            tools = compute_handoff.available_tools({**base, "role_running": False}, None)
        self.assertEqual([tool["name"] for tool in tools], ["remote_status"])
        probe.assert_not_called()

    def test_submit_preflights_capability_before_sending_prompt(self):
        config = {"managed_pairing": True, "selected_role": "host", "role_running": True,
                  "worker_host_fingerprint": "SHA256:" + "a" * 43}
        with patch.object(compute_handoff, "_exchange_worker_frame", return_value={
            "ok": True, "models": ["available"], "operations": ["models.list", "task.submit", "task.get", "task.cancel"],
        }) as exchange:
            result = compute_handoff.request_worker(config, {
                "op": "task.submit", "model": "not-listed", "text": "private text",
                "worker_fingerprint": config["worker_host_fingerprint"],
            })
        self.assertEqual(result["code"], "capability_unavailable")
        self.assertNotIn("private text", repr(result))
        exchange.assert_called_once()

    def test_invalid_utf8_config_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_bytes(b"\xff")
            self.assertFalse(compute_handoff.host_role_ready(path))
            with self.assertRaises(SystemExit):
                compute_handoff.load_config(path)

    def test_target_gate_requires_live_host_and_unchanged_pairing(self):
        from app import host_session
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            config = {"managed_pairing": True, "pairing_protocol": 1, "selected_role": "host", "role_running": True,
                      "worker_host_fingerprint": "first", "ssh_host": "worker"}
            path.write_text(json.dumps(config))
            fd = host_session.acquire(path)
            try:
                self.assertTrue(compute_handoff.host_target_ready(path, config))
                path.write_text(json.dumps({**config, "managed_pairing": False}))
                self.assertFalse(compute_handoff.host_target_ready(path, config))
                path.write_text(json.dumps({**config, "worker_host_fingerprint": "second"}))
                self.assertFalse(compute_handoff.host_target_ready(path, config))
                path.write_text(json.dumps(config))
            finally:
                host_session.release(fd)
            self.assertFalse(compute_handoff.host_target_ready(path, config))

    def test_lost_submit_reply_uses_only_readonly_lookup(self):
        config = {"worker_host_fingerprint": "SHA256:" + "a" * 43}
        calls = []
        def exchange(config, request, cancel, discovery):
            calls.append(request)
            if request["operation"] == "worker.capabilities":
                return {"ok": True, "models": ["small"]}
            if request["operation"] == "task.submit":
                return {"ok": False, "code": "timeout"}
            return {"ok": True, "id": "b" * 32}
        with patch.object(compute_handoff, "_exchange_worker_frame", side_effect=exchange):
            result = compute_handoff.request_worker(config, {
                "op": "task.submit", "model": "small", "text": "test",
                "worker_fingerprint": config["worker_host_fingerprint"],
            })
        self.assertTrue(result["ok"])
        self.assertEqual([r["operation"] for r in calls], ["worker.capabilities", "task.submit", "task.lookup"])
        self.assertEqual(calls[2]["payload"]["submission_id"], calls[1]["request_id"])
        self.assertNotIn("test", str(calls[2]["payload"]))

    def test_lost_reply_without_receipt_is_uncertain(self):
        config = {"worker_host_fingerprint": "SHA256:" + "a" * 43}
        def exchange(config, request, cancel, discovery):
            if request["operation"] == "worker.capabilities":
                return {"ok": True, "models": ["small"]}
            return {"ok": False, "code": "timeout"}
        with patch.object(compute_handoff, "_exchange_worker_frame", side_effect=exchange):
            result = compute_handoff.request_worker(config, {
                "op": "task.submit", "model": "small", "text": "test",
                "worker_fingerprint": config["worker_host_fingerprint"],
            })
        self.assertEqual(result["code"], "submission_unknown")

    def test_controls_require_original_worker_before_transport(self):
        config = {"worker_host_fingerprint": "SHA256:" + "a" * 43}
        for operation in ("task.get", "task.cancel"):
            for fingerprint in (None, "SHA256:" + "b" * 43):
                with self.subTest(operation=operation, fingerprint=fingerprint), \
                     patch.object(compute_handoff, "_exchange_worker_frame") as exchange:
                    payload = {"op": operation, "task_id": "a" * 32}
                    if fingerprint is not None:
                        payload["worker_fingerprint"] = fingerprint
                    result = compute_handoff.request_worker(config, payload)
                    self.assertEqual(result["code"], "worker_changed")
                    exchange.assert_not_called()

    def test_controls_allow_original_worker(self):
        config = {"worker_host_fingerprint": "SHA256:" + "a" * 43}
        for operation in ("task.get", "task.cancel"):
            with self.subTest(operation=operation), patch.object(
                compute_handoff, "_exchange_worker_frame", return_value={"ok": True}
            ) as exchange:
                result = compute_handoff.request_worker(config, {
                    "op": operation, "task_id": "a" * 32,
                    "worker_fingerprint": config["worker_host_fingerprint"],
                })
                self.assertTrue(result["ok"])
                self.assertEqual(exchange.call_args.args[1]["operation"], operation)

    def test_submit_rejects_changed_worker_before_transport(self):
        config = {"worker_host_fingerprint": "SHA256:" + "a" * 43}
        with patch.object(compute_handoff, "_exchange_worker_frame") as exchange:
            result = compute_handoff.request_worker(config, {
                "op": "task.submit", "model": "small", "text": "private",
                "worker_fingerprint": "SHA256:" + "b" * 43,
            })
        self.assertEqual(result["code"], "worker_changed")
        exchange.assert_not_called()


if __name__ == "__main__":
    unittest.main()
