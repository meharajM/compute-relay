from __future__ import annotations

import json
from http.server import ThreadingHTTPServer
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from unittest.mock import patch

from app import relay_app


class DesktopBackendSecurityTests(unittest.TestCase):
    def setUp(self):
        self.token = "a" * 64
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), relay_app.Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"
        self.environment = patch.dict("os.environ", {"COMPUTE_RELAY_SESSION_TOKEN": self.token})
        self.environment.start()

    def tearDown(self):
        self.environment.stop()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def request(self, path, headers=None):
        try:
            with urlopen(Request(self.base + path, headers=headers or {}), timeout=3) as response:
                return response.status, response.headers, response.read()
        except HTTPError as error:
            try:
                return error.code, error.headers, error.read()
            finally:
                error.close()

    def test_root_requires_token_and_does_not_embed_it_in_the_app_document(self):
        status, _, _ = self.request("/")
        self.assertEqual(status, 403)
        status, headers, body = self.request("/", {"X-Compute-Relay-Token": self.token})
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("Cache-Control"), "no-store")
        self.assertNotIn(self.token.encode(), body)

    def test_api_rejects_missing_or_cross_origin_token(self):
        status, _, _ = self.request("/api/state")
        self.assertEqual(status, 403)
        status, _, _ = self.request("/api/state", {
            "X-Compute-Relay-Token": self.token,
            "Origin": "http://attacker.invalid",
        })
        self.assertEqual(status, 403)

    def test_api_accepts_the_private_session_token(self):
        with patch.dict("os.environ", {"COMPUTE_RELAY_APP_VERSION": "0.2.0"}):
            status, _, body = self.request("/api/state", {"X-Compute-Relay-Token": self.token})
        self.assertEqual(status, 200)
        state = json.loads(body)
        self.assertIn(state["mode"], ("host", "worker"))
        self.assertIn("role_running", state)
        self.assertEqual(state["app_version"], "0.2.0")

    def test_pair_api_requires_session_token_and_forwards_confirmation(self):
        payload = {
            "target": "dev@192.0.2.8", "ssh_port": 2222,
            "fingerprint": "SHA256:abcdefghijklmnopqrstuvwxyz0123456789ABCDE",
            "confirmed": True, "password": "temporary-secret",
        }
        request = Request(
            self.base + "/api/pair", data=json.dumps(payload).encode(), method="POST",
            headers={"Content-Type": "application/json"},
        )
        with self.assertRaises(HTTPError) as denied:
            urlopen(request, timeout=3)
        self.assertEqual(denied.exception.code, 403)
        with patch.object(relay_app.pairing, "pair_worker", return_value=(True, "paired")) as pair:
            request = Request(
                self.base + "/api/pair", data=json.dumps(payload).encode(), method="POST",
                headers={"Content-Type": "application/json", "X-Compute-Relay-Token": self.token},
            )
            with urlopen(request, timeout=3) as response:
                body = json.loads(response.read())
        self.assertEqual(body["message"], "paired")
        self.assertEqual(pair.call_args.args[:4], ("dev@192.0.2.8", 2222, payload["fingerprint"], True))
        self.assertEqual(pair.call_args.args[4], payload["password"])
        self.assertEqual(pair.call_args.kwargs["config_path"], relay_app.CONFIG_PATH)


if __name__ == "__main__":
    unittest.main()
