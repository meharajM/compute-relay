from __future__ import annotations

import base64
import io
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
from unittest.mock import Mock, call, patch

from app import pairing_transfer
from app import relay_app
from app import worker_credentials


def host_public_key(seed=b"h" * 32):
    blob = struct.pack(">I", 11) + b"ssh-ed25519" + struct.pack(">I", 32) + seed
    return "ssh-ed25519 " + base64.b64encode(blob).decode("ascii")


class SetupUITests(unittest.TestCase):
    def test_desktop_document_title_uses_product_name(self):
        self.assertIn("<title>Compute Relay</title>", relay_app.HTML)
        self.assertNotIn("<title>Compute Relay App</title>", relay_app.HTML)

    def test_worker_refresh_pending_message_tracks_running_state(self):
        pending = Mock()
        pending.lstat.side_effect = FileNotFoundError
        with patch.object(relay_app, "WORKER_UPDATE_PENDING", pending), \
                patch.object(pending, "lstat", side_effect=FileNotFoundError):
            self.assertEqual(relay_app._worker_update_pending_message(True), "")
        regular_file = Mock()
        info = type("Info", (), {"st_mode": relay_app.stat.S_IFREG | 0o644, "st_uid": 0})()
        with patch.object(relay_app, "WORKER_UPDATE_PENDING", regular_file), \
                patch.object(regular_file, "lstat", return_value=info):
            self.assertIn("Finish any current task", relay_app._worker_update_pending_message(True))
            self.assertIn("Start Worker", relay_app._worker_update_pending_message(False))

    def test_setup_check_only_inspects_selected_role_for_local_authenticated_get(self):
        checks = Mock()

        def request(method="GET", suffix="", token="session", origin="", client="127.0.0.1"):
            connection = Mock()
            connection.makefile.return_value = io.BytesIO((
                f"{method} /api/setup/check{suffix} HTTP/1.0\r\n"
                f"Host: 127.0.0.1:8766\r\nX-Compute-Relay-Token: {token}\r\n"
                f"Origin: {origin}\r\n\r\n"
            ).encode())
            relay_app.Handler(connection, (client, 1234), Mock(server_address=("127.0.0.1", 8766)))
            response = b"".join(c.args[0] for c in connection.sendall.call_args_list)
            head, body = response.split(b"\r\n\r\n", 1)
            return int(head.split()[1]), body

        with patch.dict("sys.modules", {"app.setup_checks": checks}), patch.dict(relay_app.STATE), \
                patch.dict("os.environ", {"COMPUTE_RELAY_SESSION_TOKEN": "session"}):
            self.assertEqual(request(token="")[0], 403)
            self.assertEqual(request(origin="https://example.org")[0], 403)
            self.assertEqual(request(client="192.0.2.1")[0], 403)
            self.assertEqual(request(suffix="?role=worker")[0], 400)
            self.assertEqual(request(method="POST")[0], 404)
            checks.inspect_setup.assert_not_called()
            for role in ("host", "worker"):
                relay_app.STATE["mode"] = role
                before = relay_app.STATE.copy()
                report = {"role": role, "components": [
                    {"id": "ssh", "state": "ready", "detail": "Found", "required": True},
                ]}
                checks.inspect_setup.return_value = report
                status, body = request()
                self.assertEqual(status, 200)
                self.assertEqual(json.loads(body), report)
                self.assertEqual(relay_app.STATE, before)
            self.assertEqual(checks.inspect_setup.call_args_list, [call("host"), call("worker")])
            checks.inspect_setup.side_effect = OSError("private path")
            status, body = request()
            self.assertEqual(status, 503)
            self.assertNotIn(b"private path", body)

    @unittest.skipUnless(shutil.which("node"), "Node is required for UI behavior checks")
    def test_setup_renderer_and_electron_allowlist(self):
        main = (pathlib.Path(__file__).resolve().parents[1] / "desktop-app/main.js").read_text()
        routes = main[main.index("const API_ROUTES"):main.index("function authorizeRelayDocument")]
        html = relay_app.HTML
        self.assertIn('onclick="checkSetup()"', html)
        self.assertIn('id="setupStatus" role="status"', html)
        start = html[html.index("async function toggleRole"):html.index("let pairingDraftRevision")]
        self.assertIn("if (!running)", start)
        self.assertIn("await reviewSetupChanges()", start)
        renderer = html[html.index("async function checkSetup"):html.index("async function setMode")]
        check = routes + renderer + r"""
const assert = require('assert');
const route = '/api/setup/check';
assert(API_ROUTES.has('GET ' + route));
assert(!API_ROUTES.has('POST ' + route));
assert(!API_ROUTES.has('POST /api/role/start'));
const checkSetupButton = {dataset: {role: 'host'}};
const rows = [];
const setupStatus = {append(row) { rows.push(row.textContent); }};
const document = {
  getElementById(id) { return {checkSetup: checkSetupButton, setupStatus}[id]; },
  createElement() { return {}; }
};
const calls = [];
async function api(...args) {
  calls.push(args);
  return {role: 'host', components: [
    {id: 'ssh', required: true, state: 'ready', detail: '<test>'},
    {id: 'ai', required: false, state: 'missing', detail: 'Unavailable'}
  ]};
}
(async () => {
  await checkSetup();
  assert.deepStrictEqual(calls, [[route]]);
  assert.match(rows[0], /ssh.*required.*ready.*<test>/);
  assert.match(rows[1], /ai.*optional.*missing.*Unavailable/);
  assert.strictEqual(checkSetupButton.disabled, false);
  const pending = checkSetup();
  checkSetupButton.dataset.role = 'worker';
  setupStatus.textContent = '';
  await pending;
  assert.strictEqual(setupStatus.textContent, '');
  assert.strictEqual(rows.length, 2);
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
        subprocess.run([shutil.which("node"), "-e", check], check=True)


class DesktopBackendSecurityTests(unittest.TestCase):
    def setUp(self):
        self.token = "a" * 64
        relay_app.WORKER_PAIRING_REVIEW = None
        relay_app.PAIRING_REVIEW = None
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

    def test_setup_and_runtime_routes_require_auth_and_a_review_id(self):
        setup = Mock()
        setup.plan.return_value = {
            "state": "changes", "reason": "Review setup.", "revision": "a" * 64,
            "changes": [{"id": "worker", "description": "Start Worker", "privileged": True, "bytes": 0}],
            "review": "setup-review",
        }
        setup.start.return_value = {"id": "setup-operation", "state": "applying"}
        runtime = Mock()
        runtime.plan.return_value = {
            "state": "changes", "reason": "Review Magnitude.", "changes": [],
            "revision": "b" * 64, "review": "runtime-review", "offer": {"version": "0.3.37"},
        }
        runtime.start.return_value = {"id": "runtime-operation", "state": "applying"}
        with patch.object(relay_app, "STATE", {"mode": "worker", "running": False}), \
             patch.object(relay_app, "setup_operations", setup), \
             patch.object(relay_app, "RUNTIME_OPERATIONS", runtime):
            self.assertEqual(self.request("/api/setup/plan")[0], 403)
            self.assertEqual(self.request("/api/worker-runtime/offer")[0], 403)
            self.assertEqual(self.request("/api/setup/plan?unexpected=1", {
                "X-Compute-Relay-Token": self.token,
            })[0], 400)
            status, _, body = self.request("/api/setup/plan", {
                "X-Compute-Relay-Token": self.token,
            })
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(body)["review"], "setup-review")
            self.assertEqual(self.post("/api/setup/start", {"id": "setup-review"})[0], 403)
            self.assertEqual(self.post("/api/setup/start", {"id": "setup-review", "extra": True}, {
                "X-Compute-Relay-Token": self.token,
            })[0], 409)
            self.assertEqual(self.post("/api/setup/start", {"id": "setup-review"}, {
                "X-Compute-Relay-Token": self.token,
            }), (200, {"id": "setup-operation", "state": "applying"}))
            status, _, body = self.request("/api/worker-runtime/offer", {
                "X-Compute-Relay-Token": self.token,
            })
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(body)["review"], "runtime-review")
            self.assertEqual(self.post("/api/worker-runtime/install", {"id": "runtime-review"}, {
                "X-Compute-Relay-Token": self.token,
            }), (200, {"id": "runtime-operation", "state": "applying"}))
        setup.plan.assert_called_once_with("worker", relay_app.review_setup)
        self.assertEqual(setup.start.call_args.args[:2], ("setup-review", "worker"))
        runtime.plan.assert_called_once_with("worker", relay_app.review_runtime)
        self.assertEqual(runtime.start.call_args.args[:2], ("runtime-review", "worker"))

    def test_worker_model_check_uses_local_runtime_only_in_worker_mode(self):
        with patch.object(relay_app, "STATE", {"mode": "worker", "running": False}), \
             patch.object(relay_app.platform, "system", return_value="Linux"), \
             patch("app.magnitude_backend.MagnitudeBackend.models", return_value=["small-model"]):
            status, _, body = self.request("/api/worker-models", {"X-Compute-Relay-Token": self.token})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), {"ok": True, "models": ["small-model"]})

    def test_worker_model_check_reports_missing_local_runtime(self):
        with patch.object(relay_app, "STATE", {"mode": "worker", "running": False}), \
             patch.object(relay_app.platform, "system", return_value="Linux"), \
             patch("app.magnitude_backend.MagnitudeBackend.models", side_effect=RuntimeError("not running")):
            status, _, body = self.request("/api/worker-models", {"X-Compute-Relay-Token": self.token})
        self.assertEqual(status, 503)
        self.assertIn("Open Magnitude", json.loads(body)["error"])

    def test_runtime_review_accepts_approved_debian_revision_suffix(self):
        for version in ("0.3.37", "0.3.37-1"):
            with self.subTest(version=version), \
                 patch.object(relay_app, "STATE", {"mode": "worker"}), \
                 patch.object(relay_app.platform, "system", return_value="Linux"), \
                 patch.object(relay_app.subprocess, "run", return_value=subprocess.CompletedProcess(
                     ["dpkg-query"], 0, f"install ok installed {version}\n", "")), \
                 patch.object(pathlib.Path, "is_file", return_value=True):
                self.assertEqual(relay_app.review_runtime("worker")["state"], "ready")

    def test_open_magnitude_uses_packaged_executable_path(self):
        with patch.object(relay_app, "STATE", {"mode": "worker"}), \
             patch.object(relay_app.platform, "system", return_value="Linux"), \
             patch.object(relay_app.shutil, "which", return_value=None), \
             patch.object(pathlib.Path, "is_file", return_value=True), \
             patch.object(relay_app.os, "access", return_value=True), \
             patch.object(relay_app.subprocess, "Popen") as open_magnitude:
            status, body = self.post("/api/worker-runtime/open", {}, {
                "X-Compute-Relay-Token": self.token,
            })
        self.assertEqual(status, 200)
        self.assertTrue(body["ok"])
        self.assertEqual(open_magnitude.call_args.args[0], [
            "/usr/lib/magnitude-desktop/resources/magnitude", "app", "open",
        ])

    def test_host_model_check_requires_running_verified_host_and_returns_model_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            config = {"managed_pairing": True, "selected_role": "host", "role_running": True,
                      "worker_host_fingerprint": "SHA256:worker"}
            path = pathlib.Path(directory) / "config.json"
            path.write_text(json.dumps(config), encoding="utf-8")
            with patch.object(relay_app, "CONFIG_PATH", path), \
                 patch.object(relay_app, "STATE", {"mode": "host", "running": True}), \
                 patch.object(relay_app, "_role_is_running", return_value=True), \
                 patch("compute_handoff.request_worker", return_value={
                     "ok": True, "models": ["small-model"], "operations": ["models.list"]}) as request_worker:
                status, _, body = self.request("/api/local-models", {"X-Compute-Relay-Token": self.token})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["models"], ["small-model"])
        self.assertEqual(json.loads(body)["worker_fingerprint"], "SHA256:worker")
        request_worker.assert_called_once_with(config, {"op": "worker.capabilities"}, config_path=path)

    def test_host_model_check_does_not_connect_when_host_is_stopped(self):
        with patch.object(relay_app, "STATE", {"mode": "host", "running": False}), \
             patch.object(relay_app, "_role_is_running", return_value=False), \
             patch("compute_handoff.request_worker") as request_worker:
            status, _, body = self.request("/api/local-models", {"X-Compute-Relay-Token": self.token})
        self.assertEqual(status, 409)
        self.assertEqual(json.loads(body)["code"], "host_stopped")
        request_worker.assert_not_called()

    def test_host_model_task_requires_selected_paired_worker_fingerprint(self):
        with tempfile.TemporaryDirectory() as directory:
            config = {"managed_pairing": True, "selected_role": "host", "role_running": True,
                      "worker_host_fingerprint": "SHA256:worker"}
            path = pathlib.Path(directory) / "config.json"
            path.write_text(json.dumps(config), encoding="utf-8")
            headers = {"X-Compute-Relay-Token": self.token}
            with patch.object(relay_app, "CONFIG_PATH", path), \
                 patch.object(relay_app, "STATE", {"mode": "host", "running": True}), \
                 patch.object(relay_app, "_role_is_running", return_value=True), \
                 patch("compute_handoff.request_worker", return_value={"ok": True, "id": "a" * 32}) as request_worker:
                status, body = self.post("/api/local-agent", {
                    "op": "task.get", "task_id": "a" * 32, "after": 0,
                    "worker_fingerprint": "非ASCII",
                }, headers)
                self.assertEqual(status, 409)
                request_worker.assert_not_called()
                status, body = self.post("/api/local-agent", {
                    "op": "task.get", "task_id": "a" * 32, "after": 0,
                    "worker_fingerprint": "SHA256:other",
                }, headers)
                self.assertEqual(status, 409)
                self.assertEqual(body["code"], "worker_changed")
                request_worker.assert_not_called()

                status, body = self.post("/api/local-agent", {
                    "op": "task.get", "task_id": "a" * 32, "after": 0,
                    "worker_fingerprint": "SHA256:worker",
                }, headers)
        self.assertEqual(status, 200)
        self.assertEqual(body["id"], "a" * 32)
        request_worker.assert_called_once_with(config, {"op": "task.get", "task_id": "a" * 32, "after": 0,
                                                       "worker_fingerprint": "SHA256:worker"}, config_path=path)

    def test_update_check_does_not_install_and_only_accepts_cached_release(self):
        headers = {"X-Compute-Relay-Token": self.token}
        release = {"version": "0.2.13"}
        with patch.dict("os.environ", {"COMPUTE_RELAY_APP_VERSION": "0.2.12"}), \
             patch.object(relay_app.platform, "system", return_value="Linux"), \
             patch.object(relay_app.release_update, "latest_update", return_value=release), \
             patch.object(relay_app.lifecycle, "install_desktop_update", return_value=(True, "")) as install:
            self.assertEqual(self.post("/api/update/install", {}, headers)[0], 409)
            self.assertEqual(self.request("/api/update/check")[0], 403)
            self.assertEqual(self.request("/api/update/check", headers)[0], 200)
            self.assertEqual(self.post("/api/update/install", {}, {})[0], 403)
            self.assertEqual(self.post("/api/update/install", {"version": "0.2.14"}, headers)[0], 409)
            install.assert_not_called()
            self.assertEqual(self.post("/api/update/install", {}, headers)[0], 200)
            install.assert_called_once_with("0.2.13")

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
        self.assertIn('id="workerPairingCard"', relay_app.HTML)
        self.assertIn('id="hostKeyConfirmation"', relay_app.HTML)
        self.assertIn('id="hostPairingRequests"', relay_app.HTML)
        self.assertIn("confirmation.disabled = hostKeyReviewBusy || !hostKeyReviewed || !reviewActive", relay_app.HTML)
        self.assertIn("confirmation.disabled || !confirmation.checked", relay_app.HTML)
        self.assertIn("const credentialUiAvailable = s.mode === 'worker' && s.credential_enrollment_supported === true", relay_app.HTML)
        self.assertIn("worker.credential_enrollment_protocol === 1", relay_app.HTML)
        self.assertIn("Pairing unavailable for this Worker", relay_app.HTML)
        self.assertIn("Check the approval box after comparing both codes.", relay_app.HTML)
        self.assertIn("window.confirm(`Revoke Worker credential", relay_app.HTML)
        self.assertIn("worker_mode_supported", relay_app.HTML)
        self.assertIn("Worker mode is unavailable on this platform", relay_app.HTML)
        self.assertIn("approved Relay credentials remain authorized for worker.status until explicitly revoked here", relay_app.HTML)
        self.assertIn('id="hostVerifyStep"', relay_app.HTML)
        self.assertIn("Pair Worker", relay_app.HTML)
        self.assertNotIn("Send pairing request", relay_app.HTML)
        self.assertNotIn("Eight-digit code", relay_app.HTML)
        self.assertIn("Check that the displayed five-digit code matches the Host screen", relay_app.HTML)
        self.assertIn("The Host checks SSH first; the comparison code appears after the Worker opens the request", relay_app.HTML)
        self.assertIn('id="workerPairingCard"', relay_app.HTML)
        self.assertLess(relay_app.HTML.index('id="workerPairingCard"'), relay_app.HTML.index("<h2>Worker readiness</h2>"))
        self.assertIn("Requests appear here after its SSH check and expire after two minutes", relay_app.HTML)
        self.assertIn("That request is no longer active", relay_app.HTML)
        self.assertIn("pairingCountdownText", relay_app.HTML)
        self.assertIn("There is no PIN field", relay_app.HTML)
        self.assertIn("No PIN entry is needed", relay_app.HTML)
        self.assertIn('id="pairingStatus" class="pair-status" role="status" aria-live="polite"', relay_app.HTML)
        self.assertIn("Open the pairing request on the Worker promptly. The same five-digit code appears on both screens; compare it here. Requests expire after two minutes. No PIN field is used.", relay_app.HTML)

    @unittest.skipUnless(shutil.which("node"), "Node is required for UI behavior checks")
    def test_model_submission_recovers_lost_ack_and_ignores_stale_response(self):
        script = relay_app.HTML.split("<script>", 1)[1].split("</script>", 1)[0]
        helpers = script[script.index("function modelTaskStorageKey"):script.index("function setModelWorker")]
        submit = script[script.index("async function submitModelTask"):script.index("async function readModelTask")]
        check = r"""
const assert = require('assert');
const crypto = require('crypto').webcrypto;
const values = new Map();
const sessionStorage = {
  getItem(k) { return values.get(k) || null; },
  setItem(k, v) { values.set(k, v); },
  removeItem(k) { values.delete(k); }
};
const elements = {agentPrompt: {value: 'private question ✓'}, agentModel: {value: 'small'}};
const document = {getElementById(k) { return elements[k] ||= {}; }};
let modelWorkerFingerprint = 'worker-a', modelViewRevision = 1, modelRequestId = '', modelTask = null;
const window = {confirm() { return true; }};
const calls = [];
let mode = 'fail', resolveTask, notify;
const started = new Promise(resolve => { notify = resolve; });
async function api(path, options) {
  calls.push(JSON.parse(options.body));
  if (mode === 'fail') throw new Error('lost acknowledgement');
  if (mode === 'wait') {
    notify();
    return new Promise(resolve => { resolveTask = resolve; });
  }
  return {ok: true, id: 'a'.repeat(32), sequence: 0, state: 'queued'};
}
function readModelTask() {}
""" + helpers + submit + r"""
(async () => {
  await submitModelTask();
  const pending = JSON.parse(sessionStorage.getItem(modelPendingStorageKey('worker-a')));
  assert(pending && !JSON.stringify(pending).includes('private question'));
  assert.strictEqual(pending.lookupDigest, 'EXPECTED_DIGEST');
  mode = 'ok';
  await recoverModelSubmission();
  assert.strictEqual(calls[1].op, 'task.lookup');
  assert.strictEqual(calls[1].submission_id, calls[0].request_id);
  assert.strictEqual(calls[1].digest, pending.lookupDigest);
  assert.strictEqual(modelTask.id, 'a'.repeat(32));
  values.clear(); modelTask = null; modelRequestId = ''; mode = 'wait';
  const work = submitModelTask();
  await started;
  modelViewRevision += 2; modelRequestId = 'newer';
  resolveTask({ok: true, id: 'b'.repeat(32), sequence: 0, state: 'queued'});
  await work;
  assert.strictEqual(modelTask, null);
  assert.strictEqual(modelRequestId, 'newer');
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
        import hashlib
        import json
        payload = {"kind": "generate", "model": "small", "text": "private question ✓", "max_tokens": 256, "timeout": 180}
        digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
        subprocess.run([shutil.which("node"), "-e", check.replace("EXPECTED_DIGEST", digest)],
                       check=True, capture_output=True, text=True)

    @unittest.skipUnless(shutil.which("node"), "Node is required for UI behavior checks")
    def test_evaluated_desktop_script_parses(self):
        script = relay_app.HTML.split("<script>", 1)[1].split("</script>", 1)[0]
        subprocess.run([shutil.which("node"), "--check"], input=script, check=True, capture_output=True, text=True)

    @unittest.skipUnless(shutil.which("node"), "Node is required for UI behavior checks")
    def test_pairing_ui_sends_request_and_waits_for_five_digit_code(self):
        script = relay_app.HTML.split("<script>", 1)[1].split("</script>", 1)[0]
        setup = script[script.index("let pairingCommitment"):script.index("async function verifyWorkerPairing")]
        cards = script[script.index("function appendWorkerCard"):script.index("function showWorkerPicker")]
        check = r"""
const assert = require('assert');
const elements = {};
function element() {
  return {style: {}, children: [], value: '', checked: false,
    append(...items) { this.children.push(...items); },
    replaceChildren() { this.children = []; },
    focus() {},
    addEventListener(name, callback) { this[name] = callback; }};
}
const document = {getElementById(id) { return elements[id] ||= element(); }, createElement: element};
let pairingDraftRevision = 0, pairingBusy = false, activePairButton = null;
function pairingCountdownText() { return '2m 00s'; }
function updatePairingCountdowns() {}
function setTimeout(callback) { queueMicrotask(callback); }
const requests = [];
let failures = 0, failureCode = '';
async function api(path, options) {
  if (path === '/api/pair/review-code') return {commitment: 'test-commit', code: '00421'};
  requests.push([path, JSON.parse(options.body)]);
  if (failures-- > 0) throw Object.assign(new Error('scan failed'), {code: failureCode, hostAddress: '192.0.2.9'});
  return {commitment: 'test-commit', expires_at: Math.floor(Date.now() / 1000) + 120};
}
"""
        check += setup + cards + r"""
async function check() {
const list = element();
const fingerprint = 'SHA256:' + 'A'.repeat(43);
renderWorkerList(list, [{hostname: 'older', ip: '192.168.1.8', platform: 'Linux', ssh_port: 22, fingerprint}]);
assert.match(list.children[0].children[0].children[1].textContent, /Pairing support not advertised/);
assert.strictEqual(list.children[0].children[1].children[0].textContent, 'Update and reopen Compute Relay on the Worker');
renderWorkerList(list, [{hostname: 'worker', ip: '192.168.1.8', platform: 'Linux', ssh_port: 22, fingerprint, credential_enrollment_protocol: 1}]);
const [details, actions] = list.children[0].children;
assert.match(details.children[1].textContent, /192.168.1.8/);
assert.strictEqual(actions.children[0].textContent, 'Pair Worker');
failures = 2; failureCode = 'worker_ssh_unavailable';
await actions.children[0].click();
assert.strictEqual(elements.hostVerifyStep.hidden, false);
assert.strictEqual(actions.children[0].textContent, 'Resend request');
assert.strictEqual(requests.length, 3);
assert.deepStrictEqual(requests[0], ['/api/pair/request', {
  host: '192.168.1.8', ssh_port: 22, fingerprint, confirmed: true, worker_platform: 'Linux',
}]);
await loadHostPairingCode();
assert.strictEqual(elements.hostPairingCode.textContent, '00421');
assert.strictEqual(elements.pairButton.disabled, true);
failures = 1; failureCode = 'fingerprint_mismatch';
await actions.children[0].click();
assert.strictEqual(requests.length, 4);
assert.strictEqual(elements.hostVerifyStep.hidden, true);
assert.strictEqual(actions.children[0].textContent, 'Retry pairing');
failures = 3; failureCode = 'worker_ssh_unavailable';
await actions.children[0].click();
assert.strictEqual(requests.length, 7);
assert.match(elements.pairingStatus.textContent, /allow TCP 22.*192.0.2.9/);
assert.strictEqual(pairingBusy, false);
}
check().catch(error => { console.error(error); process.exitCode = 1; });
"""
        subprocess.run([shutil.which("node"), "-e", check], check=True, capture_output=True, text=True)

    @unittest.skipUnless(shutil.which("node"), "Node is required for UI behavior checks")
    def test_pairing_inbox_countdown_and_expiry_recovery(self):
        script = relay_app.HTML.split("<script>", 1)[1].split("</script>", 1)[0]
        setup = script[script.index("function pairingCountdownText"):script.index("async function verifyWorkerPairing")]
        check = r"""
const assert = require('assert');
const elements = {};
function element() {
  return {style: {}, children: [], value: '', checked: false, textContent: '',
    append(...items) { this.children.push(...items); },
    replaceChildren() { this.children = []; this.textContent = ''; },
    setAttribute(name, value) { this[name] = value; },
    focus() {}, addEventListener(name, callback) { this[name] = callback; }};
}
const document = {getElementById(id) { return elements[id] ||= element(); }, createElement: element};
let currentRequests = [{target: '192.0.2.8', commitment: 'a'.repeat(64), expires_at: 1002}];
async function api(path) {
  assert.strictEqual(path, '/api/pair/requests');
  return {requests: currentRequests};
}
let now = 1000000;
Date.now = () => now;
"""
        check += setup + r"""
async function check() {
await loadPairingRequests();
const list = elements.hostPairingRequests;
assert.strictEqual(list.children.length, 1);
assert.strictEqual(list.children[0].children[0].textContent, 'Review Host request from 192.0.2.8');
assert.strictEqual(list.children[0].children[0].className, 'primary');
assert.match(list.children[0].children[1].textContent, /Expires in 2s/);
now = 1003000;
updatePairingCountdowns();
assert.match(list.children[0].children[1].textContent, /Request expired/);
currentRequests = [];
await loadPairingRequests();
assert.match(list.textContent, /no longer active.*Resend request/i);

pairingCommitment = 'b'.repeat(64);
pairingExpiresAt = 1005;
updatePairingCountdowns();
assert.match(elements.hostPairingExpiry.textContent, /expires in 2s/i);
now = 1006000;
updatePairingCountdowns();
assert.strictEqual(pairingCommitment, null);
assert.match(elements.pairingStatus.textContent, /request expired/i);
}
check().catch(error => { console.error(error); process.exitCode = 1; });
"""
        subprocess.run([shutil.which("node"), "-e", check], check=True, capture_output=True, text=True)

    @unittest.skipUnless(shutil.which("node"), "Node is required for UI behavior checks")
    def test_reviewed_worker_request_still_requires_explicit_approval(self):
        script = relay_app.HTML.split("<script>", 1)[1].split("</script>", 1)[0]
        countdown = script[script.index("function pairingCountdownText"):script.index("let hostKeyReviewed")]
        review = script[script.index("let hostKeyReviewed"):script.index("async function revokeWorkerCredential")]
        check = r"""
const assert = require('assert');
const elements = {};
function element() {
  return {style: {}, children: [], value: '', checked: false, textContent: '',
    append(...items) { this.children.push(...items); },
    replaceChildren() { this.children = []; }, setAttribute(name, value) { this[name] = value; }, focus() {},
    addEventListener(name, callback) { this[name] = callback; }};
}
const document = {getElementById(id) { return elements[id] ||= element(); }, createElement: element};
let pairingCommitment = null, pairingCode = null, pairingExpiresAt = 0;
const requests = [];
async function api(path, options) {
  const body = JSON.parse(options.body);
  requests.push([path, body]);
  if (path === '/api/pair/review') return {code: '00421', expires_at: Date.now() / 1000 + 120};
  if (path === '/api/pair/approve') return {credential: {fingerprint: 'fp', credential_id: 'id', host_id: 'host', grants: ['worker.status']}};
  throw new Error(`unexpected route ${path}`);
}
async function loadWorkerCredentials() {}
"""
        check += countdown + review + r"""
async function check() {
await reviewHostRequest({commitment: 'first-key'});
assert.strictEqual(elements.workerKeyApprovalStep.hidden, false);
assert.strictEqual(elements.workerPairingCode.textContent, '00421');
assert.strictEqual(elements.approveHostKeyButton.disabled, true);
elements.hostKeyConfirmation.checked = true;
updateHostKeyApprovalState();
assert.strictEqual(elements.approveHostKeyButton.disabled, false);
await enrollWorkerCredential();
assert.deepStrictEqual(requests[1], ['/api/pair/approve', {commitment: 'first-key', confirmed: true}]);
assert.strictEqual(elements.workerKeyApprovalStep.hidden, true);
await reviewHostRequest({commitment: 'different-key'});
assert.strictEqual(elements.hostKeyConfirmation.checked, false);
assert.strictEqual(elements.approveHostKeyButton.disabled, true);
elements.hostKeyConfirmation.checked = true;
workerReviewExpiresAt = Date.now() / 1000 - 1;
updatePairingCountdowns();
assert.strictEqual(elements.hostKeyConfirmation.disabled, true);
assert.strictEqual(elements.approveHostKeyButton.disabled, true);
assert.strictEqual(elements.workerPairingCode.textContent, 'Review expired');
assert.match(elements.workerCredentialStatus.textContent, /review expired/i);
}
check().catch(error => { console.error(error); process.exitCode = 1; });
"""
        subprocess.run([shutil.which("node"), "-e", check], check=True, capture_output=True, text=True)

    def test_pairing_request_sends_only_the_prepared_identity(self):
        fingerprint = "SHA256:" + "A" * 43
        prepare = {"host": "192.168.1.8", "ssh_port": 22, "fingerprint": fingerprint,
                   "confirmed": True, "worker_platform": "Linux"}
        headers = {"X-Compute-Relay-Token": self.token}
        announcement = {"commitment": "a" * 64, "expires_at": int(relay_app.time.time()) + 120}
        with patch.dict(relay_app.STATE, {"mode": "host", "running": True}), \
             patch.object(relay_app.pairing, "prepare_worker_pairing", return_value=(
                 True, {"host": prepare["host"], "fingerprint": fingerprint, "public_key": "host-public-key"},
             )) as prepare_pairing, patch.object(relay_app, "start_pairing_review", return_value=announcement) as announce:
            status, _ = self.post("/api/pair/request", prepare)
            self.assertEqual(status, 403)
            announce.assert_not_called()
            status, body = self.post("/api/pair/request", prepare, headers)
            self.assertEqual(status, 200)
            announce.assert_called_once_with({"host": prepare["host"], "fingerprint": fingerprint, "public_key": "host-public-key"})
            self.assertEqual(body["commitment"], announcement["commitment"])
            self.assertEqual(body["expires_at"], announcement["expires_at"])
            prepare_pairing.return_value = (False, "Worker fingerprint did not match.")
            status, _ = self.post("/api/pair/request", prepare, headers)
            self.assertEqual(status, 400)
            self.assertEqual(announce.call_count, 1)

    def test_worker_lists_only_requests_for_its_own_fingerprint_without_enrolling(self):
        fingerprint = "SHA256:" + "A" * 43
        request = {"target": "192.168.1.8", "commitment": "a" * 64,
                   "public_key": "host-public-key", "fingerprint": "host-fingerprint",
                   "expires_at": int(relay_app.time.time()) + 60}
        with patch.dict(relay_app.STATE, {"mode": "worker"}), \
             patch.object(relay_app.platform, "system", return_value="Linux"), \
             patch.object(relay_app, "get_ssh_fingerprint", return_value=fingerprint), \
             patch.object(relay_app, "list_pairing_requests", return_value=[request]) as browse, \
             patch.object(relay_app, "enroll_worker_credential") as enroll:
            status, _, body = self.request("/api/pair/requests", {"X-Compute-Relay-Token": self.token})
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(body)["requests"], [{
                "target": request["target"], "commitment": request["commitment"],
                "expires_at": request["expires_at"],
            }])
            browse.assert_called_once_with(fingerprint)
            enroll.assert_not_called()

    def test_pairing_code_review_binds_worker_approval_to_the_reviewed_key(self):
        worker_fingerprint = "SHA256:" + "A" * 43
        public_key = host_public_key()
        _, host_fingerprint = relay_app._normalize_host_public_key(public_key)
        commitment = "b" * 64
        host_share = pairing_transfer.HostKeyShare(ttl_seconds=10)
        self.addCleanup(host_share.stop)
        transfer_address = patch.object(pairing_transfer, "_local_transfer_address", return_value="127.0.0.1")
        transfer_address.start()
        self.addCleanup(transfer_address.stop)
        host_review = pairing_transfer.PairingReview("127.0.0.1", worker_fingerprint, host_fingerprint)
        transfer = host_share.start(public_key, host_fingerprint, "127.0.0.1", review=host_review)
        request = {
            "target": "127.0.0.1", "port": transfer["port"], "commitment": host_review.commitment,
            "public_key": public_key, "fingerprint": host_fingerprint,
            "expires_at": relay_app.time.time() + 60,
        }
        commitment = host_review.commitment
        relay_app.PAIRING_REVIEW = host_review
        headers = {"X-Compute-Relay-Token": self.token}
        with patch.dict(relay_app.STATE, {"mode": "worker"}), \
             patch.object(relay_app.platform, "system", return_value="Linux"), \
             patch.object(relay_app, "get_ssh_fingerprint", return_value=worker_fingerprint), \
             patch.object(relay_app, "list_pairing_requests", return_value=[request]), \
             patch.object(relay_app, "enroll_worker_credential", return_value=(200, {"ok": True, "credential": {}})) as enroll:
            status, body = self.post("/api/pair/review", {"commitment": commitment}, headers)
            self.assertEqual(status, 200)
            self.assertEqual(body["ok"], True)
            self.assertEqual(body["code"], host_review.code)
            self.assertGreater(body["expires_at"], relay_app.time.time())
            self.assertLessEqual(body["expires_at"], request["expires_at"] + 1)
            self.assertRegex(body["code"], r"^\d{5}$")
            self.assertNotIn("public_key", body)
            self.assertEqual(relay_app.WORKER_PAIRING_REVIEW["public_key"], public_key)
            with patch.dict(relay_app.STATE, {"mode": "host"}):
                status, _, body = self.request("/api/pair/review-code", headers)
                host_code = json.loads(body)
                self.assertEqual(status, 200)
                self.assertEqual(host_code, {"commitment": commitment, "code": host_review.code})

            status, body = self.post("/api/pair/approve", {"commitment": "c" * 64, "confirmed": True}, headers)
            self.assertEqual(status, 409)
            enroll.assert_not_called()
            status, body = self.post("/api/pair/approve", {"commitment": commitment, "confirmed": False}, headers)
            self.assertEqual(status, 400)
            enroll.assert_not_called()
            status, body = self.post("/api/pair/approve", {"commitment": commitment, "confirmed": True}, headers)
            self.assertEqual(status, 200)
            enroll.assert_called_once_with({"public_key": public_key, "confirmed": True})
            self.assertIsNone(relay_app.WORKER_PAIRING_REVIEW)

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

    def test_failed_worker_stop_preserves_saved_state_and_reports_observation(self):
        for running in (True, False):
            with self.subTest(running=running), \
                    patch.dict(relay_app.STATE, {"mode": "worker", "running": True}), \
                    patch.object(relay_app.lifecycle, "stop_worker", return_value=(False, "Stop failed")), \
                    patch.object(relay_app.lifecycle, "worker_is_running", return_value=running), \
                    patch.object(relay_app, "persist_role_state") as persist:
                self.assertEqual(relay_app.stop_role(), (False, "Stop failed"))
                self.assertIs(relay_app.STATE["running"], running)
                self.assertEqual(relay_app.STATE["issue"], "Stop failed")
                persist.assert_not_called()

    def test_worker_start_save_failure_reports_failed_rollback(self):
        with patch.dict(relay_app.STATE, {"mode": "worker", "running": False}), \
                patch.object(relay_app.platform, "system", return_value="Linux"), \
                patch.object(relay_app.lifecycle, "worker_is_running", side_effect=[False, True]), \
                patch.object(relay_app.lifecycle, "start_worker", return_value=(True, "Started")), \
                patch.object(relay_app.lifecycle, "stop_worker", return_value=(False, "Stop failed")), \
                patch.object(relay_app, "persist_role_state", side_effect=OSError("Disk full")):
            ok, message = relay_app.start_role()
            self.assertFalse(ok)
            self.assertIn("Stop failed", message)
            self.assertIs(relay_app.STATE["running"], True)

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
                patch.object(relay_app.host_session, "acquire", return_value=None), \
                patch.object(relay_app.host_session, "release"), \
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

    def test_worker_inference_approval_restricts_helper_action_and_syncs_local_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            config = pathlib.Path(directory) / "config.json"
            cid = str(uuid.uuid4())
            _, fingerprint = worker_credentials.validate_ed25519_public_key(host_public_key())
            record = {"credential_id": cid, "host_id": str(uuid.uuid4()), "fingerprint": fingerprint,
                      "grants": ["worker.status"]}
            config.write_text(json.dumps({"relay_worker_credentials": [record]}))
            config.chmod(0o600)
            endpoint = "/api/worker-credentials/inference"
            headers = {"X-Compute-Relay-Token": self.token}
            request = {"credential_id": cid, "enabled": True, "confirmed": True}
            with patch.object(relay_app, "CONFIG_PATH", config), patch.dict(relay_app.STATE, {"mode": "worker"}), \
                 patch.object(relay_app.platform, "system", return_value="Linux"), \
                 patch.object(relay_app.lifecycle, "_linux_credential_helper") as helper:
                for invalid in ({**request, "confirmed": False}, {**request, "enabled": 1},
                                {**request, "grants": ["arbitrary"]}):
                    self.assertEqual(self.post(endpoint, invalid, headers)[0], 400)
                self.assertEqual(self.post(endpoint, {**request, "credential_id": str(uuid.uuid4())}, headers)[0], 404)
                helper.assert_not_called()
                for enabled in (True, False):
                    grants = worker_credentials.INFERENCE_GRANTS if enabled else ["worker.status"]
                    helper.return_value = True, {"ok": True, "credential_id": cid, "grants": grants}
                    code, body = self.post(endpoint, {**request, "enabled": enabled}, headers)
                    self.assertEqual(code, 200, body)
                    self.assertEqual(body["credential"], {**record, "grants": grants})
                    self.assertEqual(relay_app.worker_credential_list(), [{**record, "grants": grants}])
                    helper.assert_called_with("credential-inference", {
                        "action": "credential-inference", "credential_id": cid,
                        "fingerprint": fingerprint, "enabled": enabled,
                    })

    def test_uncertain_inference_change_can_be_removed_after_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            config = pathlib.Path(directory) / "config.json"
            cid = str(uuid.uuid4())
            _, fingerprint = worker_credentials.validate_ed25519_public_key(host_public_key())
            record = {"credential_id": cid, "host_id": str(uuid.uuid4()), "fingerprint": fingerprint,
                      "grants": ["worker.status"]}
            config.write_text(json.dumps({"relay_worker_credentials": [record]}))
            config.chmod(0o600)
            with patch.object(relay_app, "CONFIG_PATH", config), patch.dict(relay_app.STATE, {"mode": "worker"}), \
                 patch.object(relay_app.platform, "system", return_value="Linux"), \
                 patch.object(relay_app.lifecycle, "_linux_credential_helper") as helper:
                helper.return_value = False, "lost reply"
                status, _ = relay_app.change_inference_access({"credential_id": cid, "enabled": True, "confirmed": True})
                self.assertEqual(status, 409)
                self.assertTrue(relay_app.worker_credential_list()[0]["inference_unknown"])
                helper.return_value = True, {"ok": True, "credential_id": cid, "grants": ["worker.status"]}
                status, _ = relay_app.change_inference_access({"credential_id": cid, "enabled": False, "confirmed": True})
                self.assertEqual(status, 200)
                self.assertEqual(relay_app.worker_credential_list(), [record])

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
