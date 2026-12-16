import unittest
import uuid
from unittest.mock import patch

import compute_handoff
from app.host_inference import inference_request, validate_result


class HostInferenceTests(unittest.TestCase):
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
        config = {"managed_pairing": True, "selected_role": "host", "role_running": True}
        with patch.object(compute_handoff, "_exchange_worker_frame", return_value={
            "ok": True, "models": ["available"], "operations": ["models.list", "task.submit", "task.get", "task.cancel"],
        }) as exchange:
            result = compute_handoff.request_worker(config, {
                "op": "task.submit", "model": "not-listed", "text": "private text",
            })
        self.assertEqual(result["code"], "capability_unavailable")
        self.assertNotIn("private text", repr(result))
        exchange.assert_called_once()


if __name__ == "__main__":
    unittest.main()
