from __future__ import annotations

import base64
import json
import pathlib
import shutil
import struct
import subprocess
import tempfile
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from http.server import ThreadingHTTPServer
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from unittest.mock import call, patch

from app import relay_app
from app import worker_credentials


def host_public_key(seed=b"h" * 32):
    blob = struct.pack(">I", 11) + b"ssh-ed25519" + struct.pack(">I", 32) + seed
    return "ssh-ed25519 " + base64.b64encode(blob).decode("ascii")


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

    def post(self, path, payload, headers=None):
        request = Request(
            self.base + path, data=json.dumps(payload).encode(), method="POST",
            headers={"Content-Type": "application/json", **(headers or {})},
        )
        try:
            with urlopen(request, timeout=3) as response:
                return response.status, json.loads(response.read())
        except HTTPError as error:
            try:
                return error.code, json.loads(error.read())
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

    def test_unpaired_status_does_not_read_legacy_owner_ssh_configuration(self):
        with tempfile.TemporaryDirectory() as directory:
            config_path = pathlib.Path(directory) / "config.json"
            config_path.write_text(json.dumps({"ssh_host": "owner@worker.example"}), encoding="utf-8")
            with patch.object(relay_app, "CONFIG_PATH", config_path), \
                 patch.object(relay_app, "run_cmd") as run_cmd:
                status, _, body = self.request("/api/status", {"X-Compute-Relay-Token": self.token})
        result = json.loads(body)
        self.assertEqual(status, 200)
        self.assertFalse(result["ok"])
        self.assertEqual(result["code"], "unpaired")
        self.assertIn("No Relay-managed Worker pairing", result["output"])
        run_cmd.assert_not_called()

    def test_worker_credential_approval_is_visible_only_in_worker_mode_and_requires_checkbox(self):
        self.assertIn('id="workerCredentialsCard"', relay_app.HTML)
        self.assertIn('id="hostKeyConfirmation"', relay_app.HTML)
        self.assertIn('id="inspectHostKeyButton"', relay_app.HTML)
        self.assertIn("hostKeyReviewed || !document.getElementById('hostKeyConfirmation').checked", relay_app.HTML)
        self.assertIn('oninput="resetHostKeyReview(', relay_app.HTML)
        self.assertIn("credentialCard.hidden = s.mode !== 'worker' || s.credential_enrollment_supported !== true", relay_app.HTML)
        self.assertIn("worker.credential_enrollment_protocol === 1", relay_app.HTML)
        self.assertIn("Pairing unavailable for this Worker", relay_app.HTML)
        self.assertIn("Check the approval box after verifying this Host key.", relay_app.HTML)
        self.assertIn("window.confirm(`Revoke Worker credential", relay_app.HTML)
        self.assertIn("worker_mode_supported", relay_app.HTML)
        self.assertIn("Worker mode is unavailable on this platform", relay_app.HTML)
        self.assertIn("approved Relay credentials remain authorized for worker.status until explicitly revoked here", relay_app.HTML)
        self.assertIn('id="hostKeyShareStep"', relay_app.HTML)
        self.assertIn('id="hostVerifyStep"', relay_app.HTML)
        self.assertIn("Open one-time share", relay_app.HTML)
        self.assertIn("Eight-digit code", relay_app.HTML)
        self.assertIn("Compare this fingerprint with the Host screen", relay_app.HTML)
        self.assertIn('id="pairingStatus" class="pair-status" role="status" aria-live="polite"', relay_app.HTML)
        self.assertIn("Worker details changed. Compare the fingerprint and prepare the key again.", relay_app.HTML)

    @unittest.skipUnless(shutil.which("node"), "Node is required for UI behavior checks")
    def test_pairing_ui_accepts_older_worker_and_shows_host_fingerprint(self):
        script = relay_app.HTML.split("<script>", 1)[1].split("</script>", 1)[0]
        setup = script[script.index("function setPreparedWorkerKey"):script.index("async function prepareWorkerPairing")]
        cards = script[script.index("function appendWorkerCard"):script.index("function showWorkerPicker")]
        check = r"""
const assert = require('assert');
const elements = {};
function element() {
  return {style: {}, children: [], value: '', checked: false,
    append(...items) { this.children.push(...items); },
    replaceChildren() { this.children = []; },
    addEventListener(name, callback) { this[name] = callback; }};
}
const document = {getElementById(id) { return elements[id] ||= element(); }, createElement: element};
let pairingDraftRevision = 0;
let selected = false;
function preparePair() { selected = true; }
"""
        check += setup + cards + r"""
setPreparedWorkerKey('public-key', 'SHA256:host-fingerprint');
assert.match(elements.hostKeyFingerprint.textContent, /SHA256:host-fingerprint/);
setPreparedWorkerKey('');
assert.strictEqual(elements.hostKeyFingerprint.textContent, '');
const list = element();
renderWorkerList(list, [{hostname: 'older', ip: '192.0.2.8', platform: 'Linux', ssh_port: 22}]);
const [details, actions] = list.children[0].children;
assert.match(details.children[1].textContent, /Pairing support not advertised/);
assert.strictEqual(actions.children[0].textContent, 'Pair Worker');
actions.children[0].click();
assert.strictEqual(selected, true);
"""
        subprocess.run([shutil.which("node"), "-e", check], check=True, capture_output=True, text=True)

    def test_non_linux_platform_cannot_select_or_start_worker_mode(self):
        with patch.object(relay_app.platform, "system", return_value="Darwin"), \
             patch.dict(relay_app.STATE, {"mode": "host", "running": False}):
            ok, message = relay_app.apply_mode("worker")
            self.assertFalse(ok)
            self.assertIn("Use a Linux Worker", message)
            self.assertEqual(relay_app.STATE["mode"], "host")
            with patch.object(relay_app.lifecycle, "start_worker") as start_worker:
                relay_app.STATE["mode"] = "worker"
                ok, message = relay_app.start_role()
            self.assertFalse(ok)
            self.assertIn("Use a Linux Worker", message)
            start_worker.assert_not_called()

    def test_host_pairing_uses_local_token_and_prepare_then_verify_routes(self):
        prepare = {"host": "192.0.2.8", "ssh_port": 2222,
                   "fingerprint": "SHA256:abcdefghijklmnopqrstuvwxyz0123456789ABCDE", "confirmed": True,
                   "worker_platform": "Linux"}
        with patch.dict(relay_app.STATE, {"mode": "host"}):
            status, _ = self.post("/api/pair/prepare", prepare)
            self.assertEqual(status, 403)
            with patch.object(relay_app.pairing, "prepare_worker_pairing", return_value=(
                True, {"public_key": "ssh-ed25519 AAAA", "host": prepare["host"]},
            )) as prepare_pair:
                status, body = self.post("/api/pair/prepare", prepare, {"X-Compute-Relay-Token": self.token})
            self.assertEqual(status, 200)
            self.assertEqual(body["public_key"], "ssh-ed25519 AAAA")
            self.assertEqual(prepare_pair.call_args.args[:4], (
                prepare["host"], prepare["ssh_port"], prepare["fingerprint"], True,
            ))
            self.assertEqual(prepare_pair.call_args.args[4], "Linux")
            self.assertEqual(prepare_pair.call_args.kwargs["config_path"], relay_app.CONFIG_PATH)

            with patch.object(relay_app.pairing, "verify_worker_pairing", return_value=(True, "status received")) as verify_pair:
                status, body = self.post("/api/pair/verify", {"confirmed": True}, {"X-Compute-Relay-Token": self.token})
            self.assertEqual(status, 200)
            self.assertEqual(body["message"], "status received")
            verify_pair.assert_called_once_with(True, config_path=relay_app.CONFIG_PATH)

            # The old password/owner-account route is no longer registered.
            status, _ = self.post("/api/pair", {**prepare, "password": "secret"}, {"X-Compute-Relay-Token": self.token})
            self.assertEqual(status, 404)

    def test_host_pairing_routes_are_disabled_in_worker_mode(self):
        with patch.dict(relay_app.STATE, {"mode": "worker"}), \
             patch.object(relay_app.pairing, "prepare_worker_pairing") as prepare_pair:
            status, body = self.post("/api/pair/prepare", {
                "host": "192.0.2.8", "ssh_port": 22,
                "fingerprint": "SHA256:abcdefghijklmnopqrstuvwxyz0123456789ABCDE", "confirmed": True,
                "worker_platform": "Linux",
            }, {"X-Compute-Relay-Token": self.token})
        self.assertEqual(status, 409)
        self.assertIn("Host mode", body["error"])
        prepare_pair.assert_not_called()

    def test_host_key_share_requires_prepared_pairing_and_returns_no_public_key(self):
        headers = {"X-Compute-Relay-Token": self.token}
        payload = {"confirmed": True}
        with patch.dict(relay_app.STATE, {"mode": "host", "running": False}):
            status, body = self.post("/api/pair/share-start", payload, headers)
        self.assertEqual(status, 409)
        self.assertIn("Start Host", body["error"])

        with tempfile.TemporaryDirectory() as directory:
            config_path = pathlib.Path(directory) / "config.json"
            config_path.write_text("{}", encoding="utf-8")
            with patch.dict(relay_app.STATE, {"mode": "host", "running": True}), \
                 patch.object(relay_app, "CONFIG_PATH", config_path), \
                 patch.object(relay_app.HOST_KEY_SHARE, "start") as start_share:
                status, body = self.post("/api/pair/share-start", payload, headers)
        self.assertEqual(status, 409)
        self.assertIn("Prepare a Worker pairing", body["error"])
        start_share.assert_not_called()

        with tempfile.TemporaryDirectory() as directory:
            config_path = pathlib.Path(directory) / "config.json"
            config_path.write_text(json.dumps({
                "relay_pairing_pending": {
                    "identity_file": "/relay/host-key", "host": "100.64.0.12", "ssh_port": 2222,
                },
            }), encoding="utf-8")
            with patch.dict(relay_app.STATE, {"mode": "host", "running": True}), \
                 patch.object(relay_app, "CONFIG_PATH", config_path), \
                 patch.object(relay_app.pairing, "current_host_identity", return_value={
                     "identity_file": "/relay/host-key", "public_key": host_public_key(),
                     "fingerprint": "SHA256:host-fingerprint",
                 }), \
                 patch.object(relay_app, "get_local_ip", return_value="100.64.0.8") as get_ip, \
                 patch.object(relay_app.HOST_KEY_SHARE, "start", return_value={
                     "host": "100.64.0.8", "port": 49876, "code": "12345678",
                     "fingerprint": "SHA256:host-fingerprint", "expires_in": 120,
                 }) as start_share:
                status, body = self.post("/api/pair/share-start", payload, headers)
        self.assertEqual(status, 200)
        self.assertEqual(body["code"], "12345678")
        self.assertNotIn("public_key", body)
        get_ip.assert_called_once_with(("100.64.0.12", 2222))
        start_share.assert_called_once_with(host_public_key(), "SHA256:host-fingerprint", "100.64.0.8")

    def test_worker_key_fetch_is_linux_worker_only_and_validates_request_fields(self):
        headers = {"X-Compute-Relay-Token": self.token}
        payload = {"host": "192.168.1.8", "port": 49876, "code": "12345678"}
        with patch.dict(relay_app.STATE, {"mode": "host"}), \
             patch.object(relay_app, "fetch_host_key") as fetch:
            status, body = self.post("/api/pair/fetch-host-key", payload, headers)
        self.assertEqual(status, 409)
        self.assertIn("Linux Worker mode", body["error"])
        fetch.assert_not_called()

        with patch.dict(relay_app.STATE, {"mode": "worker"}), \
             patch.object(relay_app.platform, "system", return_value="Linux"), \
             patch.object(relay_app, "fetch_host_key", return_value={
                 "public_key": host_public_key(), "fingerprint": "SHA256:host-fingerprint",
             }) as fetch:
            status, body = self.post("/api/pair/fetch-host-key", payload, headers)
        self.assertEqual(status, 200)
        self.assertIn("public_key", body)
        fetch.assert_called_once_with(payload["host"], payload["port"], payload["code"])

        with patch.dict(relay_app.STATE, {"mode": "worker"}), \
             patch.object(relay_app.platform, "system", return_value="Linux"), \
             patch.object(relay_app, "fetch_host_key") as fetch:
            status, body = self.post("/api/pair/fetch-host-key", {**payload, "unexpected": True}, headers)
        self.assertEqual(status, 400)
        self.assertIn("Only Host address", body["error"])
        fetch.assert_not_called()

    def test_manual_host_key_review_returns_fingerprint_without_enrolling(self):
        headers = {"X-Compute-Relay-Token": self.token}
        key = host_public_key()
        with patch.dict(relay_app.STATE, {"mode": "host"}), \
             patch.object(relay_app.platform, "system", return_value="Linux"):
            status, body = self.post("/api/pair/inspect-host-key", {"public_key": key}, headers)
        self.assertEqual(status, 409)
        self.assertIn("Linux Worker mode", body["error"])

        with patch.dict(relay_app.STATE, {"mode": "worker"}), \
             patch.object(relay_app.platform, "system", return_value="Linux"):
            status, body = self.post("/api/pair/inspect-host-key", {"public_key": key}, headers)
        self.assertEqual(status, 200)
        self.assertEqual(body["fingerprint"], relay_app._normalize_host_public_key(key)[1])

        with patch.dict(relay_app.STATE, {"mode": "worker"}), \
             patch.object(relay_app.platform, "system", return_value="Linux"):
            status, body = self.post("/api/pair/inspect-host-key", {
                "public_key": "ssh-rsa invalid",
            }, headers)
        self.assertEqual(status, 400)
        self.assertIn("ssh-ed25519", body["error"])

        with patch.dict(relay_app.STATE, {"mode": "worker"}), \
             patch.object(relay_app.platform, "system", return_value="Linux"):
            status, body = self.post("/api/pair/inspect-host-key", {
                "public_key": key, "confirmed": True,
            }, headers)
        self.assertEqual(status, 400)
        self.assertIn("Only one Host public key", body["error"])

    def test_pairing_verification_preserves_host_stop_completed_during_status(self):
        headers = {"X-Compute-Relay-Token": self.token}
        original = {"selected_role": "host", "role_running": True}
        pending = {
            "host": "192.0.2.8", "ssh_port": 22,
            "fingerprint": "SHA256:abcdefghijklmnopqrstuvwxyz0123456789ABCDE",
            "identity_file": "fixture-key", "known_hosts_file": "fixture-known-hosts",
            "active_snapshot": relay_app.pairing._pairing_snapshot(original),
        }

        def worker_status(*args):
            status, body = self.post("/api/role/stop", {}, headers)
            if status != 200 or not body["ok"]:
                return {"ok": False, "error": "Host Stop failed during pairing verification."}
            return {"ok": True, "status": {"platform": "Linux"}}

        with tempfile.TemporaryDirectory() as directory:
            config_path = pathlib.Path(directory) / "config.json"
            config_path.write_text(json.dumps({**original, "relay_pairing_pending": pending}), encoding="utf-8")
            with patch.object(relay_app, "CONFIG_PATH", config_path), \
                 patch.dict(relay_app.STATE, {"mode": "host", "running": True}), \
                 patch.object(relay_app, "SCANNER"), \
                 patch("compute_handoff.request_worker", side_effect=worker_status):
                status, body = self.post("/api/pair/verify", {"confirmed": True}, headers)
            saved = json.loads(config_path.read_text(encoding="utf-8"))

        self.assertEqual(status, 200, body)
        self.assertTrue(saved["managed_pairing"])
        self.assertEqual(saved["ssh_host"], pending["host"])
        self.assertIs(saved["role_running"], False)
        self.assertNotIn("relay_pairing_pending", saved)

    def test_overlapping_host_start_waits_for_stop_to_persist(self):
        stopping = threading.Event()
        start_requested = threading.Event()
        allow_stop = threading.Event()

        def stop_scanner():
            stopping.set()
            self.assertTrue(allow_stop.wait(2))

        def request_start():
            start_requested.set()
            return relay_app.start_role()

        with patch.dict(relay_app.STATE, {"mode": "host", "running": True}), \
                patch.object(relay_app, "SCANNER") as scanner, \
                patch.object(relay_app, "persist_role_state") as persist, \
                ThreadPoolExecutor(max_workers=2) as operations:
            scanner.stop.side_effect = stop_scanner
            stop = operations.submit(relay_app.stop_role)
            try:
                self.assertTrue(stopping.wait(2))
                start = operations.submit(request_start)
                self.assertTrue(start_requested.wait(2))
            finally:
                allow_stop.set()
            self.assertTrue(stop.result(timeout=2)[0])
            self.assertEqual(start.result(timeout=2), (True, "Host is running."))
            self.assertIs(relay_app.STATE["running"], True)
        scanner.start.assert_called_once()
        self.assertEqual(persist.call_args_list, [call("host", False), call("host", True)])

    def test_pairing_prepare_rejects_non_linux_worker_platform(self):
        with patch.dict(relay_app.STATE, {"mode": "host"}), \
             patch.object(relay_app.pairing, "prepare_worker_pairing", return_value=(
                 False, "Only Linux Workers are available for this status-only pairing flow."
             )) as prepare_pair:
            status, body = self.post("/api/pair/prepare", {
                "host": "192.0.2.8", "ssh_port": 22,
                "fingerprint": "SHA256:abcdefghijklmnopqrstuvwxyz0123456789ABCDE", "confirmed": True,
                "worker_platform": "Darwin",
            }, {"X-Compute-Relay-Token": self.token})
        self.assertEqual(status, 400)
        self.assertIn("Only Linux Workers", body["error"])
        self.assertEqual(prepare_pair.call_args.args[4], "Darwin")

    def test_worker_credential_routes_require_local_session_and_same_origin(self):
        payload = {"public_key": host_public_key(), "confirmed": True}
        with patch.object(relay_app.lifecycle, "_linux_credential_helper") as helper:
            status, _ = self.post("/api/worker-credentials/enroll", payload)
            self.assertEqual(status, 403)
            status, _ = self.post("/api/worker-credentials/enroll", payload, {
                "X-Compute-Relay-Token": self.token,
                "Origin": "http://attacker.invalid",
            })
            self.assertEqual(status, 403)
            status, _, _ = self.request("/api/worker-credentials", {
                "Origin": "http://attacker.invalid",
                "X-Compute-Relay-Token": self.token,
            })
            self.assertEqual(status, 403)
            status, _ = self.post("/api/worker-credentials/enroll", payload, {
                "X-Compute-Relay-Token": self.token,
                "Host": "attacker.invalid",
            })
            self.assertEqual(status, 403)
            oversized = {"public_key": "x" * (16 * 1024), "confirmed": True}
            status, _ = self.post("/api/worker-credentials/enroll", oversized, {
                "X-Compute-Relay-Token": self.token,
            })
            self.assertEqual(status, 400)
        helper.assert_not_called()

    def test_worker_credential_enrollment_rejects_invalid_key_confirmation_and_duplicate_fields(self):
        with tempfile.TemporaryDirectory() as temporary:
            config_path = pathlib.Path(temporary) / "config.json"
            with patch.object(relay_app, "CONFIG_PATH", config_path), \
                 patch.dict(relay_app.STATE, {"mode": "worker"}), \
                 patch.object(relay_app.platform, "system", return_value="Linux"), \
                 patch.object(relay_app.lifecycle, "_linux_credential_helper") as helper:
                for payload in (
                    {"public_key": "ssh-rsa AAAA", "confirmed": True},
                    {"public_key": host_public_key(), "confirmed": False},
                    {"public_key": host_public_key() + "\nssh-ed25519 AAAA", "confirmed": True},
                ):
                    with self.subTest(payload=payload):
                        status, _ = self.post(
                            "/api/worker-credentials/enroll", payload,
                            {"X-Compute-Relay-Token": self.token},
                        )
                        self.assertEqual(status, 400)
                duplicate = Request(
                    self.base + "/api/worker-credentials/enroll",
                    data=(b'{"public_key":"ssh-ed25519 AAAA","confirmed":true,'
                          b'"confirmed":true}'),
                    method="POST",
                    headers={"Content-Type": "application/json", "X-Compute-Relay-Token": self.token},
                )
                with self.assertRaises(HTTPError) as error:
                    urlopen(duplicate, timeout=3)
                self.assertEqual(error.exception.code, 400)
            helper.assert_not_called()
            self.assertFalse(config_path.exists())

    def test_worker_credential_enrollment_is_disabled_in_host_mode(self):
        with patch.dict(relay_app.STATE, {"mode": "host"}), \
             patch.object(relay_app.platform, "system", return_value="Linux"), \
             patch.object(relay_app.lifecycle, "_linux_credential_helper") as helper:
            status, body = self.post("/api/worker-credentials/enroll", {
                "public_key": host_public_key(), "confirmed": True,
            }, {"X-Compute-Relay-Token": self.token})
        self.assertEqual(status, 409)
        self.assertIn("Worker mode", body["error"])
        helper.assert_not_called()

    def test_worker_identity_failure_is_repair_required_and_does_not_add_key(self):
        with patch.dict(relay_app.STATE, {"mode": "worker"}), \
             patch.object(relay_app.platform, "system", return_value="Linux"), \
             patch.object(relay_app.lifecycle, "_linux_credential_helper", return_value=(
                 False, "An incomplete or unrelated compute-relay identity already exists.",
             )) as helper:
            status, body = self.post("/api/worker-credentials/enroll", {
                "public_key": host_public_key(), "confirmed": True,
            }, {"X-Compute-Relay-Token": self.token})
        self.assertEqual(status, 409)
        self.assertIn("repair-required", body["error"])
        self.assertIn("no credential was added", body["error"])
        helper.assert_called_once_with("identity-ensure")

    def test_worker_credential_mismatched_fingerprint_is_rolled_back(self):
        with tempfile.TemporaryDirectory() as temporary:
            config_path = pathlib.Path(temporary) / "config.json"
            credential_id, host_id = str(uuid.uuid4()), str(uuid.uuid4())
            _, submitted_fingerprint = worker_credentials.validate_ed25519_public_key(host_public_key())
            other_key = host_public_key(b"x" * 32)
            _, wrong_fingerprint = worker_credentials.validate_ed25519_public_key(other_key)
            helper_metadata = {"credential_id": credential_id, "host_id": host_id,
                               "fingerprint": wrong_fingerprint, "grants": ["worker.status"]}
            with patch.object(relay_app, "CONFIG_PATH", config_path), \
                 patch.dict(relay_app.STATE, {"mode": "worker"}), \
                 patch.object(relay_app.platform, "system", return_value="Linux"), \
                 patch.object(relay_app.lifecycle, "_linux_credential_helper", side_effect=[
                     (True, {"ok": True, "identity_ready": True}),
                     (True, {"ok": True, **helper_metadata, "created": True}),
                     (True, {"ok": True, "credential_id": credential_id, "revoked": True}),
                 ]) as helper:
                status, body = self.post("/api/worker-credentials/enroll", {
                    "public_key": host_public_key(), "confirmed": True,
                }, {"X-Compute-Relay-Token": self.token})
            self.assertEqual(status, 502)
            self.assertIn("revoked", body["error"])
            self.assertNotIn(submitted_fingerprint, json.dumps(body))
            self.assertEqual([item.args[0] for item in helper.call_args_list], [
                "identity-ensure", "credential-add", "credential-revoke",
            ])

    def test_worker_credential_revoke_requires_confirmation_and_saved_id(self):
        credential_id = str(uuid.uuid4())
        with patch.dict(relay_app.STATE, {"mode": "worker"}), \
             patch.object(relay_app.platform, "system", return_value="Linux"), \
             patch.object(relay_app.lifecycle, "_linux_credential_helper") as helper:
            status, body = self.post("/api/worker-credentials/revoke", {
                "credential_id": credential_id, "confirmed": False,
            }, {"X-Compute-Relay-Token": self.token})
            self.assertEqual(status, 400)
            status, body = self.post("/api/worker-credentials/revoke", {
                "credential_id": credential_id, "confirmed": True,
            }, {"X-Compute-Relay-Token": self.token})
            self.assertEqual(status, 404)
        helper.assert_not_called()

    def test_worker_credential_enrollment_ensures_then_adds_and_saves_only_server_metadata(self):
        with tempfile.TemporaryDirectory() as temporary:
            config_path = pathlib.Path(temporary) / "config.json"
            config_path.write_text(json.dumps({"target": "host@192.0.2.9", "preserve": {"x": 1}}),
                                   encoding="utf-8")
            config_path.chmod(0o600)
            credential_id, host_id = str(uuid.uuid4()), str(uuid.uuid4())
            normalized, fingerprint = worker_credentials.validate_ed25519_public_key(host_public_key())
            metadata = {"credential_id": credential_id, "host_id": host_id,
                        "fingerprint": fingerprint, "grants": ["worker.status"]}
            helper_result = {"ok": True, **metadata, "created": True}
            with patch.object(relay_app, "CONFIG_PATH", config_path), \
                 patch.dict(relay_app.STATE, {"mode": "worker"}), \
                 patch.object(relay_app.platform, "system", return_value="Linux"), \
                 patch.object(relay_app.lifecycle, "_linux_credential_helper", side_effect=[
                     (True, {"ok": True, "identity_ready": True}), (True, helper_result),
                 ]) as helper:
                status, body = self.post("/api/worker-credentials/enroll", {
                    "public_key": host_public_key() + " local-host", "confirmed": True,
                }, {"X-Compute-Relay-Token": self.token})

            self.assertEqual(status, 200, body)
            self.assertEqual(body["credential"], metadata)
            self.assertEqual(helper.call_args_list, [
                call("identity-ensure"),
                call("credential-add", {"action": "credential-add", "public_key": normalized}),
            ])
            saved = json.loads(config_path.read_text(encoding="utf-8"))
            self.assertEqual(saved["target"], "host@192.0.2.9")
            self.assertEqual(saved["preserve"], {"x": 1})
            self.assertEqual(saved["relay_worker_credentials"], [metadata])
            self.assertNotIn("public_key", saved["relay_worker_credentials"][0])

    def test_concurrent_worker_credential_config_merges_preserve_both_records(self):
        with tempfile.TemporaryDirectory() as temporary:
            config_path = pathlib.Path(temporary) / "config.json"
            config_path.write_text(json.dumps({"target": "host@192.0.2.9"}), encoding="utf-8")
            config_path.chmod(0o600)
            records = []
            for seed in (b"h" * 32, b"x" * 32):
                _, fingerprint = worker_credentials.validate_ed25519_public_key(host_public_key(seed))
                records.append({
                    "credential_id": str(uuid.uuid4()),
                    "host_id": str(uuid.uuid4()),
                    "fingerprint": fingerprint,
                    "grants": ["worker.status"],
                })
            with patch.object(relay_app, "CONFIG_PATH", config_path):
                first = threading.Thread(target=relay_app._save_worker_credential, args=(records[0],))
                second = threading.Thread(target=relay_app._save_worker_credential, args=(records[1],))
                first.start()
                second.start()
                first.join(timeout=5)
                second.join(timeout=5)
            self.assertFalse(first.is_alive())
            self.assertFalse(second.is_alive())
            saved = json.loads(config_path.read_text(encoding="utf-8"))
            self.assertEqual(saved["target"], "host@192.0.2.9")
            self.assertEqual(
                {record["credential_id"] for record in saved["relay_worker_credentials"]},
                {record["credential_id"] for record in records},
            )

    def test_worker_credential_save_failure_rolls_back_only_new_credentials(self):
        with tempfile.TemporaryDirectory() as temporary:
            config_path = pathlib.Path(temporary) / "config.json"
            credential_id, host_id = str(uuid.uuid4()), str(uuid.uuid4())
            _, fingerprint = worker_credentials.validate_ed25519_public_key(host_public_key())
            metadata = {"credential_id": credential_id, "host_id": host_id,
                        "fingerprint": fingerprint, "grants": ["worker.status"]}
            with patch.object(relay_app, "CONFIG_PATH", config_path), \
                 patch.dict(relay_app.STATE, {"mode": "worker"}), \
                 patch.object(relay_app.platform, "system", return_value="Linux"), \
                 patch.object(relay_app, "_save_worker_credential", side_effect=OSError("disk full")), \
                 patch.object(relay_app.lifecycle, "_linux_credential_helper", side_effect=[
                     (True, {"ok": True, "identity_ready": True}),
                     (True, {"ok": True, **metadata, "created": True}),
                     (True, {"ok": True, "credential_id": credential_id, "revoked": True}),
                 ]) as helper:
                status, body = self.post("/api/worker-credentials/enroll", {
                    "public_key": host_public_key(), "confirmed": True,
                }, {"X-Compute-Relay-Token": self.token})
            self.assertEqual(status, 500)
            self.assertIn("new credential was rolled back", body["error"])
            self.assertEqual([item.args[0] for item in helper.call_args_list], [
                "identity-ensure", "credential-add", "credential-revoke",
            ])

        with tempfile.TemporaryDirectory() as temporary:
            config_path = pathlib.Path(temporary) / "config.json"
            credential_id, host_id = str(uuid.uuid4()), str(uuid.uuid4())
            _, fingerprint = worker_credentials.validate_ed25519_public_key(host_public_key())
            metadata = {"credential_id": credential_id, "host_id": host_id,
                        "fingerprint": fingerprint, "grants": ["worker.status"]}
            with patch.object(relay_app, "CONFIG_PATH", config_path), \
                 patch.dict(relay_app.STATE, {"mode": "worker"}), \
                 patch.object(relay_app.platform, "system", return_value="Linux"), \
                 patch.object(relay_app, "_save_worker_credential", side_effect=OSError("disk full")), \
                 patch.object(relay_app.lifecycle, "_linux_credential_helper", side_effect=[
                     (True, {"ok": True, "identity_ready": True}),
                     (True, {"ok": True, **metadata, "created": False}),
                 ]) as helper:
                status, body = self.post("/api/worker-credentials/enroll", {
                    "public_key": host_public_key(), "confirmed": True,
                }, {"X-Compute-Relay-Token": self.token})
            self.assertEqual(status, 500)
            self.assertIn(credential_id, body["error"])
            self.assertIn(fingerprint, body["error"])
            self.assertEqual([item.args[0] for item in helper.call_args_list], [
                "identity-ensure", "credential-add",
            ])

    def test_worker_credential_save_failure_after_replace_cleans_rolled_back_metadata(self):
        with tempfile.TemporaryDirectory() as temporary:
            config_path = pathlib.Path(temporary) / "config.json"
            credential_id, host_id = str(uuid.uuid4()), str(uuid.uuid4())
            _, fingerprint = worker_credentials.validate_ed25519_public_key(host_public_key())
            metadata = {"credential_id": credential_id, "host_id": host_id,
                        "fingerprint": fingerprint, "grants": ["worker.status"]}
            original_write = relay_app.atomic_write_json
            writes = 0

            def write_then_report_sync_error(*args, **kwargs):
                nonlocal writes
                writes += 1
                original_write(*args, **kwargs)
                if writes == 1:
                    raise OSError("directory sync failed after replace")

            with patch.object(relay_app, "CONFIG_PATH", config_path), \
                 patch.dict(relay_app.STATE, {"mode": "worker"}), \
                 patch.object(relay_app.platform, "system", return_value="Linux"), \
                 patch.object(relay_app, "atomic_write_json", side_effect=write_then_report_sync_error), \
                 patch.object(relay_app.lifecycle, "_linux_credential_helper", side_effect=[
                     (True, {"ok": True, "identity_ready": True}),
                     (True, {"ok": True, **metadata, "created": True}),
                     (True, {"ok": True, "credential_id": credential_id, "revoked": True}),
                 ]) as helper:
                status, body = self.post("/api/worker-credentials/enroll", {
                    "public_key": host_public_key(), "confirmed": True,
                }, {"X-Compute-Relay-Token": self.token})
            self.assertEqual(status, 500)
            self.assertIn("new credential was rolled back", body["error"])
            self.assertEqual(json.loads(config_path.read_text())[
                "relay_worker_credentials"], [])
            self.assertEqual([item.args[0] for item in helper.call_args_list], [
                "identity-ensure", "credential-add", "credential-revoke",
            ])

    def test_worker_credential_revoke_requires_saved_id_and_removes_metadata_after_helper_success(self):
        with tempfile.TemporaryDirectory() as temporary:
            config_path = pathlib.Path(temporary) / "config.json"
            credential_id, host_id = str(uuid.uuid4()), str(uuid.uuid4())
            _, fingerprint = worker_credentials.validate_ed25519_public_key(host_public_key())
            metadata = {"credential_id": credential_id, "host_id": host_id,
                        "fingerprint": fingerprint, "grants": ["worker.status"]}
            config_path.write_text(json.dumps({"relay_worker_credentials": [metadata]}), encoding="utf-8")
            config_path.chmod(0o600)
            with patch.object(relay_app, "CONFIG_PATH", config_path), \
                 patch.dict(relay_app.STATE, {"mode": "worker"}), \
                 patch.object(relay_app.platform, "system", return_value="Linux"), \
                 patch.object(relay_app.lifecycle, "_linux_credential_helper", return_value=(
                     True, {"ok": True, "credential_id": credential_id, "revoked": True},
                 )) as helper:
                status, body = self.post("/api/worker-credentials/revoke", {
                    "credential_id": credential_id, "confirmed": True,
                }, {"X-Compute-Relay-Token": self.token})
            self.assertEqual(status, 200, body)
            self.assertTrue(body["revoked"])
            helper.assert_called_once_with("credential-revoke", {
                "action": "credential-revoke", "credential_id": credential_id,
            })
            self.assertEqual(json.loads(config_path.read_text())["relay_worker_credentials"], [])


if __name__ == "__main__":
    unittest.main()
