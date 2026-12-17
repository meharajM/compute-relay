"""Small client for an owner-managed Magnitude server on Worker loopback."""

from contextlib import closing, contextmanager, suppress
from http.client import HTTPConnection, HTTPException
import json
import socket
import threading
import time
from urllib.request import Request

from app.task_service import MAX_OUTPUT_BYTES, MAX_TASK_SECONDS, _model_id
from app.worker_protocol import ProtocolError

BASE_URL = "http://127.0.0.1:10100/inference/v1"
TIMEOUT = 30
INVENTORY_SECONDS = 3
MAX_RESPONSE_BYTES = 512 * 1024


def _stream_lines(response):
    # read1 returns available bytes without waiting for a whole buffered chunk.
    read = getattr(response, "read1", response.read)
    remaining = MAX_RESPONSE_BYTES
    buffer = bytearray()
    while chunk := read(min(8192, remaining + 1)):
        remaining -= len(chunk)
        if remaining < 0:
            raise RuntimeError("Magnitude generation response exceeds limit.")
        buffer.extend(chunk)
        lines = buffer.split(b"\n")
        buffer = lines.pop()
        for line in lines:
            # SSE permits CRLF as well as LF. A CR may arrive in a separate read.
            yield line.removesuffix(b"\r")


class MagnitudeBackend:
    def __init__(self, opener=None):
        self._opener = opener

    @contextmanager
    def _open(self, request, cancel=None):
        if self._opener is not None:
            with self._opener(request, timeout=TIMEOUT) as response:
                yield response
            return

        # A fixed connection never follows redirects or environment proxy settings.
        budget = INVENTORY_SECONDS if cancel is None else MAX_TASK_SECONDS
        deadline = time.monotonic() + budget
        with closing(HTTPConnection("127.0.0.1", 10100, timeout=1)) as connection:
            connection.connect()
            connection.sock.settimeout(budget)
            finished = threading.Event()
            # Keep a handle even if HTTPConnection detaches a Connection: close response.
            with connection.sock.dup() as control:
                def interrupt():
                    while not finished.wait(0.1):
                        if time.monotonic() >= deadline or (cancel is not None and cancel.is_set()):
                            with suppress(OSError):
                                control.shutdown(socket.SHUT_RDWR)
                            return

                watcher = threading.Thread(target=interrupt, daemon=True, name="relay-model-interrupt")
                watcher.start()
                try:
                    if cancel is not None and cancel.is_set():
                        raise RuntimeError("Magnitude generation cancelled.")
                    connection.request(request.get_method(), request.selector, request.data, dict(request.header_items()))
                    with connection.getresponse() as response:
                        if response.status != 200:
                            raise RuntimeError("Magnitude rejected the request.")
                        yield response
                finally:
                    finished.set()
                    watcher.join()

    def models(self):
        request = Request(BASE_URL + "/models", headers={"Accept": "application/json"})
        try:
            with self._open(request) as response:
                body = response.read(MAX_RESPONSE_BYTES + 1)
        except (OSError, HTTPException) as error:
            raise RuntimeError("Magnitude is unavailable on Worker loopback.") from error
        if len(body) > MAX_RESPONSE_BYTES:
            raise RuntimeError("Magnitude model response exceeds limit.")
        try:
            data = json.loads(body).get("data")
        except (AttributeError, ValueError, RecursionError) as error:
            raise RuntimeError("Magnitude returned an invalid model list.") from error
        if not isinstance(data, list):
            raise RuntimeError("Magnitude returned an invalid model list.")
        return list(dict.fromkeys(item["id"] for item in data
                                  if isinstance(item, dict) and _model_id(item.get("id"))))[:64]

    def generate(self, model, text, max_tokens, cancel, emit):
        if cancel.is_set():
            raise RuntimeError("Magnitude generation cancelled.")
        payload = json.dumps({"model": model, "messages": [{"role": "user", "content": text}],
                              "max_tokens": max_tokens, "stream": True}).encode()
        request = Request(BASE_URL + "/chat/completions", data=payload,
                          headers={"Content-Type": "application/json", "Accept": "text/event-stream"})
        output = []
        output_bytes = 0
        complete = False
        stopped = False
        try:
            with self._open(request, cancel) as response:
                for line in _stream_lines(response):
                    if cancel.is_set():
                        break
                    if not line or line.startswith(b":"):
                        continue
                    if not line.startswith(b"data:"):
                        raise RuntimeError("Magnitude returned an invalid stream.")
                    chunk = line[5:].strip()
                    if chunk == b"[DONE]":
                        complete = stopped
                        break
                    event = json.loads(chunk)
                    if not isinstance(event, dict) or "error" in event:
                        raise RuntimeError("Magnitude generation failed.")
                    if event.get("choices") == [] and "usage" in event:
                        continue
                    choices = event["choices"]
                    if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict):
                        raise RuntimeError("Magnitude returned an invalid choice.")
                    if stopped:
                        raise RuntimeError("Magnitude returned data after finishing.")
                    choice = choices[0]
                    reason = choice.get("finish_reason")
                    if reason == "length":
                        raise ProtocolError("output_limit", "Generation reached the token limit.")
                    if reason not in (None, "stop"):
                        raise RuntimeError("Magnitude did not finish text generation.")
                    delta = choice.get("delta", {})
                    if not isinstance(delta, dict) or delta.get("tool_calls") or delta.get("function_call"):
                        raise RuntimeError("Magnitude returned a non-text response.")
                    value = delta.get("content")
                    if value is not None and not isinstance(value, str):
                        raise RuntimeError("Magnitude returned invalid text.")
                    if reason == "stop":
                        stopped = True
                    if value:
                        output_bytes += len(value.encode())
                        if output_bytes > MAX_OUTPUT_BYTES:
                            raise ProtocolError("output_limit", "Magnitude output exceeds limit.")
                        output.append(value)
                        emit(value)
        except (OSError, HTTPException, json.JSONDecodeError, UnicodeError, RecursionError, KeyError, TypeError) as error:
            raise RuntimeError("Magnitude generation failed.") from error
        if cancel.is_set():
            raise RuntimeError("Magnitude generation cancelled.")
        if not complete or not output:
            raise RuntimeError("Magnitude returned an incomplete generation.")
        return "".join(output)
