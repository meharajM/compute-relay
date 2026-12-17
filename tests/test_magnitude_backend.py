from __future__ import annotations

import io
import json
import threading
import unittest
from unittest.mock import Mock

from app.magnitude_backend import BASE_URL, MagnitudeBackend


class Response:
    def __init__(self, body): self.body = io.BytesIO(body)
    def __enter__(self): return self
    def __exit__(self, *_): pass
    def read(self, size=-1): return self.body.read(size)
    def readline(self): return self.body.readline()


class MagnitudeBackendTests(unittest.TestCase):
    def test_model_list_is_sanitized_and_request_is_loopback_only(self):
        opener = Mock(return_value=Response(json.dumps({"data": [
            {"id": "qwen"}, {"id": "qwen"}, {"id": "bad\nid"}, {"id": 12},
        ]}).encode()))
        self.assertEqual(MagnitudeBackend(opener).models(), ["qwen"])
        request = opener.call_args.args[0]
        self.assertTrue(request.full_url.startswith(BASE_URL))
        self.assertEqual(opener.call_args.kwargs["timeout"], 30)

    def test_streamed_completion_emits_exact_final_text(self):
        events = [
            {"choices": [{"delta": {"content": "cause "}}]},
            {"choices": [{"delta": {"content": "fix"}, "finish_reason": "stop"}]},
        ]
        body = b"".join(b"data: " + json.dumps(event).encode() + b"\n\n" for event in events) + b"data: [DONE]\n\n"
        opener = Mock(return_value=Response(body))
        emitted = []
        result = MagnitudeBackend(opener).generate("qwen", "why?", 20, threading.Event(), emitted.append)
        self.assertEqual(result, "cause fix")
        self.assertEqual("".join(emitted), result)
        request = opener.call_args.args[0]
        self.assertEqual(request.full_url, BASE_URL + "/chat/completions")
        self.assertEqual(json.loads(request.data)["model"], "qwen")

    def test_malformed_stream_and_cancel_fail_generation(self):
        backend = MagnitudeBackend(Mock(return_value=Response(b"data: nope\n")))
        with self.assertRaisesRegex(RuntimeError, "generation failed"):
            backend.generate("qwen", "why?", 20, threading.Event(), lambda _: None)
        partial = b'data: {"choices":[{"delta":{"content":"partial"}}]}\n'
        with self.assertRaisesRegex(RuntimeError, "incomplete"):
            MagnitudeBackend(Mock(return_value=Response(partial))).generate(
                "qwen", "why?", 20, threading.Event(), lambda _: None,
            )
        with self.assertRaisesRegex(RuntimeError, "incomplete"):
            MagnitudeBackend(Mock(return_value=Response(partial + b"data: [DONE]\n"))).generate(
                "qwen", "why?", 20, threading.Event(), lambda _: None,
            )
        stopped = b'data: {"choices":[{"delta":{},"finish_reason":"stop"}]}\n'
        with self.assertRaisesRegex(RuntimeError, "after finishing"):
            MagnitudeBackend(Mock(return_value=Response(stopped + partial))).generate(
                "qwen", "why?", 20, threading.Event(), lambda _: None,
            )
        cancel = threading.Event()
        cancel.set()
        with self.assertRaisesRegex(RuntimeError, "cancelled"):
            MagnitudeBackend(Mock()).generate("qwen", "why?", 20, cancel, lambda _: None)


if __name__ == "__main__":
    unittest.main()
