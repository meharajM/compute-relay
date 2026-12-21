#!/usr/bin/env python3
"""Cross-platform Compute Relay App (Host & Worker modes with LAN discovery)."""

from __future__ import annotations

import argparse
import base64
import hmac
import http.server
import json
import os
import pathlib
import platform
import re
import secrets
import select
import signal
import shutil
import socket
import stat
import subprocess
import sys
import threading
import time
import urllib.parse
import uuid
import webbrowser

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import compute_handoff
from app.discovery import (
    HostScanner, PairingAnnouncement, WorkerBeacon, get_local_ip, get_ssh_fingerprint,
    list_pairing_requests, worker_ssh_port,
)
from app.config_io import atomic_write_json, atomic_write_text, config_lock, read_json_object
from app.platform_paths import config_path as platform_config_path
from app import host_session, lifecycle
from app import pairing
from app import release_update
from app.desktop_backend_lifecycle import watch_desktop_parent
from app.pairing_transfer import HostKeyShare, PairingReview, SHARE_TTL_SECONDS, fetch_host_key, review_host_request
from app import sandbox_runtime
from app import worker_credentials
from app.setup_operations import SetupOperations, operations as setup_operations

CONFIG_PATH = platform_config_path()
AGY_MCP_PATH = pathlib.Path.home() / ".gemini" / "config" / "mcp_config.json"
WORKER_CREDENTIALS_KEY = "relay_worker_credentials"
WORKER_CREDENTIAL_FIELDS = {"credential_id", "host_id", "fingerprint", "grants"}
WORKER_CREDENTIAL_FINGERPRINT_RE = re.compile(r"^SHA256:[A-Za-z0-9+/]{43}$")

STATE = {
    "mode": "worker" if platform.system() == "Linux" else "host",
    "running": False,
    "issue": "",
}
BEACON = WorkerBeacon()
HOST_SESSION = None
SCANNER = HostScanner()
PAIRING_ANNOUNCEMENT = PairingAnnouncement()
HOST_KEY_SHARE = HostKeyShare()
PAIRING_REVIEW_SHARE = HostKeyShare()
PAIRING_REVIEW = None
WORKER_PAIRING_REVIEW = None
ROLE_OPERATION_LOCK = threading.Lock()
PAIRING_OPERATION_LOCK = threading.Lock()
WORKER_PAIRING_REVIEW_LOCK = threading.Lock()
WORKER_UPDATE_PENDING = pathlib.Path("/var/lib/compute-relay-worker-update-pending")


def _worker_update_pending_message(running: bool) -> str:
    try:
        info = WORKER_UPDATE_PENDING.lstat()
    except FileNotFoundError:
        return ""
    except OSError:
        return "Worker update state could not be checked."
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
        return "Worker update state is unsafe; use Check setup before starting Worker."
    if running:
        return (
            "The desktop updated, but Worker refresh was deferred to protect active work. "
            "Finish any current task, then Stop and Start Worker to load the installed build."
        )
    return "Worker refresh is pending. Start Worker to load the installed build."


RUNTIME_OPERATIONS = SetupOperations()


def review_runtime(role: str) -> dict:
    if role != "worker" or STATE["mode"] != "worker" or platform.system() != "Linux":
        return {"state": "blocked", "reason": "Select the Linux Worker role first.", "changes": []}
    from app.magnitude_release import VERSION
    result = subprocess.run(
        ["/usr/bin/dpkg-query", "-W", "-f=${Status} ${Version}", "magnitude-desktop"],
        capture_output=True, text=True, timeout=5, check=False,
    )
    executable = pathlib.Path("/usr/lib/magnitude-desktop/resources/magnitude")
    fields = result.stdout.strip().split()
    installed_version = (len(fields) == 4 and fields[:3] == ["install", "ok", "installed"] and
                         re.fullmatch(re.escape(VERSION) + r"(?:-[0-9]+)?", fields[3]))
    if result.returncode == 0:
        if installed_version and executable.is_file():
            return {"state": "ready", "reason": "Magnitude package is installed. Model readiness is checked separately.",
                    "changes": [], "revision": VERSION}
        return {"state": "blocked", "reason": "An incompatible or damaged Magnitude installation exists. Review its repair before changing it.",
                "changes": []}
    offer = lifecycle.ai_runtime_offer()
    return {"state": "changes", "reason": "Install the verified Magnitude desktop package.",
            "changes": [{"id": "magnitude", "description": "Magnitude " + offer["version"],
                         "privileged": True, "bytes": offer["bytes"]}],
            "revision": offer["sha256"], "offer": offer}


def apply_runtime(plan: dict) -> tuple[bool, str]:
    with ROLE_OPERATION_LOCK:
        if STATE["mode"] != "worker":
            return False, "Role changed. Review runtime setup again."
        return lifecycle.install_ai_runtime(plan["offer"])


def installed_clients() -> list[dict]:
    # GUI applications may have a different PATH. Detection never reads login credentials.
    clients = {"Codex": "codex", "Claude": "claude", "Antigravity": "agy",
               "VS Code Copilot": "code", "OpenCode": "opencode"}
    return [{"name": name, "detected": bool(shutil.which(command))}
            for name, command in clients.items()]


def stop_pairing_review() -> None:
    global PAIRING_REVIEW
    PAIRING_REVIEW = None
    PAIRING_ANNOUNCEMENT.stop()
    PAIRING_REVIEW_SHARE.stop()


def start_pairing_review(result: dict) -> dict:
    global PAIRING_REVIEW
    stop_pairing_review()
    host, port = result["host"], result["ssh_port"]
    review = PairingReview(host, result["fingerprint"], result["host_fingerprint"])
    share = PAIRING_REVIEW_SHARE.start(
        result["public_key"], result["host_fingerprint"], get_local_ip((host, port)), review=review,
    )
    try:
        expires_at = PAIRING_ANNOUNCEMENT.start(
            result["fingerprint"], result["public_key"], share["port"], review.commitment,
            host_address=share["host"],
        )
    except BaseException:
        PAIRING_REVIEW_SHARE.stop()
        raise
    PAIRING_REVIEW = review
    return {"commitment": review.commitment, "expires_at": expires_at}


def _unique_request_object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Request contains a duplicate field.")
        result[key] = value
    return result


HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>Compute Relay</title>
<style>
  :root {
    color-scheme: light;
    --bg: oklch(97.5% 0.012 78); --surface: oklch(99.2% 0.007 78);
    --surface-subtle: oklch(95.2% 0.016 78); --border: oklch(87% 0.014 78);
    --control-border: oklch(79% 0.012 78); --text: oklch(25% 0.018 258);
    --muted: oklch(48% 0.02 258); --accent: oklch(48% 0.15 254);
    --accent-strong: oklch(40% 0.13 254); --accent-tint: oklch(94% 0.022 254);
    --ok: oklch(43% 0.12 151); --warn: oklch(48% 0.13 75); --err: oklch(49% 0.17 28);
    --ok-line: oklch(82% 0.045 151); --ok-tint: oklch(96% 0.025 151);
    --warn-line: oklch(82% 0.045 75); --warn-tint: oklch(97% 0.025 75);
    --err-line: oklch(82% 0.06 28); --err-tint: oklch(97% 0.025 28);
    --focus: oklch(50% 0.16 254); --shadow: 0 8px 24px oklch(28% 0.02 258 / 5%);
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    background: var(--bg); color: var(--text); padding: 28px 32px; line-height: 1.5;
  }
  .wrap { max-width: 1040px; margin: 0 auto; }
  header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; flex-wrap: wrap; gap: 16px; }
  h1 { margin: 0; font-size: 21px; font-weight: 650; letter-spacing: -.025em; }
  .muted { color: var(--muted); font-size: 14px; }
  .tabs { display: flex; gap: 4px; padding: 4px; border: 1px solid var(--border); border-radius: 12px; background: var(--surface); }
  label { display: block; font-size: 14px; font-weight: 550; color: var(--text); margin: 14px 0 6px; }
  input, textarea, select {
    width: 100%; background: var(--surface); color: var(--text); border: 1px solid var(--control-border);
    border-radius: 9px; padding: 10px 12px; font: inherit; font-size: 14px;
  }
  input[type="checkbox"] { width: auto; min-height: 18px; margin: 0 8px 0 0; vertical-align: middle; }
  textarea { min-height: 100px; resize: vertical; }
  button {
    background: var(--surface); color: var(--text); border: 1px solid var(--border);
    border-radius: 9px; min-height: 40px; padding: 8px 13px; font: inherit; font-size: 14px; font-weight: 550; cursor: pointer;
  }
  button.primary { background: var(--accent); color: var(--surface); border-color: var(--accent); }
  button.primary:hover { background: var(--accent-strong); }
  button.active, .tabs button[aria-pressed="true"] { background: var(--accent-tint); color: var(--accent-strong); border-color: var(--accent); }
  button:hover { border-color: var(--muted); }
  button:focus-visible, input:focus-visible, textarea:focus-visible, select:focus-visible { outline: 3px solid var(--focus); outline-offset: 2px; }
  button:disabled { opacity: .55; cursor: not-allowed; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 16px; }
  .card { background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 20px; margin-bottom: 16px; box-shadow: var(--shadow); }
  .card h2 { margin: 0 0 12px; font-size: 17px; font-weight: 620; letter-spacing: -.01em; }
  .role-card { display:flex; justify-content:space-between; align-items:center; gap:20px; padding:22px 24px; }
  .role-card h2 { margin:4px 0; font-size:21px; }
  .eyebrow { color:var(--muted); font-size:12px; font-weight:650; letter-spacing:.07em; text-transform:uppercase; }
  .role-copy { max-width:560px; margin:0; }
  .role-actions { display:flex; align-items:center; gap:12px; flex-shrink:0; }
  .status { display:inline-flex; align-items:center; gap:8px; color:var(--muted); font-size:14px; white-space:nowrap; }
  .status-dot { width:9px; height:9px; border-radius:50%; background:var(--muted); }
  .status.active .status-dot { background:var(--accent); }
  .status.ready .status-dot { background:var(--ok); }
  .status.error .status-dot { background:var(--err); }
  .mode-hint { margin:8px 8px 8px 4px; align-self:center; }
  .setup-steps { display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:10px; margin:16px 0 0; padding:0; list-style:none; counter-reset:setup; }
  .setup-steps li { position:relative; min-height:64px; padding:11px 12px 11px 42px; border:1px solid var(--border); border-radius:10px; background:var(--surface-subtle); color:var(--muted); font-size:14px; counter-increment:setup; }
  .setup-steps li::before { content:counter(setup); position:absolute; top:11px; left:12px; display:grid; place-items:center; width:21px; height:21px; border-radius:50%; background:var(--accent-tint); color:var(--accent-strong); font-size:12px; font-weight:650; }
  pre {
    background: var(--surface-subtle); border: 1px solid var(--border); border-radius: 9px;
    padding: 12px; overflow-x: auto; font: 13px/1.55 ui-monospace, SFMono-Regular, Menlo, monospace; margin: 0; white-space: pre-wrap; word-break: break-word;
  }
  .worker-item {
    display: flex; justify-content: space-between; align-items: center; gap: 10px;
    padding: 13px; border: 1px solid var(--border); border-radius: 10px; background: var(--surface-subtle); margin: 8px 0;
  }
  .credential-row { display:flex; justify-content:space-between; align-items:center; gap:12px; padding:12px; border:1px solid var(--border); border-radius:10px; background:var(--surface-subtle); margin:8px 0; }
  .credential-confirm { margin:12px 0; font-weight:450; }
  .proc-item { padding: 12px; border: 1px solid var(--border); border-radius: 10px; background: var(--surface-subtle); margin-bottom: 8px; }
  .proc-top { display: flex; justify-content: space-between; gap: 10px; align-items: flex-start; }
  .proc-cmd { font: 13px ui-monospace, SFMono-Regular, Menlo, monospace; white-space: pre-wrap; word-break: break-word; margin-top: 6px; color: var(--muted); }
  .process-list { max-height: 220px; overflow-y: auto; margin-top: 10px; }
  .task-item { padding: 10px 12px; border: 1px solid var(--border); border-radius: 10px; margin-bottom: 8px; }
  .task-item p { margin: 4px 0 0; white-space: pre-wrap; }
  .pill { font-size: 12px; padding: 3px 9px; border-radius: 999px; border: 1px solid var(--border); white-space: nowrap; }
  .pill.ok { color: var(--ok); border-color: var(--ok-line); background:var(--ok-tint); }
  .pill.warn { color: var(--warn); border-color: var(--warn-line); background:var(--warn-tint); }
  .pill.err { color: var(--err); border-color: var(--err-line); background:var(--err-tint); }
  .setup-note { margin:12px 0 0; color:var(--muted); font-size:14px; }
  .pairing-flow { display:grid; gap:14px; margin-top:16px; }
  .pair-step { padding:16px; border:1px solid var(--border); border-radius:10px; background:var(--surface-subtle); }
  .pair-step h3 { margin:0 0 6px; font-size:15px; }
  .pair-step p { margin:0 0 12px; max-width:72ch; }
  .pair-fields { display:grid; grid-template-columns:minmax(0,1fr) 140px; gap:10px; align-items:end; }
  .pair-fields .target-field, .pair-fields .pair-confirm, .pair-fields button { grid-column:1/-1; }
  .pair-fields label { margin-top:0; }
  .pair-confirm { margin:2px 0; font-weight:450; }
  .pair-actions { display:flex; flex-wrap:wrap; gap:8px; align-items:center; }
  .pair-key { margin-top:12px; }
  .pair-key label { margin-top:0; }
  .pair-code { font-size:1.6rem; font-weight:700; font-variant-numeric:tabular-nums; }
  .pair-status { margin-top:12px; }
  .pairing-inbox { border-color:var(--accent); }
  .pairing-request-entry { margin-top:8px; padding:12px; border:1px solid var(--accent); border-radius:10px; background:var(--accent-tint); }
  .pairing-request-entry button { width:100%; min-height:44px; text-align:left; }
  .pairing-expiry { margin:8px 0 0; color:var(--muted); font-size:14px; font-variant-numeric:tabular-nums; }
  .pair-step details { margin-top:10px; }
  .pair-step summary { cursor:pointer; color:var(--accent-strong); font-size:14px; }
  @media (max-width: 700px) { body { padding:18px 16px; } .role-card { align-items:flex-start; flex-direction:column; } .role-actions { width:100%; justify-content:space-between; } .worker-item { align-items:flex-start; flex-direction:column; } }
  @media (max-width: 560px) { .pair-fields { grid-template-columns:1fr; } .pair-fields > * { grid-column:1/-1; } }
  @media (prefers-reduced-motion: reduce) { *, *::before, *::after { scroll-behavior:auto !important; animation-duration:.01ms !important; transition-duration:.01ms !important; } }
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>Compute Relay</h1>
      <div class="muted" id="meta" aria-live="polite">Checking this computer…</div>
    </div>
    <div class="tabs" role="group" aria-label="Choose this computer’s role">
      <button type="button" id="btnHost" aria-pressed="false" onclick="setMode('host')">Host</button>
      <button type="button" id="btnWorker" aria-pressed="false" onclick="setMode('worker')">Worker</button>
    </div>
  </header>

  <section class="card" id="appUpdates" aria-label="App updates" hidden>
    <div class="pair-actions">
      <span id="appUpdateStatus" role="status"></span>
      <button type="button" id="appUpdateAction" onclick="runAppUpdate()">Check for updates</button>
    </div>
  </section>

  <section class="card role-card" aria-labelledby="roleHeading">
    <div>
      <div class="eyebrow">This computer</div>
      <h2 id="roleHeading">Choose a role</h2>
      <p class="role-copy muted" id="roleDescription">Pick how this computer will take part in your work.</p>
      <button type="button" id="checkSetup" onclick="checkSetup()" aria-controls="setupStatus" disabled>Check setup</button>
      <div class="setup-note" id="setupStatus" role="status" aria-live="polite" aria-atomic="true"></div>
      <div class="pair-actions">
        <button type="button" id="reviewSetup" onclick="reviewSetupChanges()">Review setup</button>
        <button type="button" class="primary" id="applySetup" onclick="applySetupChanges()" hidden>Apply reviewed changes</button>
        <button type="button" id="cancelSetup" onclick="cancelSetupChanges()" hidden>Cancel setup</button>
      </div>
      <div id="setupProgress" class="setup-note" role="status" aria-live="polite"></div>
      <p class="setup-note" id="roleIssue" role="status" aria-live="polite"></p>
    </div>
    <div class="role-actions">
      <span id="roleStatus" class="status" role="status" aria-live="polite"><span class="status-dot" aria-hidden="true"></span><span>Stopped</span></span>
      <button type="button" id="roleAction" class="primary" onclick="toggleRole()">Start Host</button>
    </div>
  </section>

  <section class="card" id="setupGuide" aria-labelledby="setupTitle">
    <h2 id="setupTitle">First connection</h2>
    <p class="muted" id="setupIntro">Choose a role for this computer, then start the other computer as a Worker.</p>
    <ol class="setup-steps" id="setupSteps">
      <li>Start Worker on your Linux computer.</li>
      <li>Select Pair Worker on the Host.</li>
      <li>Verify the pairing. The Worker owner can then allow local inference.</li>
    </ol>
  </section>

  <div id="hostView" style="display:none;">
    <div class="card">
      <h2 id="workersTitle">Worker connection</h2>
      <div id="activeWorker" class="muted"></div>
      <button type="button" id="changeWorkerButton" onclick="showWorkerPicker()" hidden>Change worker</button>
      <div id="workerPicker" hidden>
      <div class="pairing-flow" aria-label="Pair a Linux Worker">
        <div id="workersList" class="muted">Scanning local network...</div>
        <input id="manualTarget" type="hidden" />
        <input id="manualPort" type="hidden" />
        <input id="pairFingerprint" type="hidden" />
        <section class="pair-step" id="hostVerifyStep" aria-label="Approve on the Worker" hidden>
          <h3>Approve on the Worker</h3>
          <p class="muted">Open the pairing request on the Worker promptly. The same five-digit code appears on both screens; compare it here. Requests expire after two minutes. No PIN field is used.</p>
          <p id="hostPairingCode" class="pair-code" role="status">Waiting for the Worker to open the request…</p>
          <p id="hostPairingExpiry" class="pairing-expiry" aria-live="off"></p>
          <label class="pair-confirm"><input type="checkbox" id="workerApprovalConfirmation" onchange="updateWorkerApprovalState()" />Both codes match and I approved this Host on the Worker.</label>
          <button type="button" class="primary" id="pairButton" onclick="verifyWorkerPairing()" disabled>Verify Worker status</button>
        </section>
        <pre id="pairingStatus" class="pair-status" role="status" aria-live="polite">Choose a Worker to begin. The Host checks SSH first; the comparison code appears after the Worker opens the request. There is no PIN field.</pre>
      </div>
      </div>
    </div>
    <div class="card">
      <h2>Worker status</h2>
      <pre id="hostStatus">Loading...</pre>
    </div>
    <section class="card" aria-labelledby="handoffTitle">
      <h2 id="handoffTitle">Ask a model on Linux</h2>
      <p class="muted">On the Worker, select Allow local inference for this Host. Then check which models your agent can use.</p>
      <div class="pair-actions">
        <button id="checkModels" type="button" onclick="loadModels()" disabled>Check models</button>
        <span id="modelStatus" class="muted" role="status">Start Host and pair a Linux Worker.</span>
      </div>
      <div id="modelForm" hidden>
        <label for="agentModel">Worker model</label>
        <select id="agentModel"></select>
        <label for="agentPrompt">Text to send</label>
        <textarea id="agentPrompt" rows="4" aria-describedby="promptHint" placeholder="What do these two errors have in common?"></textarea>
        <p id="promptHint" class="muted">Send up to 16 KiB of text. Remove secrets first. The Worker receives only this text and generation settings.</p>
        <div class="pair-actions">
          <button class="primary" type="button" id="agentSend" onclick="submitModelTask()">Send to Worker</button>
          <button type="button" id="agentCancel" onclick="readModelTask(true)" hidden>Cancel task</button>
          <button type="button" id="agentResume" onclick="readModelTask(false)" hidden>Check again</button>
          <button type="button" id="agentRecover" onclick="recoverModelSubmission()" hidden>Recover previous submission</button>
        </div>
        <p class="muted" id="taskOut" role="status"></p>
        <pre id="agentOut" tabindex="0" aria-label="Worker response" hidden></pre>
      </div>
    </section>
    <div class="card">
      <h2>AI Agent Integrations</h2>
      <p class="muted">Connect a client you have installed and signed in to. Configuration and local bridge checks do not verify that the client has loaded the tools.</p>
      <button type="button" onclick="checkAgentClients()">Check installed clients</button>
      <p id="agentDetection" role="status" aria-live="polite"></p>
      <div class="muted" style="margin-bottom:10px;">Apply Compute Relay settings to an AI platform. Existing platform settings are preserved.</div>
      <div id="integrationButtons" style="display:flex;flex-wrap:wrap;gap:8px;">
        <button class="primary" onclick="integrateAgent('antigravity')">Apply to Antigravity</button>
        <button class="primary" onclick="integrateAgent('codex')">Apply to Codex</button>
        <button class="primary" onclick="integrateAgent('claude')">Apply to Claude</button>
        <button class="primary" onclick="integrateAgent('vscode')">Apply to VS Code Copilot</button>
        <button class="primary" onclick="integrateAgent('opencode')">Apply to OpenCode</button>
      </div>
      <pre id="integrateStatus" role="status" aria-live="polite" style="margin-top:10px;">Choose an AI platform to apply Compute Relay settings.</pre>
    </div>
  </div>

  <div id="workerView" style="display:none;">
    <section class="card pairing-inbox" id="workerPairingCard" aria-labelledby="workerPairingTitle" hidden>
      <h2 id="workerPairingTitle">Pair with a Host</h2>
      <p class="muted">Choose <strong>Pair Worker</strong> on the Host. Requests appear here after its SSH check and expire after two minutes. Open a request promptly, compare the five-digit codes on both screens, and approve only if they match. No PIN entry is needed.</p>
      <div id="hostPairingRequests" role="status" aria-live="polite">Waiting for a Host pairing request. Start Pair Worker on the Host to send one.</div>
      <section class="pair-step" id="workerKeyApprovalStep" aria-label="Compare and approve" hidden>
        <h3>Compare and approve</h3>
        <p class="muted">Check that the displayed five-digit code matches the Host screen. Approval gives this Host Worker status access.</p>
        <p id="workerPairingCode" class="pair-code" role="status"></p>
        <p id="workerPairingExpiry" class="pairing-expiry" aria-live="off"></p>
        <label class="pair-confirm"><input type="checkbox" id="hostKeyConfirmation" onchange="updateHostKeyApprovalState()" />Both codes match. I approve this Host for Worker status.</label>
        <button type="button" class="primary" id="approveHostKeyButton" onclick="enrollWorkerCredential()" disabled>Approve Host</button>
      </section>
      <pre id="workerCredentialStatus" role="status" aria-live="polite" style="margin-top:10px;">No Host key has been approved.</pre>
    </section>
    <div class="card">
      <h2>Worker readiness</h2>
      <p class="muted">Start the Linux Worker to serve aggregate status in the background. Stopping it stops the Worker service, but approved Relay credentials remain authorized for worker.status until explicitly revoked here.</p>
      <div id="sshReadiness" class="status" role="status" aria-live="polite"><span class="status-dot" aria-hidden="true"></span><span>Checking SSH service…</span></div>
      <pre id="workerInfo">Loading...</pre>
      <p class="setup-note">Linux Worker setup uses the graphical authorization dialog for required packages and service setup. Mac and Termux Worker modes are unavailable during this cutover.</p>
    </div>
    <section class="card" aria-labelledby="runtimeTitle">
      <h2 id="runtimeTitle">Local models</h2>
      <p class="muted">Choose the model on this Linux computer. Magnitude keeps inference local to the Worker. Network access can stay off.</p>
      <div class="pair-actions">
        <button type="button" id="reviewRuntime" onclick="reviewRuntimeInstall()">Review Magnitude setup</button>
        <button type="button" class="primary" id="installRuntime" onclick="installRuntime()" hidden>Install verified Magnitude</button>
        <button type="button" id="cancelRuntime" onclick="cancelRuntimeInstall()" hidden>Cancel setup</button>
        <button type="button" class="primary" id="openMagnitude" onclick="openMagnitude()">Open Magnitude</button>
        <button type="button" id="checkRuntime" onclick="checkRuntime()">Check local models</button>
      </div>
      <pre class="pair-status" id="runtimeStatus" role="status">After Magnitude opens, download a recommended text model and check that it appears here.</pre>
    </section>
    <section class="card" id="workerCredentialsCard" aria-labelledby="approvedHostsTitle" hidden>
      <h2 id="approvedHostsTitle">Approved Hosts</h2>
      <div class="muted">Revoke any Host credential from this Worker.</div>
      <div id="workerCredentialsList" aria-live="polite">Loading approved Hosts…</div>
      <p class="muted" style="margin-top:12px;">Local inference lets a Host send text to any model Magnitude makes available, including models added later. Remove inference access to stop its active tasks and keep status access.</p>
    </section>
  </div>
</div>

<script>
const sessionToken = '{{SESSION_TOKEN}}';
let updateAction = 'check';
let updateRequestPending = false;
function showAppUpdate(update) {
  document.getElementById('appUpdates').hidden = update.phase === 'unsupported';
  const status = document.getElementById('appUpdateStatus');
  if (status.textContent !== update.message) status.textContent = update.message;
  const button = document.getElementById('appUpdateAction');
  updateAction = update.phase === 'available' ? 'install' : 'check';
  button.textContent = updateAction === 'install' ? 'Update' : 'Check for updates';
  button.disabled = ['checking', 'installing', 'restarting'].includes(update.phase);
}
async function runAppUpdate(action = updateAction) {
  if (!window.computeRelay?.update || updateRequestPending) return;
  updateRequestPending = true;
  try {
    showAppUpdate(await window.computeRelay.update(action));
  } catch (error) {
    showAppUpdate({ phase: 'error', message: error.message });
  } finally {
    updateRequestPending = false;
  }
}
async function api(path, opts) {
  const method = opts?.method || 'GET';
  const response = await window.computeRelay.request(path, {
    method,
    body: opts?.body ?? (method === 'POST' ? '{}' : null),
  });
  if (!response.ok) {
    const body = response.body || {};
    const error = new Error(body.error || body.message || `Request failed (${response.status})`);
    error.code = body.code;
    error.hostAddress = body.host_address;
    throw error;
  }
  return response.body;
}
function renderWorkerCredentials(records) {
  const list = document.getElementById('workerCredentialsList');
  list.replaceChildren();
  if (!records.length) {
    list.textContent = 'No Host credentials are approved.';
    return;
  }
  for (const credential of records) {
    const row = document.createElement('div');
    row.className = 'credential-row';
    const detail = document.createElement('div');
    detail.className = 'muted';
    detail.textContent = (credential.inference_unknown ? 'Inference permission unknown. Remove access to confirm.\\n' : '') + `Fingerprint: ${credential.fingerprint}\nCredential ID: ${credential.credential_id}\nHost ID: ${credential.host_id}\nGrants: ${credential.grants.join(', ')}`;
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = 'Revoke';
    button.addEventListener('click', () => revokeWorkerCredential(credential.credential_id, button));
    const inference = document.createElement('button');
    inference.type = 'button';
    const enable = !credential.inference_unknown && !credential.grants.includes('inference');
    inference.textContent = credential.inference_unknown ? 'Remove possible inference access' : enable ? 'Allow local inference' : 'Remove inference access';
    inference.addEventListener('click', () => changeInferenceAccess(credential, enable, inference));
    row.append(detail, inference, button);
    list.append(row);
  }
}
async function loadWorkerCredentials() {
  const list = document.getElementById('workerCredentialsList');
  try {
    const response = await api('/api/worker-credentials');
    renderWorkerCredentials(Array.isArray(response.credentials) ? response.credentials : []);
  } catch (error) {
    list.textContent = `Approved Hosts could not be loaded: ${error.message}`;
  }
}
function pairingCountdownText(expiresAt) {
  const expiry = Number(expiresAt);
  if (!Number.isFinite(expiry)) return '';
  const seconds = Math.max(0, Math.ceil(expiry - Date.now() / 1000));
  if (!seconds) return '';
  const minutes = Math.floor(seconds / 60);
  const remainder = seconds % 60;
  return minutes ? `${minutes}m ${String(remainder).padStart(2, '0')}s` : `${seconds}s`;
}
let hostKeyReviewed = false;
let hostKeyReviewBusy = false;
let displayedRequests = '';
let hostPairingCommitment = null;
let workerRequestCountdowns = [];
let workerReviewExpiresAt = 0;
function resetHostKeyReview() {
  hostPairingCommitment = null;
  workerReviewExpiresAt = 0;
  document.getElementById('hostKeyConfirmation').checked = false;
  hostKeyReviewed = false;
  document.getElementById('workerKeyApprovalStep').hidden = true;
  document.getElementById('workerPairingExpiry').textContent = '';
  updateHostKeyApprovalState();
}
function setHostKeyReviewBusy(busy) {
  hostKeyReviewBusy = busy;
  updateHostKeyApprovalState();
}
function updateHostKeyApprovalState() {
  const confirmation = document.getElementById('hostKeyConfirmation');
  const reviewActive = workerReviewExpiresAt > Date.now() / 1000;
  confirmation.disabled = hostKeyReviewBusy || !hostKeyReviewed || !reviewActive;
  document.getElementById('approveHostKeyButton').disabled = confirmation.disabled || !confirmation.checked;
}
async function reviewHostRequest(request) {
  if (hostKeyReviewBusy) return;
  resetHostKeyReview();
  setHostKeyReviewBusy(true);
  const status = document.getElementById('workerCredentialStatus');
  status.textContent = 'Getting the comparison code…';
  try {
    const result = await api('/api/pair/review', {
      method: 'POST', body: JSON.stringify({ commitment: request.commitment }),
    });
    hostPairingCommitment = request.commitment;
    workerReviewExpiresAt = Number(result.expires_at) || Number(request.expires_at) || 0;
    document.getElementById('workerPairingCode').textContent = result.code;
    hostKeyReviewed = true;
    document.getElementById('workerKeyApprovalStep').hidden = false;
    status.textContent = '';
    updatePairingCountdowns();
  } catch (error) {
    status.textContent = error.message;
  } finally {
    setHostKeyReviewBusy(false);
  }
  if (hostKeyReviewed) document.getElementById('hostKeyConfirmation').focus();
}
async function loadPairingRequests() {
  const list = document.getElementById('hostPairingRequests');
  try {
    const {requests} = await api('/api/pair/requests');
    const available = Array.isArray(requests) ? requests : [];
    const snapshot = JSON.stringify(available.map(({target, commitment, expires_at}) => ({target, commitment, expires_at})));
    if (snapshot === displayedRequests) return;
    const hadRequests = Boolean(displayedRequests && displayedRequests !== '[]');
    displayedRequests = snapshot;
    workerRequestCountdowns = [];
    list.replaceChildren();
    if (!available.length) {
      list.textContent = hadRequests
        ? 'That request is no longer active. If the Host is still waiting, ask it to choose Resend request.'
        : 'Waiting for a Host request. Start Pair Worker on the Host to send one.';
      return;
    }
    for (const request of available) {
      const entry = document.createElement('div');
      entry.className = 'pairing-request-entry';
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'primary';
      button.textContent = `Review Host request from ${request.target}`;
      button.addEventListener('click', () => reviewHostRequest(request));
      const expiry = document.createElement('p');
      expiry.className = 'pairing-expiry';
      expiry.setAttribute('aria-live', 'off');
      entry.append(button, expiry);
      list.append(entry);
      workerRequestCountdowns.push({expiresAt: request.expires_at, element: expiry});
    }
    updatePairingCountdowns();
  } catch (error) {
    displayedRequests = '';
    workerRequestCountdowns = [];
    list.textContent = error.message;
  }
}
function updatePairingCountdowns() {
  for (const request of workerRequestCountdowns) {
    const remaining = pairingCountdownText(request.expiresAt);
    request.element.textContent = remaining
      ? `Expires in ${remaining}. Open now and compare the codes on both screens.`
      : 'Request expired. Ask the Host to send it again.';
  }
  if (hostKeyReviewed && workerReviewExpiresAt && !hostKeyReviewBusy) {
    const remaining = pairingCountdownText(workerReviewExpiresAt);
    if (!remaining) {
      hostKeyReviewed = false;
      document.getElementById('workerPairingCode').textContent = 'Review expired';
      document.getElementById('workerPairingExpiry').textContent = 'Start a fresh Pair Worker request on the Host. If a key was already approved, check Approved Hosts.';
      document.getElementById('workerCredentialStatus').textContent = 'This review expired before approval.';
      document.getElementById('hostKeyConfirmation').checked = false;
      updateHostKeyApprovalState();
    } else {
      document.getElementById('workerPairingExpiry').textContent = `Approve within ${remaining}.`;
    }
  }
  if (!pairingCommitment || !pairingExpiresAt) return;
  const remaining = pairingCountdownText(pairingExpiresAt);
  const expiry = document.getElementById('hostPairingExpiry');
  if (remaining) {
    expiry.textContent = pairingCode
      ? `Complete the Worker code comparison and approval within ${remaining}.`
      : `Request expires in ${remaining}. Open it on the Worker and compare both codes.`;
    return;
  }
  if (!pairingCode) {
    expireHostPairingRequest();
  } else {
    expiry.textContent = 'The review window elapsed. If the Worker already approved, verify status now; otherwise send a fresh request.';
  }
}
async function enrollWorkerCredential() {
  const confirmation = document.getElementById('hostKeyConfirmation');
  const button = document.getElementById('approveHostKeyButton');
  const status = document.getElementById('workerCredentialStatus');
  if (button.disabled) return;
  if (!hostPairingCommitment) {
    status.textContent = 'Review the Host request and compare its code before approval.';
    return;
  }
  if (!confirmation.checked) {
    status.textContent = 'Check the approval box after comparing both codes.';
    return;
  }
  setHostKeyReviewBusy(true);
  status.textContent = 'Requesting Linux authorization and adding this Host key…';
  try {
    const response = await api('/api/pair/approve', {
      method: 'POST', body: JSON.stringify({ commitment: hostPairingCommitment, confirmed: true }),
    });
    const credential = response.credential;
    resetHostKeyReview();
    status.textContent = `Host approved. Fingerprint: ${credential.fingerprint}\nCredential ID: ${credential.credential_id}\nHost ID: ${credential.host_id}\nGrants: ${credential.grants.join(', ')}`;
    await loadWorkerCredentials();
  } catch (error) {
    status.textContent = error.message;
  } finally {
    setHostKeyReviewBusy(false);
  }
}
async function changeInferenceAccess(credential, enabled, button) {
  const action = enabled
    ? 'Allow this Host to send text and use any model exposed by Magnitude, including models added later?'
    : 'Remove local inference access and cancel this Host’s active generation?';
  if (!window.confirm(action + '\\n' + credential.fingerprint)) return;
  const status = document.getElementById('workerCredentialStatus');
  button.disabled = true;
  status.textContent = 'Requesting Linux authorization…';
  try {
    await api('/api/worker-credentials/inference', {
      method: 'POST', body: JSON.stringify({credential_id: credential.credential_id, enabled, confirmed: true}),
    });
    status.textContent = enabled ? 'Inference allowed. Check models on the Host and reconnect the agent.' : 'Inference access removed.';
    await loadWorkerCredentials();
  } catch (error) {
    status.textContent = error.message;
    await loadWorkerCredentials();
    button.disabled = false;
  }
}
async function revokeWorkerCredential(credentialId, button) {
  if (!window.confirm(`Revoke Worker credential ${credentialId}? This Host will lose Relay access.`)) return;
  const status = document.getElementById('workerCredentialStatus');
  button.disabled = true;
  status.textContent = 'Requesting Linux authorization to revoke this Host…';
  try {
    await api('/api/worker-credentials/revoke', {
      method: 'POST', body: JSON.stringify({ credential_id: credentialId, confirmed: true }),
    });
    status.textContent = 'Host credential revoked.';
    await loadWorkerCredentials();
  } catch (error) {
    status.textContent = error.message;
    button.disabled = false;
  }
}
let setupReview = null;
let setupOperation = null;
let setupBusy = false;
async function reviewSetupChanges() {
  if (setupBusy || setupOperation) return;
  const status = document.getElementById('setupProgress');
  const apply = document.getElementById('applySetup');
  setupBusy = true;
  setupReview = null;
  apply.hidden = true;
  status.textContent = 'Reviewing local setup…';
  try {
    const plan = await api('/api/setup/plan');
    if (plan.state === 'busy' && plan.id) {
      setupOperation = plan.id;
      document.getElementById('cancelSetup').hidden = false;
      await pollSetupChanges(plan.id);
      return;
    }
    status.replaceChildren();
    const summary = document.createElement('p');
    summary.textContent = plan.reason || (plan.state === 'ready' ? 'Setup is already ready.' : 'Review the changes before applying.');
    status.append(summary);
    for (const change of plan.changes || []) {
      const row = document.createElement('div');
      row.textContent = change.description + (change.privileged ? ' · Administrator approval required' : '') +
        (Number.isFinite(change.bytes) && change.bytes > 0 ? ' · ' + change.bytes + ' bytes' : '');
      status.append(row);
    }
    if (plan.state === 'changes' && plan.review) {
      setupReview = plan.review;
      apply.hidden = false;
    }
  } catch (error) {
    status.textContent = error.message;
  } finally { setupBusy = false; setupOperation = null; document.getElementById('cancelSetup').hidden = true; }
}
async function applySetupChanges() {
  if (!setupReview || setupBusy || setupOperation) return;
  const id = setupReview;
  setupReview = null;
  setupBusy = true;
  document.getElementById('applySetup').hidden = true;
  const status = document.getElementById('setupProgress');
  try {
    const result = await api('/api/setup/start', {method:'POST', body:JSON.stringify({id})});
    setupOperation = result.id;
    document.getElementById('cancelSetup').hidden = false;
    await pollSetupChanges(result.id);
  } catch (error) { status.textContent = error.message + ' Review setup again.'; }
  finally { setupBusy = false; setupOperation = null; document.getElementById('cancelSetup').hidden = true; }
}
async function pollSetupChanges(id) {
  const status = document.getElementById('setupProgress');
  while (setupOperation === id) {
    const result = await api('/api/setup/status', {method:'POST', body:JSON.stringify({id})});
    status.textContent = result.message;
    if (['done', 'failed'].includes(result.state)) {
      await refresh();
      return;
    }
    await new Promise(resolve => setTimeout(resolve, 1000));
  }
}
async function cancelSetupChanges() {
  if (!setupOperation) return;
  const button = document.getElementById('cancelSetup');
  button.disabled = true;
  try {
    const result = await api('/api/setup/cancel', {method:'POST', body:JSON.stringify({id:setupOperation})});
    document.getElementById('setupProgress').textContent = result.message;
  } catch (error) { document.getElementById('setupProgress').textContent = error.message; }
  finally { button.disabled = false; }
}
async function checkSetup() {
  const button = document.getElementById('checkSetup');
  const status = document.getElementById('setupStatus');
  const role = button.dataset.role;
  button.disabled = true;
  status.textContent = 'Checking setup…';
  try {
    const report = await api('/api/setup/check');
    if (button.dataset.role !== role) return;
    if (report.role !== role) throw new Error('Role changed');
    status.textContent = (role === 'host' ? 'Host' : 'Worker') + ' setup checked. No changes made.';
    for (const component of report.components) {
      const row = document.createElement('div');
      const label = component.required ? 'required' : 'optional';
      row.textContent = component.id + ' (' + label + ') — ' + component.state + '. ' + component.detail;
      status.append(row);
    }
  } catch {
    if (button.dataset.role === role) status.textContent = 'Could not check setup. Try again.';
  } finally {
    button.disabled = false;
  }
}
async function setMode(mode) {
  if (mode === 'worker' && document.getElementById('btnWorker').disabled) {
    document.getElementById('roleIssue').textContent = 'Worker mode is unavailable on this platform. Use a Linux Worker.';
    return;
  }
  try {
    setupReview = null;
    document.getElementById('applySetup').hidden = true;
    document.getElementById('setupProgress').textContent = '';
    await api('/api/mode', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ mode })
    });
    await refresh();
  } catch (error) {
    document.getElementById('roleIssue').textContent = error.message;
  }
}
async function toggleRole() {
  const running = document.getElementById('roleAction').dataset.running === 'true';
  if (!running) {
    await reviewSetupChanges();
    return;
  }
  const button = document.getElementById('roleAction');
  const issue = document.getElementById('roleIssue');
  button.disabled = true;
  issue.textContent = running ? 'Stopping…' : 'Starting…';
  let resultMessage = '';
  try {
    const result = await api('/api/role/stop', { method: 'POST' });
    resultMessage = result.message || '';
  } catch (error) {
    resultMessage = error.message;
  } finally {
    button.disabled = false;
    await refresh();
    if (resultMessage) issue.textContent = resultMessage;
  }
}
let pairingDraftRevision = 0;
let pairingBusy = false;
let activePairButton = null;
let workerPickerOpen = false;
let displayedWorkers = '';
let pairingCommitment = null;
let pairingCode = null;
let pairingExpiresAt = 0;
function expireHostPairingRequest() {
  if (!pairingCommitment || pairingCode || !pairingExpiresAt || pairingCountdownText(pairingExpiresAt)) return;
  pairingCommitment = null;
  pairingExpiresAt = 0;
  document.getElementById('hostPairingCode').textContent = 'Request expired before the Worker opened it.';
  document.getElementById('hostPairingExpiry').textContent = '';
  document.getElementById('pairingStatus').textContent =
    'This request expired. Choose Resend request to start a fresh review. If a Host key was approved, check Approved Hosts on the Worker.';
  updateWorkerApprovalState();
}
function setPairingRequest(commitment, expiresAt) {
  pairingCommitment = commitment;
  pairingCode = null;
  pairingExpiresAt = Number(expiresAt) || 0;
  document.getElementById('hostVerifyStep').hidden = !commitment;
  document.getElementById('hostPairingCode').textContent = 'Waiting for the Worker to open the request…';
  document.getElementById('hostPairingExpiry').textContent = '';
  if (commitment) updatePairingCountdowns();
  updateWorkerApprovalState();
}
async function loadHostPairingCode() {
  const pending = pairingCommitment;
  if (!pending || pairingCode) return;
  if (pairingExpiresAt && !pairingCountdownText(pairingExpiresAt)) {
    expireHostPairingRequest();
    return;
  }
  try {
    const result = await api('/api/pair/review-code');
    if (pairingCommitment !== pending || result.commitment !== pending || !result.code) return;
    if (pairingExpiresAt && !pairingCountdownText(pairingExpiresAt)) {
      expireHostPairingRequest();
      return;
    }
    pairingCode = result.code;
    document.getElementById('hostPairingCode').textContent = pairingCode;
    updatePairingCountdowns();
    updateWorkerApprovalState();
  } catch (_error) {
    // The next refresh can retry a transient local connection error.
  }
}
function resetWorkerPairingReview() {
  pairingDraftRevision++;
  if (activePairButton) activePairButton.textContent = 'Pair Worker';
  activePairButton = null;
  document.getElementById('workerApprovalConfirmation').checked = false;
  setPairingRequest(null);
}
function updateWorkerApprovalState() {
  document.getElementById('pairButton').disabled =
    !pairingCode || !document.getElementById('workerApprovalConfirmation').checked;
}
async function prepareWorkerPairing() {
  const status = document.getElementById('pairingStatus');
  const host = document.getElementById('manualTarget').value.trim();
  const port = Number(document.getElementById('manualPort').value);
  const fingerprint = document.getElementById('pairFingerprint').value.trim();
  document.getElementById('workerApprovalConfirmation').checked = false;
  setPairingRequest(null);
  const revision = pairingDraftRevision;
  status.textContent = 'Checking the Worker fingerprint and sending the pairing request…';
  for (let attempt = 0; attempt < 3; attempt++) {
    try {
      const result = await api('/api/pair/request', {
        method: 'POST',
        body: JSON.stringify({ host, ssh_port: port, fingerprint, confirmed: true, worker_platform: 'Linux' }),
      });
      if (revision !== pairingDraftRevision) return false;
      setPairingRequest(result.commitment, result.expires_at);
      loadHostPairingCode();
      status.textContent = 'Pairing request sent. Open it on the Worker within two minutes and compare the codes.';
      return true;
    } catch (error) {
      if (revision !== pairingDraftRevision) return false;
      if (error.code === 'worker_ssh_unavailable' && attempt < 2) {
        status.textContent = `SSH is not responding at ${host}:${port}. Retrying automatically…`;
        await new Promise(resolve => setTimeout(resolve, 2000));
        if (revision !== pairingDraftRevision) return false;
        continue;
      }
      const help = error.code === 'worker_ssh_unavailable' && error.hostAddress
        ? ` If the Worker firewall blocks SSH, allow TCP ${port} from this Host (${error.hostAddress}).`
        : '';
      status.textContent = `Could not prepare pairing: ${error.message}${help}`;
      return false;
    }
  }
  return false;
}
async function preparePair(host, port, fingerprint, platform, button) {
  if (pairingBusy) return;
  if (platform !== 'Linux') {
    document.getElementById('pairingStatus').textContent = 'Choose a Linux Worker to pair with this Host.';
    return;
  }
  resetWorkerPairingReview();
  document.getElementById('manualTarget').value = host;
  document.getElementById('manualPort').value = String(port);
  document.getElementById('pairFingerprint').value = /^SHA256:[A-Za-z0-9+/]{20,50}$/.test(fingerprint) ? fingerprint : '';
  pairingBusy = true;
  if (activePairButton && activePairButton !== button) activePairButton.textContent = 'Pair Worker';
  activePairButton = button;
  button.disabled = true;
  button.textContent = 'Pairing…';
  try {
    const sent = await prepareWorkerPairing();
    button.textContent = sent ? 'Resend request' : 'Retry pairing';
  } finally {
    pairingBusy = false;
    button.disabled = false;
  }
}
async function verifyWorkerPairing() {
  const button = document.getElementById('pairButton');
  const status = document.getElementById('pairingStatus');
  const revision = pairingDraftRevision;
  if (!pairingCode || !document.getElementById('workerApprovalConfirmation').checked) {
    status.textContent = 'Confirm that the codes match and the Worker approved this Host.';
    return;
  }
  button.disabled = true;
  status.textContent = 'Verifying the approved key by requesting worker.status…';
  try {
    const result = await api('/api/pair/verify', {
      method: 'POST', body: JSON.stringify({ confirmed: true, commitment: pairingCommitment }),
    });
    if (revision !== pairingDraftRevision) return;
    workerPickerOpen = false;
    resetWorkerPairingReview();
    await refresh();
    status.textContent = result.message || 'Worker status verified. Keep Compute Relay running in Host mode to use worker.status.';
  } catch (error) {
    if (revision === pairingDraftRevision) status.textContent = `Pairing is not verified: ${error.message}`;
  } finally {
    if (revision === pairingDraftRevision) button.disabled = false;
  }
}
function appendWorkerCard(container, { hostname, subtitle, fingerprint, onPair, unavailableText }) {
  const card = document.createElement('div');
  card.className = 'worker-item';
  const details = document.createElement('div');
  const name = document.createElement('strong');
  name.textContent = hostname;
  const meta = document.createElement('div');
  meta.className = 'muted';
  meta.textContent = subtitle;
  const identity = document.createElement('div');
  identity.className = 'muted';
  identity.textContent = 'SSH fingerprint: ' + fingerprint;
  details.append(name, meta, identity);
  card.append(details);
  const actions = document.createElement('div');
  actions.style.display = 'flex';
  actions.style.flexWrap = 'wrap';
  actions.style.gap = '8px';
  if (onPair) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'primary';
    button.textContent = 'Pair Worker';
    button.addEventListener('click', () => onPair(button));
    actions.append(button);
  } else {
    const unavailable = document.createElement('span');
    unavailable.className = 'muted';
    unavailable.textContent = unavailableText || 'Pairing unavailable for this Worker';
    actions.append(unavailable);
  }
  card.append(actions);
  container.append(card);
}
function renderWorkerList(container, workers) {
  container.replaceChildren();
  if (!workers.length) {
    const empty = document.createElement('p');
    empty.className = 'muted';
    empty.textContent = 'No workers found. Start Compute Relay in Worker mode on the Linux computer.';
    container.append(empty);
    return;
  }
  for (const worker of workers) {
    if (typeof worker.ip !== 'string' || typeof worker.hostname !== 'string') continue;
    const port = Number.isInteger(worker.ssh_port) && worker.ssh_port >= 1 && worker.ssh_port <= 65535 ? worker.ssh_port : 22;
    const linuxWorker = worker.platform === 'Linux';
    const pairingSupported = worker.credential_enrollment_protocol === 1;
    appendWorkerCard(container, {
      hostname: worker.hostname,
      subtitle: `${String(worker.platform || 'Linux')} · ${worker.ip} · SSH ${port}${linuxWorker && !pairingSupported ? ' · Pairing support not advertised; check Worker approval screen' : ''}`,
      fingerprint: String(worker.fingerprint || 'unknown'),
      onPair: linuxWorker && pairingSupported && /^SHA256:[A-Za-z0-9+/]{43}$/.test(worker.fingerprint || '')
        ? button => preparePair(worker.ip, port, String(worker.fingerprint || ''), worker.platform, button)
        : null,
      unavailableText: linuxWorker
        ? (pairingSupported ? 'Worker SSH fingerprint unavailable. Check SSH on the Worker.' : 'Update and reopen Compute Relay on the Worker')
        : 'Pairing requires a Linux Worker',
    });
  }
}
function showWorkerPicker() {
  workerPickerOpen = true;
  document.getElementById('workerPicker').hidden = false;
  document.getElementById('changeWorkerButton').hidden = true;
  refresh();
}
function renderActiveWorker(host, target, connected) {
  document.getElementById('activeWorker').textContent = connected
    ? `Relay paired · status received · ${host || target || 'Worker'}`
    : `${target ? 'Pairing needs verification' : 'No Worker paired'} · ${target || 'Choose a Worker to pair'}`;
  document.getElementById('changeWorkerButton').hidden = !connected || workerPickerOpen;
  document.getElementById('workerPicker').hidden = connected && !workerPickerOpen;
}
function renderTasks(data) {
  const el = document.getElementById('taskOut');
  el.replaceChildren();
  if (!data.ok) { el.textContent = data.error || 'Could not load active tasks.'; return; }
  if (!data.tasks.length) { el.textContent = 'No active delegated tasks.'; return; }
  for (const task of data.tasks) {
    const item = document.createElement('div');
    item.className = 'task-item';
    const title = document.createElement('strong');
    title.textContent = task.title || 'Delegated task';
    const project = document.createElement('div');
    project.className = 'muted';
    project.textContent = [task.project, task.state].filter(Boolean).join(' · ');
    const description = document.createElement('p');
    description.textContent = task.description || 'No task description provided.';
    item.append(title, project, description);
    el.append(item);
  }
}
let activityLoading = false;
async function loadWorkerActivity() {
  if (activityLoading) return;
  activityLoading = true;
  const taskOut = document.getElementById('taskOut');
  taskOut.textContent = 'Loading delegated tasks…';
  try {
    const [tasks, processes] = await Promise.all([api('/api/tasks'), api('/api/processes')]);
    renderTasks(tasks);
    renderProcesses('procOut', processes);
  } catch (error) {
    taskOut.textContent = 'Could not load Worker activity: ' + error.message;
  } finally {
    activityLoading = false;
  }
}
async function checkAgentClients() {
  const status = document.getElementById('agentDetection');
  status.textContent = 'Checking local client executables…';
  try {
    const result = await api('/api/integrations/status');
    status.textContent = result.clients.map(client => client.name + ' · ' +
      (client.detected ? 'Executable detected' : 'Not detected on app PATH')).join(' | ') +
      '. Sign-in and tool loading must be checked in each client.';
  } catch (error) { status.textContent = error.message; }
}
async function integrateAgent(agent) {
  const el = document.getElementById('integrateStatus');
  const buttons = document.querySelectorAll('#integrationButtons button');
  buttons.forEach(item => { item.disabled = true; });
  el.textContent = 'Applying Compute Relay settings to ' + agent + '…';
  try {
    const d = await api('/api/integrate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ agent })
    });
    el.textContent = d.message + (d.ok ? ' Restart the client, check its tool list, and run a synthetic task to verify it.' : '');
  } catch (error) {
    el.textContent = 'Could not configure ' + agent + ': ' + error.message;
  } finally {
    buttons.forEach(item => { item.disabled = false; });
  }
}
let modelWorkerFingerprint = '';
let modelWorkerConnected = false;
let modelTask = null;
let modelPollBusy = false;
let modelCheckBusy = false;
let modelCancelRequested = false;
let modelRequestId = '';
let modelViewRevision = 0;
function modelTaskStorageKey(fingerprint) { return 'computeRelayTask:' + fingerprint; }
function modelPendingStorageKey(fingerprint) { return 'computeRelayPending:' + fingerprint; }
function pendingModelRequest(fingerprint) {
  try { return JSON.parse(sessionStorage.getItem(modelPendingStorageKey(fingerprint)) || 'null'); }
  catch (_) { return null; }
}
function showModelRecovery() {
  document.getElementById('agentRecover').hidden = !pendingModelRequest(modelWorkerFingerprint)?.lookupDigest;
}
async function recoverModelSubmission() {
  const fingerprint = modelWorkerFingerprint;
  const pending = pendingModelRequest(fingerprint);
  if (!pending || !pending.lookupDigest) return;
  const revision = modelViewRevision;
  const status = document.getElementById('taskOut');
  const button = document.getElementById('agentRecover');
  button.disabled = true;
  try {
    const task = await api('/api/local-agent', {method: 'POST', body: JSON.stringify({
      op: 'task.lookup', worker_fingerprint: fingerprint, submission_id: pending.id, digest: pending.lookupDigest
    })});
    if (revision !== modelViewRevision || fingerprint !== modelWorkerFingerprint ||
        pendingModelRequest(fingerprint)?.id !== pending.id) return;
    if (!task.ok || !task.id) throw new Error(task.error || 'Receipt unavailable.');
    modelTask = {id: task.id, sequence: 0};
    sessionStorage.setItem(modelTaskStorageKey(fingerprint), JSON.stringify(modelTask));
    sessionStorage.removeItem(modelPendingStorageKey(fingerprint));
    document.getElementById('agentPrompt').disabled = true;
    document.getElementById('agentSend').disabled = true;
    document.getElementById('agentCancel').hidden = false;
    document.getElementById('agentOut').hidden = false;
    readModelTask(false);
  } catch (error) {
    if (revision === modelViewRevision) status.textContent = error.message + ' Submission outcome remains unknown.';
  } finally {
    button.disabled = false;
    showModelRecovery();
  }
}
function setModelWorker(fingerprint, connected) {
  const next = typeof fingerprint === 'string' ? fingerprint : '';
  const changed = next !== modelWorkerFingerprint;
  const connectionChanged = Boolean(connected) !== modelWorkerConnected;
  modelWorkerFingerprint = next;
  modelWorkerConnected = Boolean(next && connected);
  showModelRecovery();
  const ready = Boolean(next && connected);
  document.getElementById('checkModels').disabled = !ready;
  document.getElementById('modelForm').hidden = !ready ||
    (!document.getElementById('agentModel').options.length && !modelTask);
  if (changed) {
    modelViewRevision++;
    modelPollBusy = false;
    modelCheckBusy = false;
    modelTask = null;
    modelRequestId = '';
    modelCancelRequested = false;
    document.getElementById('agentOut').textContent = '';
    document.getElementById('agentOut').hidden = true;
    document.getElementById('agentModel').replaceChildren();
    document.getElementById('agentPrompt').value = '';
    document.getElementById('taskOut').textContent = '';
    document.getElementById('agentPrompt').disabled = false;
    document.getElementById('agentSend').disabled = false;
    document.getElementById('agentCancel').hidden = true;
    document.getElementById('agentResume').hidden = true;
    if (next) {
      try {
        const saved = JSON.parse(sessionStorage.getItem(modelTaskStorageKey(next)) || 'null');
        if (saved && typeof saved.id === 'string') modelTask = {...saved, sequence: 0};
      } catch (_) {}
    }
    if (modelTask) {
      document.getElementById('modelStatus').textContent = 'Resuming task status with the paired Worker.';
      document.getElementById('taskOut').textContent = 'Checking the active Worker task…';
      document.getElementById('agentOut').hidden = false;
      document.getElementById('agentSend').disabled = true;
      document.getElementById('agentPrompt').disabled = true;
      document.getElementById('modelForm').hidden = !ready;
    }
  }
  if (!next) document.getElementById('modelStatus').textContent = 'Pair a Linux Worker while Host is running.';
  else if (!connected) document.getElementById('modelStatus').textContent = 'Start Host and verify the paired Worker status.';
  else if ((changed || connectionChanged) && !modelTask && !modelCheckBusy) {
    document.getElementById('modelStatus').textContent = pendingModelRequest(next)
      ? 'A previous submission may still be running. Check the original Worker before starting another task.'
      : 'Worker status verified. Check models after the Worker owner approves local inference.';
  }
  if (ready && modelTask) readModelTask(false);
}
async function loadModels() {
  const status = document.getElementById('modelStatus');
  const button = document.getElementById('checkModels');
  const fingerprint = modelWorkerFingerprint;
  const revision = modelViewRevision;
  modelCheckBusy = true;
  button.disabled = true;
  status.textContent = 'Checking the Worker grant and local models…';
  try {
    const d = await api('/api/local-models');
    if (revision !== modelViewRevision || fingerprint !== modelWorkerFingerprint || d.worker_fingerprint !== fingerprint) return;
    if (!d.ok) throw new Error(d.error || 'Worker model discovery failed.');
    const models = Array.isArray(d.models) ? d.models : [];
    const select = document.getElementById('agentModel');
    select.replaceChildren();
    for (const model of models) {
      const option = document.createElement('option');
      option.value = model;
      option.textContent = model;
      select.append(option);
    }
    document.getElementById('modelForm').hidden = !models.length;
    status.textContent = models.length
      ? `Worker approved ${models.length} local model${models.length === 1 ? '' : 's'}.`
      : 'No local model is available or this Host has not been approved for inference. Check Magnitude and Worker approval.';
  } catch (error) {
    if (revision !== modelViewRevision || fingerprint !== modelWorkerFingerprint) return;
    document.getElementById('modelForm').hidden = true;
    document.getElementById('agentModel').replaceChildren();
    status.textContent = error.message;
  } finally {
    if (revision === modelViewRevision) {
      modelCheckBusy = false;
      button.disabled = !modelWorkerConnected;
    }
  }
}
async function submitModelTask() {
  const prompt = document.getElementById('agentPrompt').value;
  const size = new TextEncoder().encode(prompt).length;
  if (!prompt.trim() || size > 16 * 1024) {
    document.getElementById('taskOut').textContent = size > 16 * 1024
      ? 'Text exceeds the 16 KiB limit. Remove some text and try again.'
      : 'Enter the text you want the Worker model to review.';
    return;
  }
  const button = document.getElementById('agentSend');
  const fingerprint = modelWorkerFingerprint;
  const revision = modelViewRevision;
  const model = document.getElementById('agentModel').value;
  let requestId = '';
  button.disabled = true;
  document.getElementById('taskOut').textContent = 'Sending approved text to the Worker…';
  document.getElementById('agentOut').textContent = '';
  document.getElementById('agentOut').hidden = false;
  try {
    if (revision !== modelViewRevision || fingerprint !== modelWorkerFingerprint || modelTask) return;
    const pending = pendingModelRequest(fingerprint);
    if (pending) {
      const message = 'A previous submission may still be running. Check the original Worker before starting a new task. Start a new task and discard the previous receipt?';
      if (!window.confirm(message)) return;
    }
    requestId = crypto.randomUUID();
    modelRequestId = requestId;
    const created = Date.now();
    const fields = {kind: 'generate', max_tokens: 256, model, text: prompt, timeout: 180};
    const canonical = '{' + Object.entries(fields).map(([key, value]) =>
      JSON.stringify(key) + ': ' + JSON.stringify(value)
    ).join(', ') + '}';
    const asciiCanonical = canonical.replace(/[\\u007f-\\uffff]/g,
      c => '\\\\u' + c.charCodeAt(0).toString(16).padStart(4, '0'));
    const lookupHash = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(asciiCanonical));
    const lookupDigest = Array.from(new Uint8Array(lookupHash), n => n.toString(16).padStart(2, '0')).join('');
    if (revision !== modelViewRevision || fingerprint !== modelWorkerFingerprint || modelTask) return;
    sessionStorage.setItem(modelPendingStorageKey(fingerprint), JSON.stringify({id: requestId, created, lookupDigest}));
    showModelRecovery();
    const task = await api('/api/local-agent', {method: 'POST', body: JSON.stringify({
      op: 'task.submit', worker_fingerprint: fingerprint, model,
      text: prompt, max_tokens: 256, timeout: 180, request_id: requestId
    })});
    const saved = pendingModelRequest(fingerprint);
    if (task.ok && task.id && saved?.id === requestId && !sessionStorage.getItem(modelTaskStorageKey(fingerprint))) {
      sessionStorage.setItem(modelTaskStorageKey(fingerprint), JSON.stringify({id: task.id, sequence: 0}));
      sessionStorage.removeItem(modelPendingStorageKey(fingerprint));
      showModelRecovery();
    }
    if (revision !== modelViewRevision || fingerprint !== modelWorkerFingerprint || requestId !== modelRequestId) {
      if (fingerprint === modelWorkerFingerprint && task.ok && task.id && !modelTask && !modelRequestId &&
          JSON.parse(sessionStorage.getItem(modelTaskStorageKey(fingerprint)) || 'null')?.id === task.id) {
        modelTask = {id: task.id, sequence: 0};
        button.disabled = true;
        document.getElementById('agentPrompt').disabled = true;
        readModelTask(false);
      }
      return;
    }
    if (!task.ok || !task.id) throw new Error(task.error || 'Worker task could not start.');
    document.getElementById('agentOut').textContent = task.text || '';
    modelTask = {id: task.id, sequence: task.sequence};
    modelRequestId = '';
    sessionStorage.setItem(modelTaskStorageKey(fingerprint), JSON.stringify(modelTask));
    document.getElementById('taskOut').textContent = 'Worker task ' + task.state + '. Model may take longer on its first run.';
    document.getElementById('agentCancel').hidden = false;
    document.getElementById('agentResume').hidden = true;
    document.getElementById('agentPrompt').disabled = true;
  } catch (error) {
    if (revision === modelViewRevision && fingerprint === modelWorkerFingerprint &&
        (!requestId || requestId === modelRequestId)) {
      document.getElementById('taskOut').textContent = error.message + ' A submission may have reached the Worker.';
    }
  } finally {
    if (revision === modelViewRevision && !modelTask) button.disabled = false;
  }
}
async function readModelTask(cancel) {
  if (!modelTask) return;
  if (modelPollBusy) {
    if (cancel) modelCancelRequested = true;
    return;
  }
  modelPollBusy = true;
  const fingerprint = modelWorkerFingerprint;
  const revision = modelViewRevision;
  const taskId = modelTask.id;
  const shouldCancel = cancel || modelCancelRequested;
  const status = document.getElementById('taskOut');
  try {
    if (shouldCancel) {
      const stopped = await api('/api/local-agent', {method: 'POST', body: JSON.stringify({
        op: 'task.cancel', task_id: taskId, worker_fingerprint: fingerprint
      })});
      if (revision !== modelViewRevision || fingerprint !== modelWorkerFingerprint || modelTask?.id !== taskId) return;
      if (!stopped.ok) throw new Error(stopped.error || 'Cancellation request failed.');
      modelCancelRequested = false;
      status.textContent = 'Cancellation requested. Waiting for the Worker to stop generation…';
    }
    const snapshot = await api('/api/local-agent', {method: 'POST', body: JSON.stringify({
      op: 'task.get', task_id: taskId, after: modelTask.sequence, worker_fingerprint: fingerprint
    })});
    if (revision !== modelViewRevision || fingerprint !== modelWorkerFingerprint || modelTask?.id !== taskId) return;
    if (!snapshot.ok) throw new Error(snapshot.error || 'Worker task status is unavailable.');
    const output = document.getElementById('agentOut');
    if (snapshot.text) output.textContent += snapshot.text;
    modelTask.sequence = snapshot.sequence;
    sessionStorage.setItem(modelTaskStorageKey(modelWorkerFingerprint), JSON.stringify(modelTask));
    if (snapshot.state === 'succeeded') {
      output.textContent = snapshot.result;
      status.textContent = 'Worker finished. Review the answer before acting on it.';
      finishModelTask();
    } else if (snapshot.cleanup_complete) {
      status.textContent = `Worker task ${snapshot.state}${snapshot.error ? ': ' + snapshot.error : ''}.`;
      finishModelTask();
    } else {
      status.textContent = `Worker task ${snapshot.state}. Received ${snapshot.sequence} characters.`;
      document.getElementById('agentCancel').hidden = false;
      document.getElementById('agentResume').hidden = true;
    }
  } catch (error) {
    if (revision !== modelViewRevision || fingerprint !== modelWorkerFingerprint || modelTask?.id !== taskId) return;
    if (['task_not_found', 'unauthorized', 'worker_stopped'].includes(error.code)) {
      status.textContent = error.message + ' This task is no longer available.';
      document.getElementById('agentOut').textContent = '';
      finishModelTask();
      return;
    }
    status.textContent = error.message + ' The task ID is kept so you can check again.';
    document.getElementById('agentCancel').hidden = true;
    document.getElementById('agentResume').hidden = false;
  } finally {
    if (revision === modelViewRevision) modelPollBusy = false;
  }
}
function finishModelTask() {
  sessionStorage.removeItem(modelTaskStorageKey(modelWorkerFingerprint));
  modelTask = null;
  modelRequestId = '';
  modelCancelRequested = false;
  document.getElementById('agentCancel').hidden = true;
  document.getElementById('agentResume').hidden = true;
  document.getElementById('agentSend').disabled = false;
  document.getElementById('agentPrompt').disabled = false;
}
let runtimeReview = null;
let runtimeBusy = false;
let runtimeOperation = null;
async function reviewRuntimeInstall() {
  if (runtimeBusy) return;
  runtimeBusy = true;
  runtimeReview = null;
  const status = document.getElementById('runtimeStatus');
  const install = document.getElementById('installRuntime');
  install.hidden = true;
  status.textContent = 'Checking the signed Magnitude release…';
  try {
    const plan = await api('/api/worker-runtime/offer');
    if (plan.state === 'busy' && plan.id) {
      await pollRuntimeInstall(plan.id);
    } else if (plan.state === 'changes' && plan.review) {
      runtimeReview = plan.review;
      status.textContent = plan.reason + ' ' + plan.offer.version + ' · ' + plan.offer.bytes +
        ' bytes. Administrator approval required. Model downloads need separate approval.';
      install.hidden = false;
    } else status.textContent = plan.reason;
  } catch (error) { status.textContent = error.message; }
  finally { runtimeBusy = false; }
}
async function installRuntime() {
  if (!runtimeReview || runtimeBusy) return;
  const id = runtimeReview;
  runtimeReview = null;
  runtimeBusy = true;
  document.getElementById('installRuntime').hidden = true;
  const status = document.getElementById('runtimeStatus');
  try {
    const result = await api('/api/worker-runtime/install', {method:'POST', body:JSON.stringify({id})});
    await pollRuntimeInstall(result.id);
  } catch (error) { status.textContent = error.message + ' Review setup again.'; }
  finally { runtimeBusy = false; }
}
async function pollRuntimeInstall(id) {
  const status = document.getElementById('runtimeStatus');
  runtimeOperation = id;
  document.getElementById('cancelRuntime').hidden = false;
  try {
    for (;;) {
      const result = await api('/api/worker-runtime/status', {method:'POST', body:JSON.stringify({id})});
      status.textContent = result.message;
      if (['done', 'failed'].includes(result.state)) return;
      await new Promise(resolve => setTimeout(resolve, 1000));
    }
  } finally {
    runtimeOperation = null;
    document.getElementById('cancelRuntime').hidden = true;
  }
}
async function cancelRuntimeInstall() {
  if (!runtimeOperation) return;
  try {
    const result = await api('/api/worker-runtime/cancel', {method:'POST', body:JSON.stringify({id:runtimeOperation})});
    document.getElementById('runtimeStatus').textContent = result.message;
  } catch (error) { document.getElementById('runtimeStatus').textContent = error.message; }
}
async function checkRuntime() {
  const status = document.getElementById('runtimeStatus');
  status.textContent = 'Checking the Worker’s local Magnitude service…';
  try {
    const d = await api('/api/worker-models');
    status.textContent = d.ok
      ? d.models.length ? `Magnitude is available with ${d.models.length} model${d.models.length === 1 ? '' : 's'}:\n${d.models.join('\\n')}`
        : 'Magnitude is available. No models are downloaded yet. Open Magnitude to choose a recommended text model.'
      : d.error;
  } catch (error) {
    status.textContent = error.message;
  }
}
async function openMagnitude() {
  const status = document.getElementById('runtimeStatus');
  status.textContent = 'Opening Magnitude…';
  try {
    const result = await api('/api/worker-runtime/open', {method: 'POST', body: '{}'});
    status.textContent = result.message;
  } catch (error) {
    status.textContent = error.message;
  }
}
function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
function procStatus(p) {
  const st = String(p.stat || '').toUpperCase();
  const cpu = Number(p.cpu || 0);
  if (st.includes('Z')) return {label:'zombie', cls:'err'};
  if (st.includes('T')) return {label:'stopped', cls:'warn'};
  if (st.includes('D')) return {label:'io-wait', cls:'warn'};
  if (st.includes('S') || st.includes('I')) return {label: cpu > 20 ? 'busy' : 'sleeping', cls: cpu > 20 ? 'warn' : 'ok'};
  if (st.includes('R')) return {label: cpu > 80 ? 'hot' : 'running', cls: cpu > 80 ? 'warn' : 'ok'};
  return {label: st || 'unknown', cls:'warn'};
}
function renderProcesses(targetId, data) {
  const el = document.getElementById(targetId);
  if (!data.ok) { el.innerHTML = `<div class="muted">${esc(data.error || 'Unable to load processes')}</div>`; return; }
  const procs = data.processes || [];
  if (!procs.length) { el.innerHTML = '<div class="muted">No active processes reported.</div>'; return; }
  el.innerHTML = procs.map(p => {
    const s = procStatus(p);
    const cmd = p.args || p.command || '';
    return `<div class="proc-item">
      <div class="proc-top">
        <div><strong>PID ${esc(p.pid)}</strong> <span class="muted">CPU ${esc(p.cpu)}% • MEM ${esc(p.mem)}% • ${esc(p.etime)} • ${esc(p.stat)}</span></div>
        <span class="pill ${s.cls}">${s.label}</span>
      </div>
      <div class="proc-cmd">${esc(cmd)}</div>
    </div>`;
  }).join('');
}
function gib(mib) { return (Number(mib || 0) / 1024).toFixed(1) + ' GiB'; }
let gpuLoading = false;
async function refreshGpu() {
  if (gpuLoading) return;
  gpuLoading = true;
  const el = document.getElementById('gpuOut');
  try {
    let d;
    try { d = await api('/api/gpu'); } catch (_) { d = { ok: false, output: 'GPU probe failed' }; }
    const raw = String(d.output || '');
    let data = null;
    try { data = JSON.parse(raw); } catch (_) {
      const a = raw.indexOf('{'), b = raw.lastIndexOf('}');
      if (a >= 0 && b > a) { try { data = JSON.parse(raw.slice(a, b + 1)); } catch (_) {} }
    }
    if (!d.ok || !data || !data.ok) {
      const msg = String((data && data.error) || d.error || raw || 'GPU data unavailable');
      el.innerHTML = `<div class="muted">${esc(msg.length > 300 ? msg.slice(0, 300) + '…' : msg)}</div>`;
      return;
    }
    const devices = Array.isArray(data.devices) ? data.devices : [];
    const models = (data.ollama && Array.isArray(data.ollama.models)) ? data.ollama.models : [];
    const anyVram = models.some(m => Number(m.vram_mib || 0) > 0);
    const rows = devices.map(dev => {
      const mem = dev.memory_total_mib == null
        ? 'Unified memory'
        : dev.memory_used_mib == null
          ? `${gib(dev.memory_total_mib)} total`
          : `${gib(dev.memory_used_mib)} / ${gib(dev.memory_total_mib)}`;
      const rawUtil = Number(dev.utilization_percent);
      const util = dev.utilization_percent == null || !Number.isFinite(rawUtil) ? null : Math.max(0, Math.min(100, rawUtil));
      const bar = util == null ? '' :
        `<div style="height:6px;background:#090c10;border:1px solid var(--border);border-radius:3px;overflow:hidden;margin-top:4px;"><div style="height:100%;width:${util}%;background:var(--accent);"></div></div>`;
      const badges = `<span class="pill">${esc(dev.vendor || 'gpu')}</span>` +
        (dev.type ? ` <span class="pill">${esc(dev.type)}</span>` : '') +
        (anyVram && dev.memory_total_mib != null ? ' <span class="pill ok">Ollama</span>' : '');
      return `<div class="proc-item">
        <div class="proc-top">
          <div><strong>${esc(dev.name || 'GPU')}</strong> ${badges}</div>
          <span class="pill ${util == null ? '' : 'ok'}">${util == null ? 'n/a' : util + '%'}</span>
        </div>
        <div class="proc-cmd">${esc(mem)}</div>${bar}
      </div>`;
    }).join('');
    const ollama = data.ollama && data.ollama.reachable === false
      ? '<div class="muted" style="margin-top:8px;">Ollama unreachable on worker</div>'
      : models.length
        ? `<div class="muted" style="margin-top:8px;">Ollama loaded: ${models.map(m => `${esc(m.name)} (${esc(m.vram_mib ?? 0)} MiB VRAM)`).join(', ')}</div>`
        : '';
    const note = Array.isArray(data.notes) && data.notes.length
      ? `<div class="muted" style="margin-top:8px;">${esc(data.notes[data.notes.length - 1])}</div>`
      : '';
    el.innerHTML = (devices.length ? rows : '<div class="muted">No GPUs reported by the worker.</div>') + ollama + note;
  } catch (e) {
    el.innerHTML = '<div class="muted">GPU data unavailable.</div>';
  } finally {
    gpuLoading = false;
  }
}
let refreshing = false;
async function refresh() {
  if (refreshing) return;
  refreshing = true;
  try {
  let s;
  try {
    s = await api('/api/state');
  } catch (error) {
    setModelWorker('', false);
    document.getElementById('meta').textContent = 'Local app service needs attention';
    document.getElementById('roleIssue').textContent = error.message;
    return;
  }
  const appVersion = s.app_version ? ` • v${s.app_version}` : '';
  document.getElementById('meta').textContent = `${s.hostname} • ${s.os}${appVersion} • IP ${s.ip}`;
  document.getElementById('btnHost').setAttribute('aria-pressed', s.mode === 'host' ? 'true' : 'false');
  document.getElementById('btnWorker').setAttribute('aria-pressed', s.mode === 'worker' ? 'true' : 'false');
  document.getElementById('btnWorker').disabled = s.worker_mode_supported !== true;
  document.getElementById('btnWorker').title = s.worker_mode_supported === true
    ? 'Use this computer as a Linux Worker'
    : 'Worker mode is unavailable on this platform; use a Linux Worker';
  const setupButton = document.getElementById('checkSetup');
  if (setupButton.dataset.role !== s.mode) {
    if (!setupButton.dataset.role) setupButton.disabled = false;
    setupButton.dataset.role = s.mode;
    document.getElementById('setupStatus').textContent = '';
  }
  const roleName = s.mode === 'host' ? 'Host' : 'Worker';
  document.getElementById('roleHeading').textContent = roleName;
  document.getElementById('roleDescription').textContent = s.mode === 'host'
    ? 'Pair with a Linux Worker to check status and delegate text tasks with approval.'
    : 'Make this computer available to a Host over your LAN or existing VPN.';
  const setupGuide = document.getElementById('setupGuide');
  document.getElementById('setupTitle').textContent = s.mode === 'host' ? 'Connect your computers' : 'Make this computer available';
  document.getElementById('setupIntro').textContent = s.mode === 'host'
    ? 'Start Host and Worker, then choose Pair Worker on the Host.'
    : 'Relay prepares the existing SSH service and keeps its Worker service available after the app window closes.';
  document.getElementById('setupSteps').innerHTML = s.mode === 'host'
    ? '<li>Choose Pair Worker on the Host.</li><li>Open the request on the Worker and confirm that the five-digit codes match.</li><li>Verify the pairing. The Worker owner can then allow local inference.</li>'
    : '<li>Start Worker and approve any operating system setup prompt.</li><li>Confirm that OpenSSH is reachable on this computer.</li><li>Use the Host app to verify SSH access.</li>';
  const roleStatus = document.getElementById('roleStatus');
  roleStatus.className = 'status' + (s.role_running ? (s.mode === 'worker' ? ' ready' : ' active') : '');
  roleStatus.lastElementChild.textContent = s.role_running ? (s.mode === 'worker' ? 'Available' : 'Scanning') : 'Stopped';
  const roleAction = document.getElementById('roleAction');
  roleAction.dataset.running = String(s.role_running);
  roleAction.textContent = (s.role_running ? 'Stop ' : 'Start ') + roleName;
  document.getElementById('roleIssue').textContent = s.role_issue || '';
  const sshReadiness = document.getElementById('sshReadiness');
  sshReadiness.className = 'status' + (s.ssh_server_ready ? ' ready' : '');
  sshReadiness.lastElementChild.textContent = s.ssh_server_ready
    ? `OpenSSH is reachable on port ${s.ssh_setup_port}`
    : `OpenSSH is not reachable on port ${s.ssh_setup_port}`;
  document.getElementById('hostView').style.display = s.mode === 'host' ? 'block' : 'none';
  document.getElementById('workerView').style.display = s.mode === 'worker' ? 'block' : 'none';
  if (s.mode === 'host') {
    if (s.pairing_pending_host && pairingDraftRevision === 0) {
      const review = await api('/api/pair/review-code');
      if (pairingDraftRevision === 0) {
        pairingDraftRevision++;
        document.getElementById('manualTarget').value = s.pairing_pending_host;
        document.getElementById('manualPort').value = String(s.pairing_pending_port || 22);
        document.getElementById('pairFingerprint').value = s.pairing_pending_fingerprint || '';
        setPairingRequest(review.commitment);
      }
    }
    const [st, w] = await Promise.all([api('/api/status'), api('/api/workers')]);
    const authenticated = st.ok;
    setModelWorker(s.mode === 'host' && s.role_running ? s.worker_host_fingerprint : '', authenticated);
    setupGuide.hidden = authenticated;
    if (!authenticated) {
      document.getElementById('setupTitle').textContent = s.configured_target ? 'Worker connection check' : 'Connect your computers';
      document.getElementById('setupIntro').textContent = s.configured_target
        ? 'Relay could not verify its saved Worker identity. Check the Worker SSH service and Relay key approval.'
        : 'Choose Pair Worker beside the discovered Linux Worker.';
    }
    document.getElementById('hostStatus').textContent = st.output || 'Not connected';
    const el = document.getElementById('workersList');
    const target = (s.configured_target || '').trim();
    if (authenticated) {
      const host = (st.output.match(/^Worker:\\s*(.+)$/m) || [,'Unknown worker'])[1].trim();
      renderActiveWorker(host, target, true);
    } else {
      renderActiveWorker('', target, false);
    }
    if (!authenticated || workerPickerOpen) {
      const workers = Array.isArray(w.workers) ? w.workers : [];
      const snapshot = JSON.stringify(workers.map(({last_seen, ...worker}) => worker));
      if (snapshot !== displayedWorkers) {
        displayedWorkers = snapshot;
        renderWorkerList(el, workers);
      }
    }
  } else {
    setModelWorker('', false);
    setupGuide.hidden = Boolean(s.role_running);
    document.getElementById('workerInfo').textContent =
      `Beacon: ${s.beacon_running ? 'Broadcasting on LAN (UDP 45454)' : 'Stopped'}\n` +
      `Relay SSH account: compute-relay\nAddress: ${s.ip}:${s.ssh_port}\n` +
      `SSH Fingerprint: ${s.fingerprint}`;
    const credentialUiAvailable = s.mode === 'worker' && s.credential_enrollment_supported === true;
    document.getElementById('workerPairingCard').hidden = !credentialUiAvailable;
    document.getElementById('workerCredentialsCard').hidden = !credentialUiAvailable;
    if (credentialUiAvailable) await Promise.all([loadWorkerCredentials(), loadPairingRequests()]);
  }
  } finally {
    refreshing = false;
  }
}
refresh();
setInterval(refresh, 3000);
setInterval(loadHostPairingCode, 1500);
setInterval(updatePairingCountdowns, 1000);
setInterval(() => { if (modelTask && modelWorkerFingerprint && modelWorkerConnected) readModelTask(modelCancelRequested); }, 2500);
runAppUpdate('check');
setInterval(() => runAppUpdate('check'), 6 * 60 * 60 * 1000);
setInterval(() => runAppUpdate('state'), 2000);
</script>
</body>
</html>
"""


def run_cmd(cmd: list[str], timeout: int = 15) -> tuple[bool, str]:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        out = (proc.stdout or "") + (proc.stderr or "")
        return proc.returncode == 0, out.strip() or f"(exit {proc.returncode})"
    except Exception as exc:
        return False, str(exc)


def persist_role_state(mode: str, running: bool) -> None:
    with config_lock(CONFIG_PATH):
        config = read_json_object(CONFIG_PATH)
        config["selected_role"] = mode
        config["role_running"] = running
        atomic_write_json(CONFIG_PATH, config, mode=0o600)


def _worker_credential_mode_error() -> str | None:
    if platform.system() != "Linux":
        return "Relay credential enrollment is available only on a Linux Worker."
    if STATE["mode"] != "worker":
        return "Switch this computer to Worker mode before managing Host credentials."
    return None


def _is_server_uuid(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = uuid.UUID(value)
    except ValueError:
        return False
    return str(parsed) == value and parsed.version == 4 and parsed.variant == uuid.RFC_4122


def _validate_worker_credential_metadata(value: object) -> dict:
    if not isinstance(value, dict) or set(value) != WORKER_CREDENTIAL_FIELDS:
        raise ValueError("Saved Worker credential metadata is malformed.")
    if not _is_server_uuid(value.get("credential_id")) or not _is_server_uuid(value.get("host_id")):
        raise ValueError("Saved Worker credential ID is malformed.")
    fingerprint = value.get("fingerprint")
    if not isinstance(fingerprint, str) or not WORKER_CREDENTIAL_FINGERPRINT_RE.fullmatch(fingerprint):
        raise ValueError("Saved Worker credential fingerprint is malformed.")
    try:
        digest = base64.b64decode(fingerprint.removeprefix("SHA256:") + "=", validate=True)
    except ValueError as error:
        raise ValueError("Saved Worker credential fingerprint is malformed.") from error
    encoded_digest = fingerprint.removeprefix("SHA256:")
    if (len(digest) != 32 or base64.b64encode(digest).decode("ascii").rstrip("=") != encoded_digest or
            value.get("grants") not in (worker_credentials.INITIAL_GRANTS, worker_credentials.INFERENCE_GRANTS)):
        raise ValueError("Saved Worker credential grants are invalid.")
    return {
        "credential_id": value["credential_id"],
        "host_id": value["host_id"],
        "fingerprint": fingerprint,
        "grants": list(value["grants"]),
    }


def _worker_credentials_from_config(config: dict) -> list[dict]:
    records = config.get(WORKER_CREDENTIALS_KEY, [])
    if not isinstance(records, list):
        raise ValueError("Saved Worker credential list is malformed.")
    validated = [_validate_worker_credential_metadata(record) for record in records]
    ids = [record["credential_id"] for record in validated]
    if len(ids) != len(set(ids)):
        raise ValueError("Saved Worker credential IDs are duplicated.")
    return validated


def worker_credential_list() -> list[dict]:
    if (message := _worker_credential_mode_error()) is not None:
        raise ValueError(message)
    config = read_json_object(CONFIG_PATH)
    pending = config.get("relay_inference_pending", [])
    return [{**record, "inference_unknown": True} if record["credential_id"] in pending else record
            for record in _worker_credentials_from_config(config)]


def _save_worker_credential(metadata: dict) -> None:
    metadata = _validate_worker_credential_metadata(metadata)
    with config_lock(CONFIG_PATH):
        config = read_json_object(CONFIG_PATH)
        records = _worker_credentials_from_config(config)
        for existing in records:
            if existing["credential_id"] == metadata["credential_id"]:
                if existing == metadata:
                    return
                raise ValueError("Saved credential ID conflicts with existing Worker metadata.")
        config[WORKER_CREDENTIALS_KEY] = [*records, metadata]
        atomic_write_json(CONFIG_PATH, config, mode=0o600)


def _remove_worker_credential(credential_id: str) -> None:
    with config_lock(CONFIG_PATH):
        config = read_json_object(CONFIG_PATH)
        records = _worker_credentials_from_config(config)
        remaining = [record for record in records if record["credential_id"] != credential_id]
        if len(remaining) == len(records):
            return
        config[WORKER_CREDENTIALS_KEY] = remaining
        config["relay_inference_pending"] = [item for item in config.get("relay_inference_pending", []) if item != credential_id]
        atomic_write_json(CONFIG_PATH, config, mode=0o600)


def _normalize_host_public_key(value: object) -> tuple[str, str]:
    if not isinstance(value, str) or "\n" in value or "\r" in value:
        raise ValueError("Paste one ssh-ed25519 public-key line.")
    try:
        if len(value.encode("utf-8", errors="strict")) > worker_credentials.MAX_PUBLIC_KEY_BYTES:
            raise ValueError("The public key exceeds the 8 KiB limit.")
    except UnicodeEncodeError as error:
        raise ValueError("The public key contains invalid text.") from error
    parts = value.strip().split()
    if len(parts) < 2 or parts[0] != "ssh-ed25519":
        raise ValueError("Paste one ssh-ed25519 public-key line.")
    try:
        return worker_credentials.validate_ed25519_public_key(" ".join(parts[:2]))
    except worker_credentials.CredentialError as error:
        raise ValueError(str(error)) from error


def _validate_identity_helper_response(response: object) -> None:
    if (not isinstance(response, dict) or set(response) != {"ok", "identity_ready"} or
            response.get("ok") is not True or response.get("identity_ready") is not True):
        raise ValueError("The Worker identity helper returned an invalid response.")


def _validate_add_helper_response(response: object, fingerprint: str) -> tuple[dict, bool]:
    fields = {"ok", "credential_id", "host_id", "fingerprint", "grants", "created"}
    if not isinstance(response, dict) or set(response) != fields or response.get("ok") is not True:
        raise ValueError("The Worker credential helper returned an invalid response.")
    created = response.get("created")
    if type(created) is not bool:
        raise ValueError("The Worker credential helper returned an invalid response.")
    metadata = _validate_worker_credential_metadata({
        key: response[key] for key in WORKER_CREDENTIAL_FIELDS
    })
    if created and metadata["grants"] != worker_credentials.INITIAL_GRANTS:
        raise ValueError("New credentials must grant status access only.")
    if metadata["fingerprint"] != fingerprint:
        raise ValueError("The Worker returned a fingerprint that does not match the pasted key.")
    return metadata, created


def _validate_revoke_helper_response(response: object, credential_id: str) -> None:
    if (not isinstance(response, dict) or set(response) != {"ok", "credential_id", "revoked"} or
            response.get("ok") is not True or response.get("credential_id") != credential_id or
            type(response.get("revoked")) is not bool):
        raise ValueError("The Worker credential helper returned an invalid response.")


def _rollback_worker_credential(metadata: dict) -> tuple[bool, str]:
    ok, response = lifecycle._linux_credential_helper(
        "credential-revoke", {"action": "credential-revoke", "credential_id": metadata["credential_id"]},
    )
    if not ok:
        return False, str(response)
    try:
        _validate_revoke_helper_response(response, metadata["credential_id"])
    except ValueError as error:
        return False, str(error)
    return True, ""


def enroll_worker_credential(payload: dict) -> tuple[int, dict]:
    with ROLE_OPERATION_LOCK:
        return _enroll_worker_credential(payload)


def prepare_worker_pairing_review(payload: dict) -> tuple[int, dict]:
    global WORKER_PAIRING_REVIEW
    if platform.system() != "Linux" or STATE["mode"] != "worker":
        return 409, {"ok": False, "error": "Pairing review is available only in Linux Worker mode."}
    commitment = payload.get("commitment")
    if set(payload) != {"commitment"} or not isinstance(commitment, str) or not re.fullmatch(r"[0-9a-f]{64}", commitment):
        return 400, {"ok": False, "error": "Choose a valid Host pairing request."}
    with WORKER_PAIRING_REVIEW_LOCK:
        WORKER_PAIRING_REVIEW = None
        try:
            worker = get_ssh_fingerprint()
            request = next((item for item in list_pairing_requests(worker)
                            if item["commitment"] == commitment), None)
            if request is None:
                raise ValueError("Pairing request expired. Send a fresh request from the Host.")
            public_key, host_fingerprint = _normalize_host_public_key(request["public_key"])
            if host_fingerprint != request["fingerprint"]:
                raise ValueError("Host key fingerprint does not match its pairing request.")
            remaining = min(SHARE_TTL_SECONDS, request["expires_at"] - time.time())
            if remaining <= 0:
                raise ValueError("Pairing request expired. Send a fresh request from the Host.")
            expires_at_unix = time.time() + remaining
            expires_at = time.monotonic() + remaining
            code = review_host_request(request["target"], request["port"], commitment, worker, host_fingerprint)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            return 409, {"ok": False, "error": str(error)}
        WORKER_PAIRING_REVIEW = {
            "commitment": commitment,
            "public_key": public_key,
            "fingerprint": host_fingerprint,
            "expires_at": expires_at,
        }
        return 200, {"ok": True, "code": code, "expires_at": expires_at_unix}


def approve_worker_pairing(payload: dict) -> tuple[int, dict]:
    global WORKER_PAIRING_REVIEW
    mode_error = _worker_credential_mode_error()
    if mode_error:
        return 409, {"ok": False, "error": mode_error}
    commitment = payload.get("commitment")
    if (set(payload) != {"commitment", "confirmed"} or payload.get("confirmed") is not True
            or not isinstance(commitment, str) or not re.fullmatch(r"[0-9a-f]{64}", commitment)):
        return 400, {"ok": False, "error": "Review a valid Host pairing request before approval."}
    with WORKER_PAIRING_REVIEW_LOCK:
        review = WORKER_PAIRING_REVIEW
        if review is None or time.monotonic() >= review["expires_at"]:
            WORKER_PAIRING_REVIEW = None
            return 409, {"ok": False, "error": "Pairing review expired. Choose the Host request and compare a fresh code."}
        if not secrets.compare_digest(commitment, review["commitment"]):
            return 409, {"ok": False, "error": "The Host request changed. Review its current code before approval."}
        status, response = enroll_worker_credential({"public_key": review["public_key"], "confirmed": True})
        if status == 200:
            WORKER_PAIRING_REVIEW = None
        return status, response


def _enroll_worker_credential(payload: dict) -> tuple[int, dict]:
    mode_error = _worker_credential_mode_error()
    if mode_error:
        return 409, {"ok": False, "error": mode_error}
    if set(payload) != {"public_key", "confirmed"}:
        return 400, {"ok": False, "error": "Only a public_key and explicit confirmation are accepted."}
    if payload.get("confirmed") is not True:
        return 400, {"ok": False, "error": "Confirm that you trust this Host key before approving it."}
    try:
        public_key, fingerprint = _normalize_host_public_key(payload.get("public_key"))
    except ValueError as error:
        return 400, {"ok": False, "error": str(error)}

    identity_ok, identity_result = lifecycle._linux_credential_helper("identity-ensure")
    if not identity_ok:
        detail = str(identity_result).strip()
        message = (
            "Worker identity setup was canceled or failed validation. Treat a partially completed setup as "
            "repair-required before retrying; no credential was added."
        )
        return 409, {"ok": False, "error": message, "detail": detail[:500]}
    try:
        _validate_identity_helper_response(identity_result)
    except ValueError as error:
        return 502, {"ok": False, "error": f"{error} No credential was added."}

    added_ok, add_result = lifecycle._linux_credential_helper(
        "credential-add", {"action": "credential-add", "public_key": public_key},
    )
    if not added_ok:
        return 409, {"ok": False, "error": str(add_result)[:1000]}
    try:
        metadata, created = _validate_add_helper_response(add_result, fingerprint)
    except ValueError as error:
        if (isinstance(add_result, dict) and add_result.get("created") is True and
                _is_server_uuid(add_result.get("credential_id"))):
            partial_metadata = {"credential_id": add_result["credential_id"]}
            rollback_ok, rollback_error = _rollback_worker_credential(partial_metadata)
            detail = "The newly created credential was revoked." if rollback_ok else (
                f"Credential {partial_metadata['credential_id']} ({fingerprint}) may remain active; "
                f"rollback failed: {rollback_error}"
            )
        elif (isinstance(add_result, dict) and add_result.get("created") is False and
              _is_server_uuid(add_result.get("credential_id"))):
            detail = (
                f"Existing credential {add_result['credential_id']} ({fingerprint}) may remain active; "
                "it was not revoked."
            )
        else:
            detail = "No trusted credential ID was available for rollback."
        return 502, {"ok": False, "error": f"{error} {detail}"}

    try:
        _save_worker_credential(metadata)
    except (OSError, TypeError, ValueError) as error:
        if created:
            rollback_ok, rollback_error = _rollback_worker_credential(metadata)
            if rollback_ok:
                try:
                    # atomic_write_json can report a directory-sync error after replace;
                    # remove the record if it became visible before the failure.
                    _remove_worker_credential(metadata["credential_id"])
                    detail = "The new credential was rolled back."
                except (OSError, TypeError, ValueError) as cleanup_error:
                    detail = (
                        f"The new credential was rolled back, but its saved metadata could not be removed: "
                        f"{cleanup_error}"
                    )
            else:
                detail = (
                    f"Credential {metadata['credential_id']} may remain active; rollback failed: {rollback_error}"
                )
        else:
            detail = (
                f"This credential already exists and remains active. Retry enrollment to save it. "
                f"ID {metadata['credential_id']}, fingerprint {metadata['fingerprint']}."
            )
        return 500, {
            "ok": False,
            "error": f"Worker credential settings could not be saved: {error}. {detail}",
            "credential": metadata,
            "created": created,
        }
    return 200, {"ok": True, "credential": metadata, "created": created}


def change_inference_access(payload: dict) -> tuple[int, dict]:
    with ROLE_OPERATION_LOCK:
        if (error := _worker_credential_mode_error()) is not None:
            return 409, {"error": error}
        credential_id = payload.get("credential_id")
        enabled = payload.get("enabled")
        if (set(payload) != {"credential_id", "enabled", "confirmed"} or not _is_server_uuid(credential_id)
                or type(enabled) is not bool or payload["confirmed"] is not True):
            return 400, {"error": "Select a saved Host and confirm its inference permission."}
        try:
            with config_lock(CONFIG_PATH):
                config = read_json_object(CONFIG_PATH)
                records = _worker_credentials_from_config(config)
                record = next((item for item in records if item["credential_id"] == credential_id), None)
                if record is None:
                    return 404, {"error": "The selected Host is missing from Worker settings."}
                request = {"action": "credential-inference", "credential_id": credential_id,
                           "fingerprint": record["fingerprint"], "enabled": enabled}
                pending = config.get("relay_inference_pending", [])
                if not isinstance(pending, list):
                    raise ValueError("Invalid pending inference permissions.")
                config["relay_inference_pending"] = list(dict.fromkeys([*pending, credential_id]))
                atomic_write_json(CONFIG_PATH, config, mode=0o600)
                ok, result = lifecycle._linux_credential_helper("credential-inference", request)
                if not ok:
                    return 409, {"error": "Permission state is unknown. Remove inference access to confirm. " + str(result)[:800]}
                grants = worker_credentials.INFERENCE_GRANTS if enabled else worker_credentials.INITIAL_GRANTS
                if result != {"ok": True, "credential_id": credential_id, "grants": grants}:
                    return 502, {"error": "Could not confirm the permission change. Retry or revoke this Host."}
                record["grants"] = list(grants)
                config[WORKER_CREDENTIALS_KEY] = records
                config["relay_inference_pending"] = [item for item in config["relay_inference_pending"] if item != credential_id]
                atomic_write_json(CONFIG_PATH, config, mode=0o600)
        except (ValueError, TypeError, OSError) as error:
            return 409, {"error": f"Worker settings could not be synchronized: {error}. Retry or revoke this Host."}
        return 200, {"ok": True, "credential": record}


def revoke_worker_credential(payload: dict) -> tuple[int, dict]:
    with ROLE_OPERATION_LOCK:
        return _revoke_worker_credential(payload)


def _revoke_worker_credential(payload: dict) -> tuple[int, dict]:
    mode_error = _worker_credential_mode_error()
    if mode_error:
        return 409, {"ok": False, "error": mode_error}
    if set(payload) != {"credential_id", "confirmed"}:
        return 400, {"ok": False, "error": "Only a saved credential_id and explicit confirmation are accepted."}
    credential_id = payload.get("credential_id")
    if not _is_server_uuid(credential_id):
        return 400, {"ok": False, "error": "Credential ID must be a server-issued UUID."}
    if payload.get("confirmed") is not True:
        return 400, {"ok": False, "error": "Confirm credential revocation before continuing."}
    try:
        records = worker_credential_list()
    except (OSError, TypeError, ValueError) as error:
        return 409, {"ok": False, "error": f"Saved Worker credential settings need attention: {error}"}
    if not any(record["credential_id"] == credential_id for record in records):
        return 404, {"ok": False, "error": "Only a saved Worker credential can be revoked here."}

    ok, response = lifecycle._linux_credential_helper(
        "credential-revoke", {"action": "credential-revoke", "credential_id": credential_id},
    )
    if not ok:
        return 409, {"ok": False, "error": str(response)[:1000]}
    try:
        _validate_revoke_helper_response(response, credential_id)
        _remove_worker_credential(credential_id)
    except (OSError, TypeError, ValueError) as error:
        return 500, {
            "ok": False,
            "error": f"Worker credential was revoked, but its saved metadata could not be removed: {error}",
            "credential_id": credential_id,
        }
    return 200, {"ok": True, "credential_id": credential_id, "revoked": response["revoked"]}


def apply_mode(mode: str) -> tuple[bool, str]:
    with ROLE_OPERATION_LOCK:
        if mode == "worker" and platform.system() != "Linux":
            return False, "Worker mode is unavailable on this platform. Use a Linux Worker."
        running = _role_is_running(STATE["mode"])
        if running and mode != STATE["mode"]:
            return False, "Stop the current role before switching this machine."
        try:
            persist_role_state(mode, running)
        except (OSError, ValueError) as error:
            return False, f"Role preference was not saved: {error}"
        if STATE["mode"] != mode:
            HOST_KEY_SHARE.stop()
            stop_pairing_review()
        STATE.update(mode=mode, running=running)
        return True, f"Selected {mode.title()} mode."


def review_setup(role: str) -> dict:
    """Inspect the selected role without making system changes."""
    from app.setup_checks import inspect_setup
    if role == "worker":
        if platform.system() != "Linux":
            return {"state": "blocked", "reason": "Worker requires Linux.", "changes": []}
        return lifecycle.setup_worker_plan()
    report = inspect_setup("host")
    missing = [c for c in report["components"] if c["required"] and
               c["state"] not in ("ready", "consistent")]
    if missing:
        return {"state": "blocked", "changes": [],
                "reason": "Repair the Compute Relay installation before starting Host."}
    changes = [] if _role_is_running("host") else [
        {"id": "host-start", "description": "Start Host discovery and its local session.",
         "privileged": False, "bytes": 0}]
    return {"state": "changes" if changes else "ready", "changes": changes,
            "reason": "", "revision": "host-running" if not changes else "host-stopped"}


def apply_setup(role: str, plan: dict) -> tuple[bool, str]:
    with ROLE_OPERATION_LOCK:
        if STATE["mode"] != role:
            return False, "Role changed. Review setup again."
        if role == "host":
            return _start_role()
        ok, message = lifecycle.setup_worker(plan["revision"])
        if not ok:
            STATE["issue"] = message
            return False, message
        try:
            persist_role_state("worker", True)
        except (OSError, ValueError):
            STATE.update(running=lifecycle.worker_is_running(),
                         issue="Worker started, but its role preference could not be saved.")
            return False, STATE["issue"]
        STATE.update(running=lifecycle.worker_is_running(), issue="")
        return STATE["running"], message


def _role_is_running(mode: str) -> bool:
    return STATE["running"] if mode == "host" else lifecycle.worker_is_running()


def start_role() -> tuple[bool, str]:
    with ROLE_OPERATION_LOCK:
        return _start_role()


def _start_role() -> tuple[bool, str]:
    global HOST_SESSION
    mode = STATE["mode"]
    if mode == "worker" and platform.system() != "Linux":
        return False, "Worker mode is unavailable on this platform. Use a Linux Worker."
    if _role_is_running(mode):
        return True, f"{mode.title()} is already running."
    if mode == "worker":
        ok, message = lifecycle.start_worker()
        if not ok:
            STATE["issue"] = message
            return False, message
    else:
        try:
            CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
            HOST_SESSION = host_session.acquire(CONFIG_PATH)
            SCANNER.start()
        except OSError as error:
            host_session.release(HOST_SESSION)
            HOST_SESSION = None
            STATE["issue"] = f"Host could not start: {error}"
            return False, STATE["issue"]
    try:
        persist_role_state(mode, True)
    except (OSError, ValueError) as error:
        if mode == "worker":
            stopped, detail = lifecycle.stop_worker()
            if not stopped:
                STATE.update(running=lifecycle.worker_is_running(),
                             issue=f"Worker state could not be saved: {error}. Stop failed: {detail}")
                return False, STATE["issue"]
        else:
            SCANNER.stop()
            host_session.release(HOST_SESSION)
            HOST_SESSION = None
        STATE.update(running=False, issue=f"{mode.title()} did not start because its state could not be saved: {error}")
        return False, STATE["issue"]
    STATE.update(running=True, issue="")
    return True, f"{mode.title()} is running."


def stop_role() -> tuple[bool, str]:
    with ROLE_OPERATION_LOCK:
        return _stop_role()


def _stop_role() -> tuple[bool, str]:
    global HOST_SESSION
    mode = STATE["mode"]
    if mode == "worker":
        ok, message = lifecycle.stop_worker()
        if not ok:
            # A failed stop may leave the service running or only fail during cleanup.
            STATE.update(running=lifecycle.worker_is_running(), issue=message)
            return False, message
    else:
        host_session.release(HOST_SESSION)
        HOST_SESSION = None
        SCANNER.stop()
        stop_pairing_review()
        HOST_KEY_SHARE.stop()
    try:
        persist_role_state(mode, False)
    except (OSError, ValueError) as error:
        STATE.update(running=False, issue=f"Stopped, but the saved role state could not be updated: {error}")
        return False, STATE["issue"]
    STATE.update(running=False, issue="")
    return True, message if mode == "worker" else f"{mode.title()} stopped."


def start_host_key_share(payload: dict) -> tuple[int, dict]:
    with ROLE_OPERATION_LOCK:
        if STATE["mode"] != "host":
            return 409, {"ok": False, "error": "A Host key can be shared only in Host mode."}
        if not STATE["running"]:
            return 409, {"ok": False, "error": "Start Host before sharing the Relay public key."}
        if set(payload) != {"confirmed"} or payload.get("confirmed") is not True:
            return 400, {"ok": False, "error": "Confirm the Host key share request."}
        try:
            with config_lock(CONFIG_PATH):
                pending = read_json_object(CONFIG_PATH).get("relay_pairing_pending")
            if not isinstance(pending, dict):
                raise ValueError("Prepare a Worker pairing before sharing the Host key.")
            host = pairing._host_name(pending.get("host"))
            port = pending.get("ssh_port")
            if type(port) is not int or not 1 <= port <= 65535:
                raise ValueError("The prepared Worker SSH port is invalid. Prepare the Worker pairing again.")
            identity = pairing.current_host_identity()
            if identity["identity_file"] != pending.get("identity_file"):
                raise ValueError("The prepared Host identity changed. Prepare the Worker pairing again.")
            result = HOST_KEY_SHARE.start(identity["public_key"], identity["fingerprint"], get_local_ip((host, port)))
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            return 409, {"ok": False, "error": str(error)}
        return 200, {"ok": True, **result}


def connect_to_worker(target: str, ssh_port: int = 22) -> tuple[bool, str]:
    try:
        target = pairing._host_name(target)
    except ValueError as error:
        return False, str(error)
    if isinstance(ssh_port, bool) or not isinstance(ssh_port, int) or not 1 <= ssh_port <= 65535:
        return False, "SSH port must be an integer from 1 to 65535."
    try:
        with config_lock(CONFIG_PATH):
            config = read_json_object(CONFIG_PATH)
        if (config.get("managed_pairing") is not True or config.get("ssh_host") != target or
                config.get("ssh_port", 22) != ssh_port):
            return False, "Only the saved Relay-managed Worker identity can connect. Prepare and verify pairing first."
        from compute_handoff import request_worker
        response = request_worker(config, {"op": "status"})
        if response.get("ok") is not True or not isinstance(response.get("status"), dict):
            return False, str(response.get("error") or "Relay Worker identity verification failed.")
    except SystemExit as error:
        return False, str(error) or "Could not verify the Relay Worker identity."
    except (OSError, ValueError) as error:
        return False, f"Relay Worker verification failed: {error}"
    return True, f"Relay identity verified with {target}. Aggregate worker.status is available. Keep Host running. For text tasks, allow local inference on the Worker."


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        return

    def _send_json(self, data: dict, status: int = 200) -> None:
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _trusted_request(self) -> bool:
        host = self.headers.get("Host", "")
        expected_host = f"127.0.0.1:{self.server.server_address[1]}"
        origin = self.headers.get("Origin")
        if host != expected_host or (origin and origin != f"http://{expected_host}"):
            return False
        token = os.environ.get("COMPUTE_RELAY_SESSION_TOKEN", "")
        supplied = self.headers.get("X-Compute-Relay-Token", "")
        return bool(token) and hmac.compare_digest(token, supplied)

    def do_GET(self) -> None:
        path = urllib.parse.urlparse(self.path).path
        # The native macOS updater only needs public, read-only release metadata.
        if path == "/api/update/mac-feed" and self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}":
            update = getattr(self.server, "desktop_update", None)
            if platform.system() == "Darwin" and update:
                self._send_json(update)
            else:
                self.send_response(204)
                self.end_headers()
            return
        if not self._trusted_request():
            self._send_json({"error": "Unauthorized local app request"}, status=403)
            return
        if path == "/":
            body = HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Security-Policy", "default-src 'self'; connect-src 'self'; img-src 'self' data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if path == "/api/integrations/status":
            if self.path != path:
                self._send_json({"error": "Client check takes no parameters."}, status=400)
            else:
                self._send_json({"clients": installed_clients()})
            return

        if path == "/api/worker-runtime/offer":
            if self.path != path:
                self._send_json({"error": "Runtime review takes no parameters."}, status=400)
                return
            try:
                self._send_json(RUNTIME_OPERATIONS.plan(STATE["mode"], review_runtime))
            except (OSError, RuntimeError, ValueError, subprocess.SubprocessError):
                self._send_json({"error": "Could not verify the Magnitude release."}, status=503)
            return

        if path == "/api/setup/plan":
            if self.path != path:
                self._send_json({"error": "Setup review takes no parameters."}, status=400)
                return
            try:
                self._send_json(setup_operations.plan(STATE["mode"], review_setup))
            except (OSError, RuntimeError, ValueError):
                self._send_json({"error": "Could not review setup."}, status=503)
            return

        if path == "/api/setup/check":
            if self.client_address[0] != "127.0.0.1":
                self._send_json({"error": "Local requests only."}, status=403)
                return
            if self.path != path:
                self._send_json({"error": "Setup checks take no parameters."}, status=400)
                return
            try:
                from app.setup_checks import inspect_setup
                report = inspect_setup(STATE["mode"])
            except (ImportError, OSError, RuntimeError, ValueError):
                self._send_json({"error": "Could not check setup."}, status=503)
                return
            self._send_json(report)
            return

        if path == "/api/update/check":
            target = {"Darwin": "mac", "Linux": "linux"}.get(platform.system())
            version = os.environ.get("COMPUTE_RELAY_APP_VERSION", "")
            try:
                if not target or not version:
                    raise RuntimeError("Updates require an installed desktop app.")
                update = release_update.latest_update(version, target)
            except (OSError, RuntimeError, ValueError, TypeError, KeyError) as error:
                self._send_json({"error": f"Could not check for updates. {error}"}, status=503)
                return
            self.server.desktop_update = update
            self._send_json({"version": update["version"] if update else None})
            return

        if path == "/api/state":
            cfg = {}
            if CONFIG_PATH.exists():
                try:
                    cfg = read_json_object(CONFIG_PATH)
                except (OSError, ValueError) as error:
                    STATE["issue"] = f"Configuration needs attention: {error}"
            pending = cfg.get("relay_pairing_pending") if isinstance(cfg, dict) else None
            if not isinstance(pending, dict):
                pending = {}
            mode = STATE["mode"]
            role_running = _role_is_running(mode)
            role_issue = STATE["issue"]
            if mode == "worker" and platform.system() == "Linux":
                pending_message = _worker_update_pending_message(role_running)
                if pending_message:
                    role_issue = " ".join(part for part in (role_issue, pending_message) if part)
            self._send_json({
                "mode": mode,
                "role_running": role_running,
                "role_issue": role_issue,
                "app_version": os.environ.get("COMPUTE_RELAY_APP_VERSION", ""),
                "hostname": socket.gethostname(),
                "os": f"{platform.system()} {platform.release()}",
                "ip": get_local_ip(),
                "fingerprint": get_ssh_fingerprint(),
                "beacon_running": role_running and mode == "worker",
                "ssh_server_ready": lifecycle.ssh_server_ready(worker_ssh_port()),
                "ssh_setup_port": worker_ssh_port(),
                "credential_enrollment_supported": platform.system() == "Linux",
                "worker_mode_supported": platform.system() == "Linux",
                "configured_target": (cfg.get("ssh_host") or "") if cfg.get("managed_pairing") is True else "",
                "configured_ssh_port": cfg.get("ssh_port", 22),
                "pairing_pending_host": pending.get("host", ""),
                "pairing_pending_port": pending.get("ssh_port", 22),
                "pairing_pending_fingerprint": pending.get("fingerprint", ""),
                "worker_host_fingerprint": cfg.get("worker_host_fingerprint", "") if cfg.get("managed_pairing") is True else "",
                "ssh_port": worker_ssh_port(),
            })
            return

        if path == "/api/host-identity":
            if STATE["mode"] != "host":
                self._send_json({"error": "Host identity is available only in Host mode."}, status=409)
                return
            try:
                self._send_json(pairing.current_host_identity())
            except (OSError, ValueError, subprocess.SubprocessError) as error:
                self._send_json({"error": str(error)}, status=409)
            return

        if path == "/api/workers":
            self._send_json({"workers": SCANNER.list_workers()})
            return

        if path == "/api/pair/requests":
            if platform.system() != "Linux" or STATE["mode"] != "worker":
                self._send_json({"error": "Pairing requests are available only in Linux Worker mode."}, status=409)
                return
            try:
                fingerprint = get_ssh_fingerprint()
                requests = list_pairing_requests(fingerprint) if WORKER_CREDENTIAL_FINGERPRINT_RE.fullmatch(fingerprint) else []
            except (OSError, subprocess.SubprocessError) as error:
                self._send_json({"error": f"Local network discovery is unavailable: {error}"}, status=409)
                return
            self._send_json({"requests": [
                {"target": item["target"], "commitment": item["commitment"],
                 "expires_at": item["expires_at"]}
                for item in requests
            ]})
            return

        if path == "/api/pair/review-code":
            if STATE["mode"] != "host":
                self._send_json({"error": "The comparison code is available in Host mode."}, status=409)
                return
            review = PAIRING_REVIEW
            self._send_json({"commitment": review.commitment if review else None, "code": review.code if review else None})
            return

        if path == "/api/worker-credentials":
            try:
                self._send_json({"credentials": worker_credential_list()})
            except (OSError, TypeError, ValueError) as error:
                self._send_json({"error": f"Saved Worker credential settings need attention: {error}"}, status=409)
            return

        if path == "/api/status":
            try:
                with config_lock(CONFIG_PATH):
                    config = read_json_object(CONFIG_PATH)
            except FileNotFoundError:
                config = {}
            except (OSError, ValueError) as error:
                self._send_json({"ok": False, "code": "config_error", "output": str(error)}, status=409)
                return
            if config.get("managed_pairing") is not True:
                self._send_json({
                    "ok": False, "code": "unpaired",
                    "output": "No Relay-managed Worker pairing is active.",
                })
                return
            ok, out = run_cmd([sys.executable, str(ROOT / "compute_handoff.py"), "status"], timeout=30)
            self._send_json({"ok": ok, "output": out})
            return

        if path == "/api/local-models":
            if STATE["mode"] != "host" or not _role_is_running("host"):
                self._send_json({"ok": False, "code": "host_stopped", "error": "Start Host before checking Worker models."}, status=409)
                return
            config = _config()
            result = compute_handoff.request_worker(config, {"op": "worker.capabilities"}, config_path=CONFIG_PATH)
            self._send_json({**result, "worker_fingerprint": config.get("worker_host_fingerprint")},
                            status=200 if result.get("ok") else 409)
            return

        if path == "/api/worker-models":
            if platform.system() != "Linux" or STATE["mode"] != "worker":
                self._send_json({"ok": False, "error": "Local model checks are available on a Linux Worker."}, status=409)
                return
            try:
                from app.magnitude_backend import MagnitudeBackend
                self._send_json({"ok": True, "models": MagnitudeBackend().models()})
            except (OSError, RuntimeError, ValueError) as error:
                self._send_json({"ok": False, "error": f"Magnitude is not available on Worker loopback. Open Magnitude and keep its service running. {error}"}, status=503)
            return

        if path in ("/api/tasks", "/api/processes", "/api/gpu"):
            self._send_json({
                "ok": False, "code": "capability_unavailable",
                "error": "This project operation is not enabled. Approved text generation remains available through the model task tools.",
            }, status=503)
            return

        self._send_json({"error": "Not found"}, status=404)

    def do_POST(self) -> None:
        if not self._trusted_request():
            self._send_json({"ok": False, "error": "Unauthorized local app request"}, status=403)
            return
        path = urllib.parse.urlparse(self.path).path
        try:
            length = int(self.headers.get("Content-Length", "0"))
            credential_routes = {
                "/api/worker-credentials/enroll", "/api/worker-credentials/revoke",
                "/api/worker-credentials/inference",
                "/api/pair/approve", "/api/pair/fetch-host-key", "/api/pair/inspect-host-key",
            }
            setup_routes = {
                "/api/setup/start", "/api/setup/status", "/api/setup/cancel",
                "/api/worker-runtime/install", "/api/worker-runtime/status", "/api/worker-runtime/cancel",
            }
            pair_routes = {"/api/pair/prepare", "/api/pair/request", "/api/pair/review", "/api/pair/verify", "/api/pair/share-start"}
            max_length = 16 * 1024 if path in credential_routes | pair_routes else 65536
            if length < 0 or length > max_length:
                raise ValueError("Request is too large")
            raw = self.rfile.read(length).decode("utf-8", errors="strict") if length else "{}"
            parse_options = {"object_pairs_hook": _unique_request_object} if path in credential_routes | pair_routes | setup_routes else {}
            payload = json.loads(raw or "{}", **parse_options)
            if not isinstance(payload, dict):
                raise ValueError("Request must be a JSON object")
        except (UnicodeDecodeError, ValueError, json.JSONDecodeError) as error:
            self._send_json({"ok": False, "error": str(error)}, status=400)
            return

        if path in ("/api/worker-runtime/install", "/api/worker-runtime/status", "/api/worker-runtime/cancel"):
            try:
                if set(payload) != {"id"} or not isinstance(payload["id"], str):
                    raise ValueError("A runtime operation or review ID is required.")
                if path.endswith("/install"):
                    result = RUNTIME_OPERATIONS.start(payload["id"], STATE["mode"], review_runtime, apply_runtime)
                else:
                    result = RUNTIME_OPERATIONS.status(payload["id"], cancel=path.endswith("/cancel"))
                self._send_json(result)
            except (ValueError, OSError, RuntimeError) as error:
                self._send_json({"error": str(error)}, status=409)
            return

        if path in ("/api/setup/start", "/api/setup/status", "/api/setup/cancel"):
            try:
                if set(payload) != {"id"} or not isinstance(payload["id"], str):
                    raise ValueError("A setup operation or review ID is required.")
                if path == "/api/setup/start":
                    role = STATE["mode"]
                    result = setup_operations.start(payload["id"], role, review_setup,
                                                    lambda plan: apply_setup(role, plan))
                else:
                    result = setup_operations.status(payload["id"], cancel=path.endswith("/cancel"))
                self._send_json(result)
            except (ValueError, OSError, RuntimeError) as error:
                self._send_json({"error": str(error)}, status=409)
            return

        if path == "/api/pair/approve":
            status, response = approve_worker_pairing(payload)
            self._send_json(response, status=status)
            return

        if path == "/api/worker-credentials/enroll":
            status, response = enroll_worker_credential(payload)
            self._send_json(response, status=status)
            return

        if path == "/api/update/install":
            update = getattr(self.server, "desktop_update", None)
            if platform.system() != "Linux" or payload or not update:
                self._send_json({"error": "Check for a Linux update before installing."}, status=409)
                return
            with ROLE_OPERATION_LOCK:
                ok, message = lifecycle.install_desktop_update(update["version"])
            self._send_json({"message": message}, status=200 if ok else 409)
            return

        if path == "/api/worker-credentials/inference":
            status, response = change_inference_access(payload)
            self._send_json(response, status=status)
            return

        if path == "/api/worker-credentials/revoke":
            status, response = revoke_worker_credential(payload)
            self._send_json(response, status=status)
            return

        if path == "/api/pair/review":
            status, response = prepare_worker_pairing_review(payload)
            self._send_json(response, status=status)
            return

        if path == "/api/pair/inspect-host-key":
            if platform.system() != "Linux" or STATE["mode"] != "worker":
                self._send_json({"ok": False, "error": "Host key review is available only in Linux Worker mode."}, status=409)
                return
            if set(payload) != {"public_key"}:
                self._send_json({"ok": False, "error": "Only one Host public key is accepted."}, status=400)
                return
            try:
                _, fingerprint = _normalize_host_public_key(payload.get("public_key"))
            except ValueError as error:
                self._send_json({"ok": False, "error": str(error)}, status=400)
                return
            self._send_json({"ok": True, "fingerprint": fingerprint})
            return

        if path == "/api/pair/fetch-host-key":
            if platform.system() != "Linux" or STATE["mode"] != "worker":
                self._send_json({"ok": False, "error": "Host key transfer is available only in Linux Worker mode."}, status=409)
                return
            if set(payload) != {"host", "port", "code"}:
                self._send_json({"ok": False, "error": "Only Host address, transfer port, and one-time code are accepted."}, status=400)
                return
            try:
                result = fetch_host_key(payload.get("host"), payload.get("port"), payload.get("code"))
            except ValueError as error:
                self._send_json({"ok": False, "error": str(error)}, status=400)
                return
            self._send_json({"ok": True, **result})
            return

        if path == "/api/mode":
            mode = payload.get("mode", "host")
            if mode not in ("host", "worker"):
                self._send_json({"ok": False, "error": "Invalid mode"}, status=400)
                return
            ok, message = apply_mode(mode)
            self._send_json({"ok": ok, "mode": STATE["mode"], "message": message}, status=200 if ok else 409)
            return

        if path == "/api/role/stop":
            ok, message = stop_role()
            self._send_json({"ok": ok, "message": message}, status=200 if ok else 409)
            return

        if path == "/api/connect":
            target = payload.get("target")
            if not isinstance(target, str) or not target.strip():
                self._send_json({"ok": False, "error": "Missing target"}, status=400)
                return
            ok, msg = connect_to_worker(target.strip(), payload.get("ssh_port", 22))
            self._send_json({"ok": ok, "message": msg}, status=200 if ok else 400)
            return

        if path in ("/api/pair/prepare", "/api/pair/request"):
            if STATE["mode"] != "host":
                self._send_json({"ok": False, "error": "Pairing can be prepared only in Host mode."}, status=409)
                return
            if path == "/api/pair/request" and not STATE["running"]:
                self._send_json({"ok": False, "error": "Start Host before sending a pairing request."}, status=409)
                return
            if set(payload) != {"host", "ssh_port", "fingerprint", "confirmed", "worker_platform"}:
                self._send_json({"ok": False, "error": "Only host, ssh_port, fingerprint, Worker platform, and explicit confirmation are accepted."}, status=400)
                return
            with PAIRING_OPERATION_LOCK:
                stop_pairing_review()
                ok, result = pairing.prepare_worker_pairing(
                    payload.get("host"), payload.get("ssh_port"), payload.get("fingerprint"), payload.get("confirmed"),
                    payload.get("worker_platform"),
                    config_path=CONFIG_PATH,
                )
                if not ok and isinstance(result, dict) and result.get("code") == "worker_ssh_unavailable":
                    try:
                        result["host_address"] = get_local_ip((payload["host"], payload["ssh_port"]))
                    except (OSError, ValueError):
                        pass
                if path == "/api/pair/request" and ok:
                    try:
                        with ROLE_OPERATION_LOCK:
                            if STATE["mode"] != "host" or not STATE["running"]:
                                raise ValueError("Start Host before sending a pairing request.")
                            result = {**result, **start_pairing_review(result)}
                    except (OSError, ValueError, worker_credentials.CredentialError) as error:
                        self._send_json({"ok": False, "error": f"Could not send the pairing request: {error}"}, status=409)
                        return
            self._send_json({"ok": ok, **(result if isinstance(result, dict) else {"error": result})},
                            status=200 if ok else 400)
            return

        if path == "/api/pair/share-start":
            status, response = start_host_key_share(payload)
            self._send_json(response, status=status)
            return

        if path == "/api/pair/verify":
            if STATE["mode"] != "host":
                self._send_json({"ok": False, "error": "Pairing can be verified only in Host mode."}, status=409)
                return
            with PAIRING_OPERATION_LOCK:
                review = PAIRING_REVIEW
                if set(payload) != ({"confirmed", "commitment"} if review else {"confirmed"}):
                    self._send_json({"ok": False, "error": "Confirm the current pairing review and Worker approval."}, status=400)
                    return
                if review is not None and (not review.code or payload["commitment"] != review.commitment):
                    self._send_json({"ok": False, "error": "Compare the code for the current pairing request first."}, status=409)
                    return
                ok, message = pairing.verify_worker_pairing(payload.get("confirmed"), config_path=CONFIG_PATH)
                if ok:
                    stop_pairing_review()
                    HOST_KEY_SHARE.stop()
            self._send_json({"ok": ok, "message": message, "error": None if ok else message},
                            status=200 if ok else 409)
            return

        if path == "/api/doctor":
            ok, out = run_cmd([sys.executable, str(ROOT / "doctor.py"), "worker"], timeout=15)
            self._send_json({"ok": ok, "output": out})
            return

        if path == "/api/integrate":
            agent = str(payload.get("agent", "")).strip().lower()
            try:
                ok, msg = integrate_agent(agent)
            except (OSError, ValueError, RuntimeError) as error:
                ok, msg = False, str(error)
            self._send_json({"ok": ok, "message": msg}, status=200 if ok else 400)
            return

        if path == "/api/local-agent":
            if STATE["mode"] != "host" or not _role_is_running("host"):
                self._send_json({"ok": False, "code": "host_stopped", "error": "Start Host before sending or checking a Worker task."}, status=409)
                return
            fingerprint = payload.pop("worker_fingerprint", None)
            config = _config()
            if (not isinstance(fingerprint, str) or not fingerprint.isascii() or
                    not isinstance(config.get("worker_host_fingerprint"), str) or
                    not config["worker_host_fingerprint"].isascii() or not hmac.compare_digest(fingerprint, config["worker_host_fingerprint"])):
                self._send_json({"ok": False, "code": "worker_changed", "error": "The paired Worker changed. Check status and models again."}, status=409)
                return
            if payload.get("op") not in ("task.submit", "task.get", "task.cancel", "task.lookup"):
                self._send_json({"ok": False, "code": "invalid_request", "error": "Choose a Worker task action."}, status=400)
                return
            result = compute_handoff.request_worker(config, {**payload, "worker_fingerprint": fingerprint}, config_path=CONFIG_PATH)
            self._send_json(result, status=200 if result.get("ok") else 409)
            return

        if path == "/api/worker-runtime/open":
            if platform.system() != "Linux" or STATE["mode"] != "worker" or payload:
                self._send_json({"ok": False, "error": "Magnitude setup can only open from the Linux Worker screen."}, status=409)
                return
            magnitude = shutil.which("magnitude")
            if not magnitude:
                for candidate in (
                    pathlib.Path("/usr/lib/magnitude-desktop/resources/magnitude"),
                    pathlib.Path("/usr/bin/magnitude"),
                ):
                    if candidate.is_file() and os.access(candidate, os.X_OK):
                        magnitude = str(candidate)
                        break
            if not magnitude:
                self._send_json({"ok": False, "error": "Install the Magnitude desktop app on this Linux Worker, then reopen Compute Relay."}, status=503)
                return
            try:
                subprocess.Popen([magnitude, "app", "open"], stdin=subprocess.DEVNULL,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                 start_new_session=True)
            except OSError as error:
                self._send_json({"ok": False, "error": f"Could not open Magnitude: {error}"}, status=503)
                return
            self._send_json({"ok": True, "message": "Magnitude opened. Choose a recommended text model, then return and check local models."})
            return

        self._send_json({"error": "Not found"}, status=404)


A2A_METHODS = {
    "SendMessage": "a2a_submit",
    "message/send": "a2a_submit",
    "GetTask": "a2a_get",
    "tasks/get": "a2a_get",
    "ListTasks": "a2a_list",
    "tasks/list": "a2a_list",
    "CancelTask": "a2a_cancel",
    "tasks/cancel": "a2a_cancel",
}
A2A_PORT = int(os.environ.get("COMPUTE_RELAY_A2A_PORT", "8767"))
A2A_RUNNING = {"active": False}
A2A_DEFAULT_LIMITS = {
    "min_available_mib": 1536,
    "min_free_gib": 2.0,
    "max_load_per_cpu": 1.0,
    "min_battery_percent": 30,
}


def _config() -> dict:
    if CONFIG_PATH.exists():
        try:
            data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except (OSError, ValueError):
            pass
    return {}


def a2a_workspace() -> str:
    return _config().get("remote_workdir") or "~/compute-handoff-work"


def a2a_limits() -> dict:
    limits = _config().get("limits")
    return {**A2A_DEFAULT_LIMITS, **(limits if isinstance(limits, dict) else {})}


def run_worker_op(payload: dict, timeout: int = 60) -> dict:
    return {
        "ok": False,
        "code": "capability_unavailable",
        "error": "A2A and loopback task execution are unavailable until scoped Worker brokers are integrated.",
    }


def a2a_token() -> str | None:
    return run_worker_op({"op": "a2a_token"}, timeout=15).get("token")


def a2a_rpc_payload(method: str, params: dict) -> dict | None:
    op = A2A_METHODS.get(method)
    if op is None:
        return None
    params = params if isinstance(params, dict) else {}
    if op == "a2a_submit":
        return {"op": op, "message": params.get("message")}
    if op in ("a2a_get", "a2a_cancel"):
        return {"op": op, "task_id": params.get("id")}
    return {
        "op": op,
        "state": params.get("status"),
        "limit": params.get("pageSize"),
        "context_id": params.get("contextId"),
    }


def a2a_rpc_result(method: str, result: dict):
    if result.get("ok", True) is False:
        error = str(result.get("error") or "request failed")
        code = -32602 if method in ("SendMessage", "message/send") or error == "Task not found" else -32603
        return None, error, code
    if A2A_METHODS.get(method) == "a2a_list":
        tasks = result.get("tasks", [])
        return {"tasks": tasks, "nextPageToken": "", "pageSize": len(tasks), "totalSize": len(tasks)}, None, None
    return result.get("task", result), None, None


class A2AHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        return

    def _send_json(self, data: dict, status: int = 200) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _rpc_error(self, request_id, code: int, message: str, status: int = 200) -> None:
        self._send_json({"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}, status)

    def _authorized(self) -> bool:
        token = a2a_token()
        supplied = self.headers.get("X-Compute-Relay-Token", "")
        if not supplied:
            auth = self.headers.get("Authorization", "")
            if auth.lower().startswith("bearer "):
                supplied = auth[7:].strip()
        return bool(token) and hmac.compare_digest(supplied, token)

    def _card_url(self) -> str:
        host = self.headers.get("Host", "")
        if not re.fullmatch(r"[A-Za-z0-9.:\[\]-]+", host or ""):
            host = f"{get_local_ip()}:{A2A_PORT}"
        return "http://" + host + "/"

    def do_GET(self) -> None:
        self._send_json({
            "ok": False, "code": "capability_unavailable",
            "error": "A2A is unavailable until scoped Worker brokers are integrated.",
        }, status=503)

    def do_POST(self) -> None:
        self._send_json({
            "ok": False, "code": "capability_unavailable",
            "error": "A2A task submission and execution are unavailable until scoped Worker brokers are integrated.",
        }, status=503)


def a2a_run_task(task_id: str) -> None:
    try:
        result = run_worker_op({"op": "a2a_run", "task_id": task_id}, timeout=7500)
        print(f"A2A task {task_id}: {result.get('task', {}).get('status', {}).get('state', 'error')}")
    finally:
        A2A_RUNNING["active"] = False


def a2a_queue_loop() -> None:
    return


def worker_service_main() -> int:
    if platform.system() != "Linux":
        print("Worker mode requires Linux.", file=sys.stderr)
        return 1
    try:
        sandbox_runtime.validate_worker_sandbox()
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"Worker task sandbox is unavailable: {error}", file=sys.stderr)
        return 1
    if not lifecycle.ssh_server_ready(worker_ssh_port()):
        print("SSH service is not reachable on the configured local port.", file=sys.stderr)
        return 1
    active, message = lifecycle.set_worker_service_active(True)
    if not active:
        print(message, file=sys.stderr)
        return 1
    from app.magnitude_backend import MagnitudeBackend
    from app.task_service import TaskService
    from app.task_socket import TaskSocketServer

    task_server = TaskSocketServer(TaskService(model_backend=MagnitudeBackend()))
    stopped = threading.Event()
    for signum in (signal.SIGTERM, signal.SIGINT):
        signal.signal(signum, lambda *_: stopped.set())
    try:
        task_server.start()
        try:
            BEACON.start()
        except (OSError, RuntimeError) as error:
            print(f"Worker discovery beacon could not start: {error}", file=sys.stderr)
            return 1
        ready, message = lifecycle.notify_systemd_ready()
        if not ready:
            print(message, file=sys.stderr)
            return 1
        while not stopped.wait(1):
            if task_server.failed.is_set():
                print("Worker task listener failed.", file=sys.stderr)
                return 1
    finally:
        BEACON.stop()
        task_server.close()
        lifecycle.set_worker_service_active(False)
    return 0


def load_saved_role() -> None:
    global HOST_SESSION
    try:
        config = read_json_object(CONFIG_PATH)
    except (OSError, ValueError) as error:
        STATE["issue"] = f"Configuration needs attention: {error}"
        config = {}
    mode = config.get("selected_role")
    if mode in ("host", "worker"):
        STATE["mode"] = mode
    if STATE["mode"] == "worker" and platform.system() != "Linux":
        STATE.update(mode="host", running=False,
                     issue="Saved Worker mode is unavailable on this platform. Use a Linux Worker.")
        return
    if STATE["mode"] == "worker":
        STATE["running"] = lifecycle.worker_is_running()
    elif config.get("role_running") is True:
        try:
            HOST_SESSION = host_session.acquire(CONFIG_PATH)
            SCANNER.start()
            STATE["running"] = SCANNER.is_running()
        except OSError as error:
            host_session.release(HOST_SESSION)
            HOST_SESSION = None
            STATE.update(running=False, issue=f"Host could not start: {error}")


def integrate_agent(agent: str) -> tuple[bool, str]:
    """Install the Compute Handoff skill and register the compute_relay MCP server."""
    handoff_script = str(ROOT / "compute_handoff.py")
    mcp_args = ["-B", handoff_script, "--config", str(CONFIG_PATH), "mcp"]
    skill_src = ROOT / "skills" / "compute-handoff" / "SKILL.md"
    home = pathlib.Path.home()

    def _verify_mcp_server() -> tuple[bool, str]:
        client = {"name": "Compute Relay setup", "version": "1.0.0"}
        request_meta = {
            "io.modelcontextprotocol/protocolVersion": "2026-07-28",
            "io.modelcontextprotocol/clientInfo": client,
            "io.modelcontextprotocol/clientCapabilities": {},
        }
        def _read_response(process: subprocess.Popen, expected_id: int) -> dict:
            deadline = time.monotonic() + 12
            while time.monotonic() < deadline:
                readable, _, _ = select.select([process.stdout], [], [], max(0, deadline - time.monotonic()))
                if not readable:
                    raise TimeoutError("MCP server did not respond in time")
                line = process.stdout.readline()
                if not line:
                    raise ValueError("MCP server closed its output stream")
                try:
                    response = json.loads(line)
                except json.JSONDecodeError as error:
                    raise ValueError("MCP server printed output that is not valid JSON-RPC") from error
                if isinstance(response, dict) and response.get("id") == expected_id:
                    return response
            raise TimeoutError("MCP server did not respond in time")

        process = None
        try:
            process = subprocess.Popen(
                [sys.executable, *mcp_args],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, bufsize=1,
            )
            process.stdin.write(json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
                "protocolVersion": "2026-07-28", "capabilities": {}, "clientInfo": client,
            }}) + "\n")
            process.stdin.flush()
            init_response = _read_response(process, 1)
            process.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n")
            process.stdin.write(json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {"_meta": request_meta}}) + "\n")
            process.stdin.flush()
            list_response = _read_response(process, 2)
            process.stdin.close()
            process.wait(timeout=5)
            stderr = process.stderr.read()
        except (OSError, ValueError, TimeoutError, subprocess.SubprocessError) as error:
            detail = ""
            if process is not None:
                try:
                    if process.stdin and not process.stdin.closed:
                        process.stdin.close()
                    process.wait(timeout=1)
                    detail = process.stderr.read().strip()[-1000:]
                except (OSError, subprocess.SubprocessError):
                    process.kill()
                    process.wait()
                for stream in (process.stdout, process.stderr):
                    if stream and not stream.closed:
                        stream.close()
            return False, f"MCP server check failed: {error}" + (f" ({detail})" if detail else "")
        finally:
            if process is not None:
                for stream in (process.stdin, process.stdout, process.stderr):
                    if stream and not stream.closed:
                        stream.close()
        initialized = init_response.get("result", {})
        listed = list_response.get("result", {})
        if not isinstance(initialized, dict) or not isinstance(listed, dict):
            return False, "MCP server returned an invalid initialization or tool-list response."
        tools = listed.get("tools") if isinstance(listed, dict) else None
        server_info = initialized.get("serverInfo")
        if process.returncode or "error" in init_response or "error" in list_response:
            detail = stderr.strip()[-1000:]
            return False, "MCP server returned an error during setup." + (f" {detail}" if detail else "")
        if (initialized.get("protocolVersion") != "2026-07-28" or
                not isinstance(server_info, dict) or server_info.get("name") != "compute-relay" or
                not isinstance(tools, list) or not tools or
                listed.get("resultType") != "complete" or
                not isinstance(listed.get("ttlMs"), (int, float)) or
                listed.get("cacheScope") not in ("public", "private")):
            return False, "MCP server did not complete initialization and return a valid tool list."
        return True, f"Local MCP bridge verified ({len(tools)} available)."

    if agent not in ("antigravity", "codex", "claude", "vscode", "opencode"):
        return False, f"Unknown agent: {agent}"
    verified, verification_message = _verify_mcp_server()
    if not verified:
        return False, verification_message

    def _copy_skill(dest_dir: pathlib.Path) -> str:
        if not skill_src.exists():
            raise ValueError("The packaged Compute Handoff skill is missing. Repair Compute Relay.")
        if dest_dir.is_symlink():
            dest_dir = _resolve_user_symlink(dest_dir, directory=True)
        dest_dir.mkdir(parents=True, exist_ok=True)
        target = dest_dir / "SKILL.md"
        if target.is_symlink():
            raise ValueError(f"Refusing to replace symlinked skill file: {target}")
        source = skill_src.read_text(encoding="utf-8")
        if target.exists() and target.read_text(encoding="utf-8") != source:
            backup = target.with_name(target.name + ".backup-" + time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()))
            suffix = 1
            while backup.exists():
                backup = target.with_name(target.name + f".backup-{suffix}")
                suffix += 1
            shutil.copy2(target, backup)
        atomic_write_text(target, source)
        return f"skill -> {target}"

    def _resolve_user_symlink(path: pathlib.Path, *, directory: bool) -> pathlib.Path:
        target = path.resolve(strict=True)
        try:
            target.relative_to(home.resolve())
        except ValueError as error:
            raise ValueError(f"Refusing to follow a link outside the user home: {path}") from error
        info = target.stat()
        if info.st_uid != os.getuid() or not (target.is_dir() if directory else target.is_file()):
            raise ValueError(f"Refusing to follow an unsafe user configuration link: {path}")
        return target

    def _update_json(cfg_path: pathlib.Path, key: str, entry: dict) -> str:
        with config_lock(cfg_path):
            data = read_json_object(cfg_path)
            section = data.setdefault(key, {})
            if not isinstance(section, dict):
                raise ValueError(f"{key} must be a JSON object in {cfg_path}")
            previous = section.get("compute_relay", {})
            if not isinstance(previous, dict):
                raise ValueError(f"compute_relay entry must be an object in {cfg_path}")
            if "compute_relay" in section:
                _check_owned_entry(previous)
            section["compute_relay"] = {**previous, **entry}
            atomic_write_json(cfg_path, data)
        return f"mcp -> {cfg_path}"

    def _update_opencode(cfg_path: pathlib.Path) -> str:
        with config_lock(cfg_path):
            data = read_json_object(cfg_path)
            mcp = data.setdefault("mcp", {})
            if not isinstance(mcp, dict):
                raise ValueError(f"mcp must be a JSON object in {cfg_path}")
            servers = mcp.setdefault("servers", {})
            if not isinstance(servers, dict):
                raise ValueError(f"mcp.servers must be a JSON object in {cfg_path}")
            if "compute_relay" in mcp and "compute_relay" in servers:
                raise ValueError("Duplicate compute_relay entries. Review the OpenCode configuration first.")
            if "compute_relay" in mcp:
                servers["compute_relay"] = mcp.pop("compute_relay")
            previous = servers.get("compute_relay", {})
            if not isinstance(previous, dict):
                raise ValueError(f"compute_relay entry must be an object in {cfg_path}")
            if "compute_relay" in servers:
                _check_owned_entry(previous)
            entry = {**previous, "type": "local", "command": [sys.executable, *mcp_args], "disabled": False}
            entry.pop("enabled", None)
            servers["compute_relay"] = entry
            atomic_write_json(cfg_path, data)
        return f"mcp -> {cfg_path}"

    def _check_owned_entry(previous: dict) -> None:
        command = previous.get("command")
        arguments = previous.get("args", [])
        if isinstance(command, list):
            command, arguments = (command[0], command[1:]) if command else (None, [])
        if ("url" in previous or previous.get("type") == "remote" or
                not isinstance(command, str) or not command or not isinstance(arguments, list) or
                not any(isinstance(arg, str) and pathlib.Path(arg).name == "compute_handoff.py"
                        for arg in arguments) or "mcp" not in arguments):
            raise ValueError("An existing compute_relay entry belongs to another configuration. Review it before connecting.")

    def _update_codex_toml(cfg_path: pathlib.Path, command: str, arguments: list[str]) -> None:
        try:
            import tomllib
        except ImportError as error:
            raise RuntimeError("Codex integration requires the app's Python 3.11 or newer runtime.") from error
        with config_lock(cfg_path):
            existing = cfg_path.read_text(encoding="utf-8") if cfg_path.exists() else ""
            parsed = tomllib.loads(existing)
            servers = parsed.get("mcp_servers", {})
            if not isinstance(servers, dict):
                raise ValueError(f"mcp_servers must be a TOML table in {cfg_path}")
            previous = servers.get("compute_relay", {})
            if not isinstance(previous, dict):
                raise ValueError(f"compute_relay must be a TOML table in {cfg_path}")
            if "compute_relay" in servers:
                _check_owned_entry(previous)

            lines = existing.splitlines()
            section = re.compile(r'^\s*\[mcp_servers\.(?:"compute_relay"|compute_relay)\]\s*(?:#.*)?$')
            start = next((i for i, line in enumerate(lines) if section.fullmatch(line)), None)
            values = [f"command = {json.dumps(command)}", f"args = {json.dumps(arguments)}"]

            def assignment_end(index: int, limit: int) -> int:
                depth = 0
                quote = None
                escaped = False
                for current in range(index, limit):
                    line = lines[current]
                    if '"""' in line or "'''" in line:
                        raise ValueError(f"The existing Compute Relay TOML entry uses an unsupported multiline string: {cfg_path}")
                    value = line.partition("=")[2] if current == index else line
                    for character in value:
                        if quote:
                            if escaped:
                                escaped = False
                            elif character == "\\" and quote == '"':
                                escaped = True
                            elif character == quote:
                                quote = None
                            continue
                        if character == "#":
                            break
                        if character in ('"', "'"):
                            quote = character
                        elif character == "[":
                            depth += 1
                        elif character == "]":
                            depth -= 1
                    if depth <= 0 and quote is None:
                        return current + 1
                raise ValueError(f"The existing Compute Relay TOML entry is incomplete: {cfg_path}")

            if start is None:
                if previous:
                    raise ValueError(f"compute_relay is configured in an unsupported TOML form: {cfg_path}")
                block = "\n[mcp_servers.compute_relay]\n" + "\n".join(values) + "\n"
                candidate = existing.rstrip() + block
                tomllib.loads(candidate)
                atomic_write_text(cfg_path, candidate)
                return

            end = next((i for i in range(start + 1, len(lines)) if re.match(r"^\s*\[", lines[i])), len(lines))
            remove = set()
            index = start + 1
            while index < end:
                if re.match(r"^\s*(?:command|args)\s*=", lines[index]):
                    assignment_stop = assignment_end(index, end)
                    remove.update(range(index, assignment_stop))
                    index = assignment_stop
                else:
                    index += 1
            body = [line for index, line in enumerate(lines[start + 1:end], start + 1) if index not in remove]
            lines[start + 1:end] = values + body
            candidate = "\n".join(lines).rstrip() + "\n"
            tomllib.loads(candidate)
            atomic_write_text(cfg_path, candidate)

    if agent == "antigravity":
        antigravity_config = AGY_MCP_PATH
        if antigravity_config.is_symlink():
            antigravity_config = _resolve_user_symlink(antigravity_config, directory=False)
        s_msg = _copy_skill(home / ".gemini" / "config" / "skills" / "compute-handoff")
        m_msg = _update_json(
            antigravity_config,
            "mcpServers",
            {"command": sys.executable, "args": mcp_args},
        )
        return True, f"Antigravity configured ({s_msg}; {m_msg}; {verification_message})"

    if agent == "codex":
        s_msg = _copy_skill(home / ".codex" / "skills" / "compute-handoff")
        codex_cfg = home / ".codex" / "config.toml"
        _update_codex_toml(codex_cfg, sys.executable, mcp_args)
        return True, f"Codex configured ({s_msg}; mcp -> {codex_cfg}; {verification_message})"

    if agent == "claude":
        s_msg = _copy_skill(home / ".claude" / "skills" / "compute-handoff")
        m_msg = _update_json(
            home / ".claude.json",
            "mcpServers",
            {"command": sys.executable, "args": mcp_args},
        )
        return True, f"Claude configured ({s_msg}; {m_msg}; {verification_message})"

    if agent == "vscode":
        copilot_home = pathlib.Path(os.environ.get("COPILOT_HOME") or home / ".copilot").expanduser()
        copilot_mcp = copilot_home / "mcp-config.json"
        s_msg = _copy_skill(copilot_home / "skills" / "compute-handoff")
        m_msg = _update_json(
            copilot_mcp,
            "mcpServers",
            {"type": "stdio", "command": sys.executable, "args": mcp_args},
        )
        return True, f"VS Code Copilot configured ({s_msg}; {m_msg}; {verification_message})"

    if agent == "opencode":
        m_msg = _update_opencode(home / ".config" / "opencode" / "opencode.json")
        s_msg = _copy_skill(home / ".config" / "opencode" / "skills" / "compute-handoff")
        return True, f"OpenCode configured ({s_msg}; {m_msg}; {verification_message})"

    return False, f"Unknown agent: {agent}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Compute Relay Host/Worker App")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--mode", choices=["host", "worker"])
    parser.add_argument("--worker-service", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    os.environ.setdefault("COMPUTE_RELAY_SESSION_TOKEN", secrets.token_hex(32))

    if args.worker_service:
        return worker_service_main()
    parent_pid = None
    parent_pid_value = os.environ.get("COMPUTE_RELAY_PARENT_PID")
    if parent_pid_value is not None:
        try:
            parent_pid = int(parent_pid_value)
        except ValueError:
            print("The desktop app process identity is invalid.", file=sys.stderr)
            return 2
        if parent_pid <= 1 or os.getppid() != parent_pid:
            print("The desktop app closed before its local service was ready.", file=sys.stderr)
            return 2
    load_saved_role()
    if args.mode:
        ok, message = apply_mode(args.mode)
        if not ok:
            print(message, file=sys.stderr)
            return 2
    server = http.server.ThreadingHTTPServer((args.host, args.port), Handler)
    url = f"http://{args.host}:{args.port}"
    if args.port == 0:
        url = f"http://{args.host}:{server.server_port}"
        print(f"COMPUTE_RELAY_READY={json.dumps({'port': server.server_port})}", flush=True)
    else:
        print(f"Compute Relay App ({args.mode} mode) running at {url}")
    if not args.no_browser:
        webbrowser.open(url)
    def request_shutdown(_signum, _frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, request_shutdown)
    parent_watch_stop = threading.Event()
    parent_watch = None
    if parent_pid is not None:
        parent_watch = threading.Thread(
            target=watch_desktop_parent, args=(parent_pid, parent_watch_stop),
            daemon=True, name="desktop-parent-watch",
        )
    try:
        if parent_watch is not None:
            parent_watch.start()
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Compute Relay App.")
    finally:
        parent_watch_stop.set()
        if parent_watch is not None:
            parent_watch.join(timeout=1)
        host_session.release(HOST_SESSION)
        BEACON.stop()
        SCANNER.stop()
        stop_pairing_review()
        HOST_KEY_SHARE.stop()
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
