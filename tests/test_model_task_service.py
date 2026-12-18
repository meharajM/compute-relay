import json
import socket
import tempfile
import threading
import time
import unittest
import uuid
from concurrent.futures import CancelledError
from pathlib import Path
from unittest.mock import patch

from app import task_socket
from app.task_service import INFERENCE_OPERATIONS, TaskService
from app.worker_protocol import ProtocolError, dispatch_request, parse_request_frame


class FakeModel:
    def __init__(self):
        self.release = threading.Event()
        self.emitted = threading.Event()
        self.calls = 0

    def models(self):
        return ["small"]

    def generate(self, model, text, max_tokens, cancel, emit):
        self.calls += 1
        emit("hello ")
        self.emitted.set()
        while not self.release.wait(0.01):
            if cancel.is_set():
                raise CancelledError()
        emit("world")
        return "hello world"


class TaskServiceTests(unittest.TestCase):
    def setUp(self):
        self.owner = str(uuid.uuid4())
        self.other = str(uuid.uuid4())
        self.grants = ["worker.status", "inference", *INFERENCE_OPERATIONS]
        self.records = {owner: {"grants": list(self.grants)} for owner in [self.owner, self.other]}
        self.model = FakeModel()
        self.service = TaskService(self.records.get, self.model)
        self.addCleanup(self.service.close)

    def request(self, op, payload=None, task_id=None):
        data = {"protocol_version": 1, "request_id": str(uuid.uuid4()), "operation": op, "payload": payload or {}}
        if task_id:
            data["task_id"] = task_id
        return parse_request_frame(json.dumps(data).encode() + b"\n")

    def submit(self):
        return self.request("task.submit", {"kind": "generate", "model": "small", "text": "why?", "max_tokens": 12})

    def wait_finished(self, task_id):
        for _ in range(200):
            result = self.service.handle(self.request("task.get", task_id=task_id), self.owner)
            if result["cleanup_complete"]:
                return result
            time.sleep(0.01)
        self.fail("Worker task did not complete")

    def test_progress_retries_ownership_and_terminal_result(self):
        request = self.submit()
        first = self.service.handle(request, self.owner)
        self.assertTrue(self.model.emitted.wait(1))
        get = self.request("task.get", task_id=first["id"])
        self.assertEqual(self.service.handle(get, self.owner)["text"], "hello ")
        self.assertEqual(self.service.handle(request, self.owner)["id"], first["id"])
        with self.assertRaisesRegex(ProtocolError, "unavailable"):
            self.service.handle(get, self.other)
        changed = {**request, "payload": {**request["payload"], "text": "replacement"}}
        with self.assertRaisesRegex(ProtocolError, "different input"):
            self.service.handle(changed, self.owner)
        self.model.release.set()
        self.assertEqual(self.wait_finished(first["id"])["result"], "hello world")
        result = self.service.handle(self.request("task.get", {"after": 6}, first["id"]), self.owner)
        self.assertEqual((result["text"], result["sequence"], result["state"]), ("world", 11, "succeeded"))
        self.assertEqual(self.model.calls, 1)

    def test_update_drain_blocks_new_tasks_and_can_be_cancelled(self):
        self.assertTrue(self.service.prepare_for_update())
        with self.assertRaisesRegex(ProtocolError, "preparing an update"):
            self.service.handle(self.submit(), self.owner)
        self.service.cancel_update()
        first = self.service.handle(self.submit(), self.owner)
        self.assertTrue(self.model.emitted.wait(1))
        self.model.release.set()
        self.assertEqual(self.wait_finished(first["id"])["state"], "succeeded")

    def test_update_drain_refuses_queued_or_running_tasks(self):
        first = self.service.handle(self.submit(), self.owner)
        self.assertTrue(self.model.emitted.wait(1))
        self.assertFalse(self.service.prepare_for_update())
        self.model.release.set()
        self.assertEqual(self.wait_finished(first["id"])["state"], "succeeded")

    def test_root_update_control_is_restricted_and_can_abort(self):
        server = task_socket.TaskSocketServer(self.service)

        def command(frame, peer_uid, *, service_peer=False):
            client, worker = socket.socketpair()
            self.assertTrue(server.slots.acquire(False))
            with patch.object(task_socket, "_peer", return_value=(123, peer_uid, 0)):
                # Unrelated peers are closed before the server reads any data.
                if peer_uid != 0:
                    if service_peer:
                        client.sendall(frame)
                        client.shutdown(socket.SHUT_WR)
                        with patch.object(task_socket.os, "geteuid", return_value=peer_uid):
                            server._handle(worker)
                    else:
                        server._handle(worker)
                    self.assertEqual(client.recv(32), b"")
                    client.close()
                    return b""
                thread = threading.Thread(target=server._handle, args=(worker,))
                thread.start()
                client.sendall(frame)
                client.shutdown(socket.SHUT_WR)
                response = client.recv(32)
                thread.join(1)
            client.close()
            self.assertFalse(thread.is_alive())
            return response

        self.assertEqual(command(task_socket._UPDATE_PREPARE, 0), b"ready\n")
        self.assertEqual(command(task_socket._UPDATE_ABORT, 1000), b"")
        self.assertEqual(command(task_socket._UPDATE_ABORT, 1001, service_peer=True), b"")
        with self.assertRaisesRegex(ProtocolError, "preparing an update"):
            self.service.handle(self.submit(), self.owner)
        self.assertEqual(command(task_socket._UPDATE_ABORT, 0), b"aborted\n")
        self.assertEqual(command(task_socket._UPDATE_PREPARE, 1000), b"")
        self.assertEqual(command(task_socket._UPDATE_ABORT, 1000), b"")
        for frame in (task_socket._UPDATE_PREPARE, task_socket._UPDATE_ABORT):
            self.assertEqual(command(frame, 1001, service_peer=True), b"")
        first = self.service.handle(self.submit(), self.owner)
        self.assertTrue(self.model.emitted.wait(1))
        self.model.release.set()
        self.assertEqual(self.wait_finished(first["id"])["state"], "succeeded")

    def test_receipt_lookup_is_read_only_scoped_and_epoch_bound(self):
        submit = self.submit()
        first = self.service.handle(submit, self.owner)
        from hashlib import sha256
        from app.task_service import _submit_payload
        digest = sha256(json.dumps(_submit_payload(submit["payload"]), sort_keys=True).encode()).hexdigest()
        lookup = self.request("task.lookup", {"submission_id": submit["request_id"], "digest": digest})
        self.assertEqual(self.service.handle(lookup, self.owner)["id"], first["id"])
        with self.assertRaisesRegex(ProtocolError, "unavailable"):
            self.service.handle(lookup, self.other)
        bad = {**lookup, "payload": {**lookup["payload"], "digest": "0" * 64}}
        with self.assertRaisesRegex(ProtocolError, "unavailable"):
            self.service.handle(bad, self.owner)
        self.records[self.owner]["inference_epoch"] = str(uuid.uuid4())
        with self.assertRaisesRegex(ProtocolError, "unavailable"):
            self.service.handle(lookup, self.owner)
        self.assertLessEqual(self.model.calls, 1)

    def test_queue_bound_and_cross_host_cancel(self):
        first = self.service.handle(self.submit(), self.owner)
        self.assertTrue(self.model.emitted.wait(1))
        for _ in range(8):
            queued = self.service.handle(self.submit(), self.owner)
        with self.assertRaisesRegex(ProtocolError, "capacity"):
            self.service.handle(self.submit(), self.owner)
        with self.assertRaisesRegex(ProtocolError, "unavailable"):
            self.service.handle(self.request("task.cancel", task_id=first["id"]), self.other)
        for task in [queued, first]:
            cancel = self.request("task.cancel", task_id=task["id"])
            self.service.handle(cancel, self.owner)
            self.assertEqual(self.wait_finished(task["id"])["state"], "cancelled")

    def test_active_revocation_and_status_only_grants(self):
        request = self.submit()
        first = self.service.handle(request, self.owner)
        self.assertTrue(self.model.emitted.wait(1))
        self.records[self.owner]["grants"].remove("task.submit")
        result = self.wait_finished(first["id"])
        self.assertEqual((result["state"], result["error"], result["result"]), ("failed", "unauthorized", None))
        for op in INFERENCE_OPERATIONS:
            data = self.request(op, task_id=first["id"] if op in ("task.get", "task.cancel") else None)
            denied = dispatch_request(data, {"grants": ["worker.status"]}, credential_id=self.owner)
            self.assertEqual(denied["error"]["code"], "unauthorized")

    def test_permission_change_during_inventory_rejects_submission(self):
        self.records[self.owner]["inference_epoch"] = str(uuid.uuid4())
        def change_permission():
            self.records[self.owner]["inference_epoch"] = str(uuid.uuid4())
            return ["small"]
        with patch.object(self.model, "models", side_effect=change_permission):
            with self.assertRaisesRegex(ProtocolError, "permission changed"):
                self.service.handle(self.submit(), self.owner)
        self.assertFalse(self.service._tasks)

    def test_rapid_permission_change_cancels_old_generation(self):
        self.records[self.owner]["inference_epoch"] = str(uuid.uuid4())
        request = self.submit()
        first = self.service.handle(request, self.owner)
        self.assertTrue(self.model.emitted.wait(1))
        self.records[self.owner]["inference_epoch"] = str(uuid.uuid4())
        for _ in range(200):
            with self.service._changed:
                task = self.service._tasks[first["id"]]
                if task.finished is not None:
                    break
            time.sleep(0.01)
        self.assertEqual((task.state, task.error), ("failed", "unauthorized"))
        with self.assertRaisesRegex(ProtocolError, "permission changed"):
            self.service.handle(self.request("task.get", task_id=first["id"]), self.owner)
        with self.assertRaisesRegex(ProtocolError, "permission changed"):
            self.service.handle(request, self.owner)
        self.model.release.set()
        second = self.service.handle(self.submit(), self.owner)
        self.assertEqual(self.wait_finished(second["id"])["state"], "succeeded")

    def test_deadline_truncation_and_missing_model(self):
        request = self.submit()
        request["payload"]["timeout"] = 1
        first = self.service.handle(request, self.owner)
        self.assertEqual(self.wait_finished(first["id"])["state"], "timed_out")
        with patch.object(self.model, "generate", return_value=None):
            second = self.service.handle(self.submit(), self.owner)
            self.assertEqual(self.wait_finished(second["id"])["error"], "invalid_response")
        request["payload"]["model"] = "missing"
        with self.assertRaisesRegex(ProtocolError, "unavailable"):
            self.service.handle(request, self.other)

    def test_payload_limits_and_bounded_output(self):
        for field, invalid in (("text", "✓" * 5500), ("max_tokens", True), ("timeout", 0),
                               ("kind", "process"), ("model", "invalid\nname"), ("url", "http://localhost")):
            request = self.submit()
            request["payload"][field] = invalid
            with self.subTest(field=field), self.assertRaises(ProtocolError):
                self.service.handle(request, self.owner)
        def overflow(model, text, tokens, cancel, emit):
            emit("✓" * 11000)
        with patch.object(self.model, "generate", side_effect=overflow):
            task = self.service.handle(self.submit(), self.owner)
            result = self.wait_finished(task["id"])
        self.assertEqual((result["error"], result["text"]), ("output_limit", ""))

    def test_capabilities_depend_on_backend_and_grants(self):
        request = self.request("worker.capabilities")
        self.assertEqual(self.service.handle(request, self.owner)["models"], ["small"])
        self.records[self.owner]["grants"].remove("task.cancel")
        self.assertEqual(self.service.handle(request, self.owner)["operations"], [])
        with patch.object(self.model, "models", side_effect=ConnectionError()):
            with self.assertRaises(ProtocolError) as failure:
                self.service.handle(request, self.other)
            self.assertEqual(failure.exception.code, "runtime_unavailable")

    def test_listener_failure_is_reported_and_thread_start_releases_slot(self):
        server = task_socket.TaskSocketServer(self.service)
        server.listener = type("Listener", (), {"accept": lambda _: (_ for _ in ()).throw(OSError("failed"))})()
        server._accept()
        self.assertTrue(server.failed.is_set())
        server = task_socket.TaskSocketServer(self.service)
        sock = unittest.mock.Mock()
        server.listener = type("Listener", (), {"accept": lambda _: (sock, None)})()
        with patch.object(task_socket.threading.Thread, "start", side_effect=RuntimeError("no threads")):
            server._accept()
        self.assertTrue(server.failed.is_set())
        self.assertFalse(server.clients)
        sock.close.assert_called_once()
        self.assertTrue(server.slots.acquire(False))

    @unittest.skipUnless(hasattr(socket, "SO_PEERCRED"), "Linux peer credentials required")
    def test_private_socket_reloads_credential_before_answer(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(task_socket, "SOCKET", Path(tmp) / "tasks.sock"), \
                patch("app.sandbox_runtime.CgroupRoot.for_current_service"):
            stale = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            stale.bind(str(task_socket.SOCKET))
            stale.close()
            server = task_socket.TaskSocketServer(self.service)
            server.start()
            try:
                for grants, expected in [(self.grants, True), (["worker.status"], False)]:
                    self.records[self.owner]["grants"] = grants
                    request = self.request("models.list")
                    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
                        sock.settimeout(2)
                        sock.connect(str(task_socket.SOCKET))
                        sock.sendall(self.owner.encode() + b"\n" + task_socket._encode(request))
                        sock.shutdown(socket.SHUT_WR)
                        reply = json.loads(task_socket._receive(sock))
                    self.assertEqual(reply["request_id"], request["request_id"])
                    self.assertEqual(reply["ok"], expected)
            finally:
                server.close()
