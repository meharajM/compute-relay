"""Credential-bound, in-memory text generation tasks in the managed Worker."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from hashlib import sha256
import json
import threading
import time
import uuid

from app.worker_protocol import ProtocolError, _load_credential, _text_size


INFERENCE_OPERATIONS = ("worker.capabilities", "models.list", "task.submit", "task.get", "task.cancel")
MAX_TEXT_BYTES = 16 * 1024
MAX_OUTPUT_BYTES = 32 * 1024
MAX_TASK_SECONDS = 300
MAX_QUEUE = 8
MAX_RECORDS = 64
RETENTION_SECONDS = 300


@dataclass
class _Task:
    owner: str
    request_id: str
    digest: bytes
    payload: dict
    deadline: float
    epoch: str | None = None
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    state: str = "queued"
    text: str = ""
    size: int = 0
    cancel: threading.Event = field(default_factory=threading.Event)
    stop_reason: str | None = None
    error: str | None = None
    finished: float | None = None

    def snapshot(self, after=0):
        if type(after) is not int or not 0 <= after <= len(self.text):
            raise ProtocolError("invalid_request", "Invalid progress offset.")
        return {"id": self.id, "state": self.state, "sequence": len(self.text),
                "text": self.text[after:], "result": self.text if self.state == "succeeded" else None,
                "error": self.error, "cleanup_complete": self.finished is not None}


def _model_id(value):
    return (isinstance(value, str) and value.isprintable() and value == value.strip() and
            0 < len(value.encode("utf-8")) <= 256)


def _submit_payload(payload):
    if set(payload) - {"kind", "model", "text", "max_tokens", "timeout"} or payload.get("kind") != "generate":
        raise ProtocolError("invalid_request", "Expected a text generation task.")
    if not _model_id(payload.get("model")):
        raise ProtocolError("invalid_request", "Invalid local model ID.")
    if (not isinstance(payload.get("text"), str) or not payload["text"].strip() or
            _text_size(payload["text"]) > MAX_TEXT_BYTES):
        raise ProtocolError("invalid_request", "Text must contain between 1 and 16384 UTF-8 bytes.")
    if type(payload.get("max_tokens")) is not int or not 1 <= payload["max_tokens"] <= 1024:
        raise ProtocolError("invalid_request", "Output budget must be between 1 and 1024 tokens.")
    timeout = payload.get("timeout", 120)
    if type(timeout) is not int or not 1 <= timeout <= MAX_TASK_SECONDS:
        raise ProtocolError("invalid_request", "Timeout must be between 1 and 300 seconds.")
    return dict(payload, timeout=timeout)


class TaskService:
    def __init__(self, credential_loader=_load_credential, model_backend=None):
        self._load = credential_loader
        self._backend = model_backend
        self._changed = threading.Condition()
        self._tasks = {}
        self._pending = deque()
        self._active = None
        self._closed = False
        self._draining = False
        self._stop = threading.Event()
        self._runner = threading.Thread(target=self._run, name="relay-model", daemon=True)
        self._monitor = threading.Thread(target=self._watch, name="relay-task-monitor", daemon=True)
        self._runner.start()
        self._monitor.start()

    def _authorize(self, owner, op):
        record = self._load(owner)
        grants = record.get("grants") if isinstance(record, dict) else None
        if not isinstance(grants, list) or op not in INFERENCE_OPERATIONS or "inference" not in grants or op not in grants:
            raise ProtocolError("unauthorized", "Credential lacks this model operation.")
        if op == "task.submit" and not all(name in grants for name in ("task.get", "task.cancel")):
            raise ProtocolError("unauthorized", "Task controls require approval.")
        return record

    def _authorize_task(self, task):
        if self._authorize(task.owner, "task.submit").get("inference_epoch") != task.epoch:
            raise ProtocolError("unauthorized", "Inference permission changed.")

    def _models(self):
        if self._backend is None:
            raise ProtocolError("runtime_unavailable", "The Worker model runtime is unavailable.")
        try:
            models = self._backend.models()
        except (OSError, RuntimeError, ValueError) as error:
            raise ProtocolError("runtime_unavailable", "Could not read the Worker model inventory.") from error
        if (not isinstance(models, list) or len(models) > 64 or not all(_model_id(m) for m in models)
                or len(set(models)) != len(models)):
            raise ProtocolError("runtime_unavailable", "The Worker model inventory is invalid.")
        return models

    def handle(self, request, credential_id):
        op, payload = request["operation"], request["payload"]
        initial_epoch = self._authorize(credential_id, "task.get" if op == "task.lookup" else op).get("inference_epoch")
        with self._changed:
            if self._closed:
                raise ProtocolError("worker_stopped", "Worker task service has stopped.")
        if op in ("worker.capabilities", "models.list"):
            models = self._models()
            grants = self._authorize(credential_id, op)["grants"]
            with self._changed:
                if self._closed:
                    raise ProtocolError("worker_stopped", "Worker task service has stopped.")
            if op == "models.list":
                return {"models": models}
            complete = all(name in grants for name in INFERENCE_OPERATIONS)
            return {"operations": list(INFERENCE_OPERATIONS) if models and complete else [], "models": models if complete else []}
        if op == "task.lookup":
            with self._changed:
                for task in self._tasks.values():
                    if (task.owner == credential_id and task.request_id == payload["submission_id"]
                            and task.digest.hex() == payload["digest"]):
                        if self._authorize(credential_id, "task.get").get("inference_epoch") != task.epoch:
                            break
                        return task.snapshot()
            raise ProtocolError("task_not_found", "Submission receipt is unavailable.")
        if op == "task.submit":
            validated = _submit_payload(payload)
            deadline = time.monotonic() + validated["timeout"]
            digest = sha256(json.dumps(validated, sort_keys=True).encode()).digest()
            with self._changed:
                existing = self._retry(credential_id, request["request_id"], digest)
                if existing:
                    return existing.snapshot()
            models = self._models()
            self._authorize(credential_id, op)
            if validated["model"] not in models:
                raise ProtocolError("capability_unavailable", "Selected local model is unavailable.")
            with self._changed:
                existing = self._retry(credential_id, request["request_id"], digest)
                if existing:
                    return existing.snapshot()
                if self._closed:
                    raise ProtocolError("worker_stopped", "Worker task service has stopped.")
                if self._draining:
                    raise ProtocolError("worker_updating", "Worker is preparing an update.")
                if (len(self._pending) + int(self._active is not None) >= MAX_QUEUE + 1 or
                    len(self._tasks) >= MAX_RECORDS):
                    raise ProtocolError("queue_full", "Worker task capacity is full.")
                record = self._authorize(credential_id, op)
                if record.get("inference_epoch") != initial_epoch:
                    raise ProtocolError("unauthorized", "Inference permission changed.")
                task = _Task(credential_id, request["request_id"], digest, validated, deadline,
                             epoch=record.get("inference_epoch"))
                self._tasks[task.id] = task
                self._pending.append(task)
                self._changed.notify()
                return task.snapshot()
        with self._changed:
            task = self._tasks.get(request.get("task_id"))
            if task is None or task.owner != credential_id:
                raise ProtocolError("task_not_found", "Task is unavailable.")
            if self._authorize(credential_id, op).get("inference_epoch") != task.epoch:
                raise ProtocolError("unauthorized", "Inference permission changed.")
            if op == "task.cancel":
                self._cancel(task, "cancelled")
            elif op != "task.get":
                raise ProtocolError("capability_unavailable", "Operation is unavailable.")
            return task.snapshot(payload.get("after", 0))

    def _retry(self, owner, request_id, digest):
        for task in self._tasks.values():
            if task.owner == owner and task.request_id == request_id:
                if task.digest != digest:
                    raise ProtocolError("invalid_request", "Submission ID already used for different input.")
                self._authorize_task(task)
                return task
        return None

    def prepare_for_update(self):
        """Block new tasks only when the queue and active generation are idle."""
        with self._changed:
            if self._closed or self._active is not None or self._pending:
                return False
            self._draining = True
            return True

    def cancel_update(self):
        """Resume task submissions if the package manager cannot restart us."""
        with self._changed:
            self._draining = False
            self._changed.notify_all()

    def _cancel(self, task, reason):
        if task.finished is None and task.stop_reason is None:
            task.stop_reason = reason
            task.cancel.set()
            if task.state == "queued":
                self._pending.remove(task)
                self._finish(task)

    def _finish(self, task, failure=None):
        code = task.stop_reason or failure
        task.error = code
        task.state = {"cancelled": "cancelled", "timed_out": "timed_out"}.get(code, "failed" if code else "succeeded")
        task.finished = time.monotonic()
        task.payload.clear()

    def _watch(self):
        while not self._stop.wait(0.2):
            with self._changed:
                tasks = list(self._tasks.values())
            epochs = {}
            for task in tasks:
                if task.finished is None and task.owner not in epochs:
                    try:
                        epochs[task.owner] = self._authorize(task.owner, "task.submit").get("inference_epoch")
                    except Exception:
                        epochs[task.owner] = False
                authorized = task.finished is not None or epochs.get(task.owner) == task.epoch
                with self._changed:
                    now = time.monotonic()
                    if task.finished is not None:
                        if now - task.finished >= RETENTION_SECONDS:
                            self._tasks.pop(task.id, None)
                    elif not authorized:
                        self._cancel(task, "unauthorized")
                    elif now >= task.deadline:
                        self._cancel(task, "timed_out")
            tasks.clear()
            task = None

    def _run(self):
        while True:
            with self._changed:
                self._changed.wait_for(lambda: self._closed or self._pending)
                if self._closed:
                    return
                task = self._active = self._pending.popleft()
                task.state = "running"

            self._generate_task(task)
            del task

    def _generate_task(self, task):
        def emit(chunk):
            with self._changed:
                if task.cancel.is_set():
                    raise ProtocolError("cancelled", "Generation stopped.")
                if not isinstance(chunk, str):
                    raise ProtocolError("invalid_response", "Invalid model output.")
                size = len(chunk.encode("utf-8"))
                if task.size + size > MAX_OUTPUT_BYTES:
                    raise ProtocolError("output_limit", "Generation exceeded output limit.")
                task.text += chunk
                task.size += size

        failure = None
        try:
            self._authorize_task(task)
            with self._changed:
                if task.stop_reason or task.cancel.is_set():
                    raise ProtocolError(task.stop_reason or "cancelled", "Generation stopped.")
                if time.monotonic() >= task.deadline:
                    task.stop_reason = "timed_out"
                    task.cancel.set()
                    raise ProtocolError("timed_out", "Generation exceeded its time limit.")
            final = self._backend.generate(task.payload["model"], task.payload["text"],
                                           task.payload["max_tokens"], task.cancel, emit)
            self._authorize_task(task)
            if not isinstance(final, str) or not final.strip() or final != task.text:
                raise ProtocolError("invalid_response", "Generation did not return a complete answer.")
        except ProtocolError as error:
            failure = error.code
        except Exception:
            failure = "model_failed"
        finally:
            with self._changed:
                if time.monotonic() >= task.deadline and not task.stop_reason:
                    task.stop_reason = "timed_out"
                self._finish(task, failure)
                self._active = None
                self._changed.notify_all()

    def close(self):
        with self._changed:
            self._closed = True
            for task in self._tasks.values():
                self._cancel(task, "worker_stopped")
            self._changed.notify_all()
        self._stop.set()
        self._runner.join()
        self._monitor.join()
