from __future__ import annotations

import unittest
from unittest.mock import Mock, patch

from app import relay_app


class WorkerServiceStatusOnlyTests(unittest.TestCase):
    def test_worker_service_does_not_start_an_a2a_listener_or_queue(self):
        events = []

        class TaskServer:
            def __init__(self, _service): pass
            def start(self): events.append("task-start")
            def close(self): events.append("task-stop")

        class StoppedEvent:
            @staticmethod
            def wait(_timeout):
                events.append("wait")
                return True

        def service_state(active):
            events.append("active" if active else "inactive")
            return True, ""

        with patch.object(relay_app.platform, "system", return_value="Linux"), \
             patch.object(relay_app.sandbox_runtime, "validate_worker_sandbox",
                          side_effect=lambda: events.append("sandbox")), \
             patch.object(relay_app.lifecycle, "ssh_server_ready",
                          side_effect=lambda *_: events.append("ssh") or True), \
             patch.object(relay_app.lifecycle, "set_worker_service_active", side_effect=service_state), \
             patch.object(relay_app.lifecycle, "notify_systemd_ready",
                          side_effect=lambda: events.append("ready") or (True, "")) as notify, \
             patch.object(relay_app.BEACON, "start", side_effect=lambda: events.append("beacon-start")) as beacon_start, \
             patch.object(relay_app.BEACON, "stop", side_effect=lambda: events.append("beacon-stop")) as beacon_stop, \
             patch("app.task_service.TaskService"), \
             patch("app.task_socket.TaskSocketServer", TaskServer), \
             patch.object(relay_app, "a2a_queue_loop") as a2a_queue, \
             patch.object(relay_app.threading, "Event", return_value=StoppedEvent()), \
             patch("signal.signal", side_effect=lambda *_: events.append("signals")), \
             patch.object(relay_app.http.server, "ThreadingHTTPServer") as http_server:
            self.assertEqual(relay_app.worker_service_main(), 0)

        beacon_start.assert_called_once_with()
        beacon_stop.assert_called_once_with()
        self.assertEqual(notify.call_count, 1)
        self.assertEqual(events, [
            "sandbox", "ssh", "active", "signals", "signals", "task-start", "beacon-start", "ready", "wait",
            "beacon-stop", "task-stop", "inactive",
        ])
        http_server.assert_not_called()
        a2a_queue.assert_not_called()

    def test_worker_service_fails_closed_when_systemd_readiness_notification_fails(self):
        events = []
        event = Mock()

        class TaskServer:
            def __init__(self, _service): pass
            def start(self): events.append("task-start")
            def close(self): events.append("task-stop")

        def service_state(active):
            events.append("active" if active else "inactive")
            return True, ""

        with patch.object(relay_app.platform, "system", return_value="Linux"), \
             patch.object(relay_app.sandbox_runtime, "validate_worker_sandbox",
                          side_effect=lambda: events.append("sandbox")), \
             patch.object(relay_app.lifecycle, "ssh_server_ready",
                          side_effect=lambda *_: events.append("ssh") or True), \
             patch.object(relay_app.lifecycle, "set_worker_service_active", side_effect=service_state), \
             patch.object(relay_app.lifecycle, "notify_systemd_ready",
                          side_effect=lambda: events.append("ready") or (False, "notify unavailable")), \
             patch.object(relay_app.BEACON, "start", side_effect=lambda: events.append("beacon-start")), \
             patch.object(relay_app.BEACON, "stop", side_effect=lambda: events.append("beacon-stop")), \
             patch("app.task_service.TaskService"), \
             patch("app.task_socket.TaskSocketServer", TaskServer), \
             patch.object(relay_app.threading, "Event", return_value=event), \
             patch("signal.signal"), \
             patch("builtins.print"):
            self.assertEqual(relay_app.worker_service_main(), 1)

        event.wait.assert_not_called()
        self.assertEqual(events, ["sandbox", "ssh", "active", "task-start", "beacon-start", "ready", "beacon-stop", "task-stop", "inactive"])

    def test_worker_service_never_notifies_ready_before_ssh_preflight(self):
        with patch.object(relay_app.platform, "system", return_value="Linux"), \
             patch.object(relay_app.sandbox_runtime, "validate_worker_sandbox"), \
             patch.object(relay_app.lifecycle, "ssh_server_ready", return_value=False), \
             patch.object(relay_app.lifecycle, "set_worker_service_active") as service_state, \
             patch.object(relay_app.lifecycle, "notify_systemd_ready") as notify, \
             patch.object(relay_app.BEACON, "start") as beacon_start, \
             patch("builtins.print"):
            self.assertEqual(relay_app.worker_service_main(), 1)

        service_state.assert_not_called()
        beacon_start.assert_not_called()
        notify.assert_not_called()

    def test_worker_service_fails_closed_when_the_sandbox_is_unavailable(self):
        with patch.object(relay_app.platform, "system", return_value="Linux"), \
             patch.object(relay_app.sandbox_runtime, "validate_worker_sandbox",
                          side_effect=RuntimeError("cgroup.kill unavailable")) as validate, \
             patch.object(relay_app.lifecycle, "ssh_server_ready") as ssh, \
             patch.object(relay_app.lifecycle, "set_worker_service_active") as service_state, \
             patch.object(relay_app.lifecycle, "notify_systemd_ready") as notify, \
             patch("builtins.print"):
            self.assertEqual(relay_app.worker_service_main(), 1)

        validate.assert_called_once_with()
        ssh.assert_not_called()
        service_state.assert_not_called()
        notify.assert_not_called()

    def test_worker_service_fails_closed_when_beacon_socket_setup_fails(self):
        events = []
        event = Mock()

        class TaskServer:
            def __init__(self, _service): pass
            def start(self): events.append("task-start")
            def close(self): events.append("task-stop")

        def service_state(active):
            events.append("active" if active else "inactive")
            return True, ""

        def start_beacon():
            events.append("socket-setup")
            raise OSError("broadcast unavailable")

        with patch.object(relay_app.platform, "system", return_value="Linux"), \
             patch.object(relay_app.sandbox_runtime, "validate_worker_sandbox"), \
             patch.object(relay_app.lifecycle, "ssh_server_ready", return_value=True), \
             patch.object(relay_app.lifecycle, "set_worker_service_active", side_effect=service_state), \
             patch.object(relay_app.lifecycle, "notify_systemd_ready") as notify, \
             patch.object(relay_app.BEACON, "start", side_effect=start_beacon), \
             patch.object(relay_app.BEACON, "stop", side_effect=lambda: events.append("beacon-stop")), \
             patch("app.task_service.TaskService"), \
             patch("app.task_socket.TaskSocketServer", TaskServer), \
             patch.object(relay_app.threading, "Event", return_value=event), \
             patch("signal.signal"), \
             patch("builtins.print"):
            self.assertEqual(relay_app.worker_service_main(), 1)

        self.assertEqual(events, ["active", "task-start", "socket-setup", "beacon-stop", "task-stop", "inactive"])
        event.wait.assert_not_called()
        notify.assert_not_called()

    def test_a2a_task_post_fails_closed_without_worker_dispatch(self):
        handler = object.__new__(relay_app.A2AHandler)
        response = {}
        handler._send_json = lambda payload, status=200: response.update(
            payload=payload, status=status,
        )

        with patch.object(relay_app, "run_worker_op", side_effect=AssertionError("task dispatch attempted")) as dispatch:
            handler.do_POST()

        dispatch.assert_not_called()
        self.assertEqual(response["status"], 503)
        self.assertEqual(response["payload"]["code"], "capability_unavailable")


if __name__ == "__main__":
    unittest.main()
