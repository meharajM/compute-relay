from __future__ import annotations

import unittest
from unittest.mock import patch

from app import relay_app


class WorkerServiceStatusOnlyTests(unittest.TestCase):
    def test_worker_service_does_not_start_an_a2a_listener_or_queue(self):
        class StoppedEvent:
            @staticmethod
            def wait(_timeout):
                return True

        with patch.object(relay_app.platform, "system", return_value="Linux"), \
             patch.object(relay_app.lifecycle, "ssh_server_ready", return_value=True), \
             patch.object(relay_app.lifecycle, "set_worker_service_active",
                          side_effect=[(True, "started"), (True, "stopped")]) as service_state, \
             patch.object(relay_app.BEACON, "start") as beacon_start, \
             patch.object(relay_app.BEACON, "stop") as beacon_stop, \
             patch.object(relay_app, "a2a_queue_loop") as a2a_queue, \
             patch.object(relay_app.threading, "Event", return_value=StoppedEvent()), \
             patch("signal.signal"), \
             patch.object(relay_app.http.server, "ThreadingHTTPServer") as http_server:
            self.assertEqual(relay_app.worker_service_main(), 0)

        beacon_start.assert_called_once_with()
        beacon_stop.assert_called_once_with()
        self.assertEqual(service_state.call_args_list[0].args, (True,))
        self.assertEqual(service_state.call_args_list[1].args, (False,))
        http_server.assert_not_called()
        a2a_queue.assert_not_called()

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
