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
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.parse
import uuid
import webbrowser

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.discovery import HostScanner, WorkerBeacon, get_local_ip, get_ssh_fingerprint, worker_ssh_port
from app.config_io import atomic_write_json, atomic_write_text, config_lock, read_json_object
from app import lifecycle
from app import pairing
from app import worker_credentials

CONFIG_PATH = pathlib.Path.home() / ".config" / "compute-handoff" / "config.json"
AGY_MCP_PATH = pathlib.Path.home() / ".gemini" / "config" / "mcp_config.json"
WORKER_CREDENTIALS_KEY = "relay_worker_credentials"
WORKER_CREDENTIAL_FIELDS = {"credential_id", "host_id", "fingerprint", "grants"}
WORKER_CREDENTIAL_FINGERPRINT_RE = re.compile(r"^SHA256:[A-Za-z0-9+/]{43}$")

STATE = {
    "mode": "host" if platform.system() == "Darwin" else "worker",
    "running": False,
    "issue": "",
}
BEACON = WorkerBeacon()
SCANNER = HostScanner()
GPU_CACHE: dict = {"at": 0.0, "body": None}
WORKER_CREDENTIAL_OPERATION_LOCK = threading.Lock()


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
<title>Compute Relay App</title>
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
  .manual-target { display:grid; grid-template-columns:minmax(0,1fr) 120px auto; gap:10px; align-items:end; margin-top:18px; padding-top:16px; border-top:1px solid var(--border); }
  .manual-target label { margin-top:0; }
  .manual-target .target-field { min-width:0; }
  .manual-note { grid-column:1/-1; margin:0; }
  .pair-form { display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1fr) auto; gap:10px; align-items:end; margin-top:16px; padding-top:16px; border-top:1px solid var(--border); }
  .pair-form label { margin-top:0; }
  .pair-form .pair-confirm { grid-column:1/-1; margin:2px 0; font-weight:450; }
  .pair-form .pair-note { grid-column:1/-1; margin:0; }
  @media (max-width: 700px) { body { padding:18px 16px; } .role-card { align-items:flex-start; flex-direction:column; } .role-actions { width:100%; justify-content:space-between; } .worker-item { align-items:flex-start; flex-direction:column; } }
  @media (max-width: 560px) { .manual-target, .pair-form { grid-template-columns:1fr; } .manual-note, .pair-form .pair-note, .pair-form .pair-confirm { grid-column:auto; } }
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

  <section class="card role-card" aria-labelledby="roleHeading">
    <div>
      <div class="eyebrow">This computer</div>
      <h2 id="roleHeading">Choose a role</h2>
      <p class="role-copy muted" id="roleDescription">Pick how this computer will take part in your work.</p>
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
      <li>Start Worker on the computer that will run your project.</li>
      <li>Choose its LAN address, or enter its address over your VPN.</li>
      <li>Verify SSH and the selected agent before sending work.</li>
    </ol>
  </section>

  <div id="hostView" style="display:none;">
    <div class="card">
      <h2 id="workersTitle">Worker connection</h2>
      <div id="activeWorker" class="muted"></div>
      <button type="button" id="changeWorkerButton" onclick="showWorkerPicker()" hidden>Change worker</button>
      <div id="workerPicker" hidden>
      <p class="muted">This app keeps one active Worker connection. Choose a computer on this LAN or enter its address over your existing VPN.</p>
      <div id="workersList" class="muted">Scanning local network...</div>
      <div class="manual-target" role="group" aria-label="Use an existing SSH connection">
        <div class="target-field"><label for="manualTarget">Worker address</label><input id="manualTarget" name="manualTarget" autocomplete="off" spellcheck="false" placeholder="user@192.168.1.24" /></div>
        <div><label for="manualPort">SSH port</label><input id="manualPort" name="manualPort" type="number" min="1" max="65535" value="22" /></div>
        <button type="button" class="primary" onclick="saveManualTarget()">Use existing SSH access</button>
        <p class="manual-note muted">This saves a target for an SSH connection already authorized on this computer. Discovery alone never approves or pairs a device.</p>
      </div>
      <div class="pair-form" role="group" aria-label="Pair a Worker with a managed SSH key">
        <div><label for="pairFingerprint">Worker SSH fingerprint</label><input id="pairFingerprint" autocomplete="off" spellcheck="false" placeholder="SHA256:…" aria-describedby="pairFingerprintHelp" /></div>
        <div><label for="pairPassword">Worker account password <span class="muted">(only if asked)</span></label><input id="pairPassword" type="password" autocomplete="current-password" /></div>
        <button type="button" class="primary" id="pairButton" onclick="pairWorker()">Pair Worker</button>
        <label class="pair-confirm"><input type="checkbox" id="pairConfirmation" />I compared this fingerprint with the Worker screen.</label>
        <p class="pair-note muted" id="pairFingerprintHelp">Pairing adds a Relay-labeled SSH key to the Worker account. Its displayed fingerprint must match before the key is installed. If needed, the account password is used only for initial authorization and is not saved.</p>
      </div>
      </div>
    </div>
    <div class="grid">
      <div class="card">
        <h2>Host &amp; Worker Status</h2>
        <pre id="hostStatus">Loading...</pre>
      </div>
      <div class="card">
        <details id="processDetails">
          <summary><strong>Active Worker Tasks &amp; Processes</strong></summary>
          <div id="taskOut" class="process-list muted">Open to load delegated tasks.</div>
          <div id="procOut" class="process-list muted"></div>
        </details>
      </div>
    </div>
    <div class="card">
      <h2>Worker GPUs</h2>
      <div id="gpuOut" class="muted">Loading...</div>
    </div>
    <div class="card">
      <h2>AI Agent Integrations</h2>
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
    <div class="card">
      <h2>Worker Local Model Agent</h2>
      <div class="muted">Worker model commits completed changes on a new branch. Relay fetches that branch into a separate worktree beside your host checkout.</div>
      <label for="agentProject">Project path on worker</label>
      <input id="agentProject" placeholder="~/compute-handoff-work/PROJECT" />
      <label for="agentLocalProject">Matching Git checkout on this host</label>
      <input id="agentLocalProject" placeholder="/Users/you/Developer/PROJECT" />
      <label for="agentTask">Task name</label>
      <input id="agentTask" placeholder="fix-tests" />
      <label for="agentModel">Model</label>
      <select id="agentModel"><option value="">Loading worker models...</option></select>
      <label for="agentPrompt">Prompt</label>
      <textarea id="agentPrompt" placeholder="Describe the change and which tests to run."></textarea>
      <div style="display:flex;gap:8px;margin-top:10px;">
        <button class="primary" onclick="runLocalAgent()">Run on worker</button>
        <button onclick="loadModels(true)">Refresh models</button>
      </div>
      <pre id="agentOut" style="margin-top:10px;">Pick a model and describe a task.</pre>
    </div>
  </div>

  <div id="workerView" style="display:none;">
    <div class="card">
      <h2>Worker readiness</h2>
      <p class="muted">Start Worker to make this computer available in the background. Relay uses the SSH service and settings already on this computer.</p>
      <div id="sshReadiness" class="status" role="status" aria-live="polite"><span class="status-dot" aria-hidden="true"></span><span>Checking SSH service…</span></div>
      <pre id="workerInfo">Loading...</pre>
      <p class="setup-note">If Remote Login is off on macOS, Start Worker opens Sharing settings so you can enable it. On Linux, the graphical authorization dialog handles required packages and service setup.</p>
    </div>
    <section class="card" id="workerCredentialsCard" aria-labelledby="workerCredentialsTitle" hidden>
      <h2 id="workerCredentialsTitle">Approve a Host credential</h2>
      <p class="muted">Paste the Host’s <code>ssh-ed25519</code> public key. Approval opens the Linux authorization dialog and grants only <code>worker.status</code>. The public key is sent to the fixed local helper; it is not saved in owner settings.</p>
      <label for="hostPublicKey">Host public key</label>
      <textarea id="hostPublicKey" rows="3" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="ssh-ed25519 AAAA… host-label"></textarea>
      <label class="credential-confirm"><input type="checkbox" id="hostKeyConfirmation" />I checked this Host’s identity and approve this key for this Worker.</label>
      <button type="button" class="primary" id="approveHostKeyButton" onclick="enrollWorkerCredential()">Approve Host key</button>
      <pre id="workerCredentialStatus" role="status" aria-live="polite" style="margin-top:10px;">No Host key has been approved.</pre>
      <h3>Approved Hosts</h3>
      <div class="muted">Revoke any Host credential from this Worker.</div>
      <div id="workerCredentialsList" aria-live="polite">Loading approved Hosts…</div>
      <p class="muted" style="margin-top:12px;">The current Host connection route remains unrestricted and does not use these credential IDs. This approval is not yet the secure Host transport.</p>
    </section>
  </div>
</div>

<script>
const sessionToken = '{{SESSION_TOKEN}}';
async function api(path, opts) {
  const method = opts?.method || 'GET';
  const response = await window.computeRelay.request(path, {
    method,
    body: opts?.body ?? (method === 'POST' ? '{}' : null),
  });
  if (!response.ok) {
    const body = response.body || {};
    throw new Error(body.error || body.message || `Request failed (${response.status})`);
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
    detail.textContent = `Fingerprint: ${credential.fingerprint}\nCredential ID: ${credential.credential_id}\nHost ID: ${credential.host_id}\nGrants: ${credential.grants.join(', ')}`;
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = 'Revoke';
    button.addEventListener('click', () => revokeWorkerCredential(credential.credential_id, button));
    row.append(detail, button);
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
async function enrollWorkerCredential() {
  const keyField = document.getElementById('hostPublicKey');
  const confirmation = document.getElementById('hostKeyConfirmation');
  const button = document.getElementById('approveHostKeyButton');
  const status = document.getElementById('workerCredentialStatus');
  if (!confirmation.checked) {
    status.textContent = 'Check the approval box after verifying this Host key.';
    return;
  }
  button.disabled = true;
  status.textContent = 'Requesting Linux authorization and adding this Host key…';
  try {
    const response = await api('/api/worker-credentials/enroll', {
      method: 'POST', body: JSON.stringify({ public_key: keyField.value, confirmed: true }),
    });
    const credential = response.credential;
    keyField.value = '';
    confirmation.checked = false;
    status.textContent = `Host approved. Fingerprint: ${credential.fingerprint}\nCredential ID: ${credential.credential_id}\nHost ID: ${credential.host_id}\nGrants: ${credential.grants.join(', ')}`;
    await loadWorkerCredentials();
  } catch (error) {
    status.textContent = error.message;
  } finally {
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
async function setMode(mode) {
  try {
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
  const button = document.getElementById('roleAction');
  const issue = document.getElementById('roleIssue');
  button.disabled = true;
  issue.textContent = running ? 'Stopping…' : 'Starting…';
  let resultMessage = '';
  try {
    const result = await api(running ? '/api/role/stop' : '/api/role/start', { method: 'POST' });
    resultMessage = result.message || '';
  } catch (error) {
    resultMessage = error.message;
  } finally {
    button.disabled = false;
    await refresh();
    if (resultMessage) issue.textContent = resultMessage;
  }
}
async function connectWorker(target, sshPort) {
  try {
    const d = await api('/api/connect', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ target, ssh_port: sshPort || 22 })
    });
    await refresh();
    document.getElementById('roleIssue').textContent = d.message || 'Worker connection verified.';
  } catch (error) {
    document.getElementById('roleIssue').textContent = error.message;
  }
}
async function saveManualTarget() {
  const target = document.getElementById('manualTarget').value.trim();
  const port = Number(document.getElementById('manualPort').value);
  await connectWorker(target, port);
}
function preparePair(target, port, fingerprint) {
  document.getElementById('manualTarget').value = target;
  document.getElementById('manualPort').value = String(port);
  document.getElementById('pairFingerprint').value = /^SHA256:[A-Za-z0-9+/]{20,50}$/.test(fingerprint) ? fingerprint : '';
  document.getElementById('pairConfirmation').checked = false;
  document.getElementById('pairPassword').value = '';
  document.getElementById('pairFingerprint').focus();
}
async function pairWorker() {
  const button = document.getElementById('pairButton');
  const password = document.getElementById('pairPassword');
  const issue = document.getElementById('roleIssue');
  button.disabled = true;
  issue.textContent = 'Verifying the Worker fingerprint and pairing…';
  try {
    const result = await api('/api/pair', {
      method: 'POST',
      body: JSON.stringify({
        target: document.getElementById('manualTarget').value.trim(),
        ssh_port: Number(document.getElementById('manualPort').value),
        fingerprint: document.getElementById('pairFingerprint').value.trim(),
        confirmed: document.getElementById('pairConfirmation').checked,
        password: password.value,
      })
    });
    await refresh();
    issue.textContent = result.message || 'Worker paired.';
  } catch (error) {
    issue.textContent = error.message;
  } finally {
    password.value = '';
    document.getElementById('pairConfirmation').checked = false;
    button.disabled = false;
  }
}
function appendWorkerCard(container, { hostname, subtitle, fingerprint, onPair, onExisting }) {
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
  if (onPair || onExisting) {
    const actions = document.createElement('div');
    actions.style.display = 'flex';
    actions.style.flexWrap = 'wrap';
    actions.style.gap = '8px';
    if (onPair) {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'primary';
      button.textContent = 'Pair Worker';
      button.addEventListener('click', onPair);
      actions.append(button);
    }
    if (onExisting) {
    const button = document.createElement('button');
    button.type = 'button';
      button.textContent = 'Use existing SSH access';
      button.addEventListener('click', onExisting);
      actions.append(button);
    }
    card.append(actions);
  }
  container.append(card);
}
function renderWorkerList(container, workers) {
  container.replaceChildren();
  if (!workers.length) {
    const empty = document.createElement('p');
    empty.className = 'muted';
    empty.textContent = 'No workers are broadcasting yet. Start Worker on the other macOS or Linux computer, or enter its address over your VPN.';
    container.append(empty);
    return;
  }
  for (const worker of workers) {
    if (typeof worker.target !== 'string' || typeof worker.hostname !== 'string') continue;
    const port = Number.isInteger(worker.ssh_port) && worker.ssh_port >= 1 && worker.ssh_port <= 65535 ? worker.ssh_port : 22;
    appendWorkerCard(container, {
      hostname: worker.hostname,
      subtitle: `${String(worker.platform || 'Linux')} · ${worker.target} · SSH ${port}`,
      fingerprint: String(worker.fingerprint || 'unknown'),
      onPair: () => preparePair(worker.target, port, String(worker.fingerprint || '')),
      onExisting: () => connectWorker(worker.target, port),
    });
  }
}
function showWorkerPicker() {
  document.getElementById('workerPicker').hidden = false;
  document.getElementById('changeWorkerButton').hidden = true;
}
function renderActiveWorker(host, target, connected) {
  document.getElementById('activeWorker').textContent = `${host || (target ? 'Saved Worker' : 'No Worker connected')} · ${target || 'Choose a Worker to connect'}`;
  document.getElementById('changeWorkerButton').hidden = !connected;
  document.getElementById('workerPicker').hidden = connected;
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
    el.textContent = d.message + (d.ok ? ' Restart this client to load the tools.' : '');
  } catch (error) {
    el.textContent = 'Could not configure ' + agent + ': ' + error.message;
  } finally {
    buttons.forEach(item => { item.disabled = false; });
  }
}
let modelsLoaded = false;
async function loadModels(force) {
  if (modelsLoaded && !force) return;
  const out = document.getElementById('agentOut');
  const select = document.getElementById('agentModel');
  if (force) out.textContent = 'Loading worker models...';
  const d = await api('/api/local-models');
  let models = [];
  if (d.ok) {
    try { models = (JSON.parse(d.output).models || []); } catch (_) {}
  }
  select.innerHTML = models.length
    ? models.map(m => `<option value="${esc(m)}">${esc(m)}</option>`).join('')
    : '<option value="">No models installed</option>';
  modelsLoaded = true;
  if (force) out.textContent = models.length
    ? 'Installed on worker: ' + models.join(', ')
    : ('Could not load worker models: ' + (d.error || d.output || 'unknown error'));
}
async function runLocalAgent() {
  const out = document.getElementById('agentOut');
  const body = {
    project_path: document.getElementById('agentProject').value.trim(),
    local_project_path: document.getElementById('agentLocalProject').value.trim(),
    task_name: document.getElementById('agentTask').value.trim(),
    model: document.getElementById('agentModel').value,
    prompt: document.getElementById('agentPrompt').value
  };
  if (!body.project_path || !body.task_name || !body.prompt) {
    out.textContent = 'Project path, task name, and prompt are required.';
    return;
  }
  out.textContent = 'Running on the worker... this can take several minutes.';
  try {
    const d = await api('/api/local-agent', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body)
    });
    out.textContent = d.output || d.error || 'No output.';
  } catch (error) {
    out.textContent = 'The worker task could not start: ' + error.message;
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
    document.getElementById('meta').textContent = 'Local app service needs attention';
    document.getElementById('roleIssue').textContent = error.message;
    return;
  }
  const appVersion = s.app_version ? ` • v${s.app_version}` : '';
  document.getElementById('meta').textContent = `${s.hostname} • ${s.os}${appVersion} • IP ${s.ip}`;
  document.getElementById('btnHost').setAttribute('aria-pressed', s.mode === 'host' ? 'true' : 'false');
  document.getElementById('btnWorker').setAttribute('aria-pressed', s.mode === 'worker' ? 'true' : 'false');
  const roleName = s.mode === 'host' ? 'Host' : 'Worker';
  document.getElementById('roleHeading').textContent = roleName;
  document.getElementById('roleDescription').textContent = s.mode === 'host'
    ? 'Connect to another computer and send work to its available resources.'
    : 'Make this computer available to a Host over your LAN or existing VPN.';
  const setupGuide = document.getElementById('setupGuide');
  document.getElementById('setupTitle').textContent = s.mode === 'host' ? 'Connect your computers' : 'Make this computer available';
  document.getElementById('setupIntro').textContent = s.mode === 'host'
    ? 'Start Worker on the other computer, then choose it here. Relay verifies the SSH connection before work begins.'
    : 'Relay prepares the existing SSH service and keeps its Worker service available after the app window closes.';
  document.getElementById('setupSteps').innerHTML = s.mode === 'host'
    ? '<li>Start Worker on the computer that will run your project.</li><li>Select it on this LAN, or enter its address over your VPN.</li><li>Verify SSH and the selected agent before sending work.</li>'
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
    const [st, w] = await Promise.all([api('/api/status'), api('/api/workers')]);
    const connected = st.ok;
    setupGuide.hidden = connected;
    if (!connected) {
      document.getElementById('setupTitle').textContent = s.configured_target ? 'Worker connection check' : 'Connect your computers';
      document.getElementById('setupIntro').textContent = s.configured_target
        ? 'Relay could not reach the saved Worker. Check its address, SSH service, and current OpenSSH access.'
        : 'Start Worker on the other computer, then select it here or enter its address over your existing VPN.';
    }
    document.getElementById('hostStatus').textContent = st.output || 'Not connected';
    const el = document.getElementById('workersList');
    const target = (s.configured_target || '').trim();
    if (connected) {
      const host = (st.output.match(/^Worker:\\s*(.+)$/m) || [,'Unknown worker'])[1].trim();
      renderActiveWorker(host, target, true);
    } else {
      renderActiveWorker('', target, false);
      renderWorkerList(el, Array.isArray(w.workers) ? w.workers : []);
    }
    refreshGpu();
    if (connected) loadModels(false);
  } else {
    setupGuide.hidden = Boolean(s.role_running);
    document.getElementById('workerInfo').textContent =
      `Beacon: ${s.beacon_running ? 'Broadcasting on LAN (UDP 45454)' : 'Stopped'}\n` +
      `Target: ${s.user}@${s.ip}:${s.ssh_port}\n` +
      `SSH Fingerprint: ${s.fingerprint}`;
    const credentialCard = document.getElementById('workerCredentialsCard');
    credentialCard.hidden = s.mode !== 'worker' || s.credential_enrollment_supported !== true;
    if (!credentialCard.hidden) loadWorkerCredentials();
  }
  } finally {
    refreshing = false;
  }
}
document.getElementById('processDetails').addEventListener('toggle', event => {
  if (event.currentTarget.open) loadWorkerActivity();
});
refresh();
setInterval(refresh, 3000);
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


def parse_process_lines(text: str) -> list[dict[str, str]]:
    processes = []
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line or line.lower().startswith("pid "):
            continue
        parts = line.split(None, 5)
        if len(parts) < 6:
            continue
        pid, cpu, mem, etime, stat, args = parts
        processes.append({"pid": pid, "cpu": cpu, "mem": mem, "etime": etime, "stat": stat, "args": args})
    return processes


def process_snapshot() -> dict:
    if STATE["mode"] == "host":
        cmd = [sys.executable, str(ROOT / "compute_handoff.py"), "exec",
               "ps -eo pid=,pcpu=,pmem=,etime=,stat=,args= --sort=-pcpu | head -n 15"]
    elif platform.system() == "Darwin":
        cmd = ["ps", "-axo", "pid=,pcpu=,pmem=,etime=,stat=,args="]
    else:
        cmd = ["bash", "-lc", "ps -eo pid=,pcpu=,pmem=,etime=,stat=,args= --sort=-pcpu | head -n 15"]
    ok, out = run_cmd(cmd, timeout=12)
    procs = parse_process_lines(out) if ok else []
    if ok and platform.system() == "Darwin" and STATE["mode"] == "worker":
        procs = sorted(procs, key=lambda p: float(p.get("cpu", "0") or 0), reverse=True)[:15]
    return {"ok": ok, "processes": procs, "output": out}


def active_worker_tasks() -> dict:
    try:
        with config_lock(CONFIG_PATH):
            config = read_json_object(CONFIG_PATH)
        target = config.get("ssh_host") or config.get("target")
        if not target:
            return {"ok": True, "tasks": []}
        from compute_handoff import request_worker
        result = request_worker({
            **config,
            "ssh_host": target,
            "remote_workdir": config.get("remote_workdir") or "~/compute-handoff-work",
        }, {"op": "a2a_list", "state": "TASK_STATE_WORKING", "assigned_to": "worker", "limit": 20})
        if result.get("ok") is not True:
            return {"ok": False, "error": str(result.get("error") or "Worker task list is unavailable."), "tasks": []}
        tasks = []
        for task in result.get("tasks", []) if isinstance(result.get("tasks", []), list) else []:
            if not isinstance(task, dict):
                continue
            metadata = task.get("metadata") if isinstance(task.get("metadata"), dict) else {}
            status = task.get("status") if isinstance(task.get("status"), dict) else {}
            tasks.append({
                "title": str(metadata.get("task_name") or metadata.get("project_path") or "Delegated task")[:100],
                "project": str(metadata.get("project_path") or "")[:200],
                "description": str(metadata.get("goal") or metadata.get("prompt") or "")[:600],
                "state": str(status.get("state", "")).replace("TASK_STATE_", "").title(),
            })
        return {"ok": True, "tasks": tasks}
    except (OSError, ValueError, SystemExit) as error:
        return {"ok": False, "error": str(error), "tasks": []}


def gpu_snapshot() -> dict:
    # The CLI is normally fast, but a 5s cache keeps a hung probe off the 3s poll.
    if GPU_CACHE["body"] is not None and time.time() - GPU_CACHE["at"] < 5:
        return GPU_CACHE["body"]
    ok, out = run_cmd([sys.executable, str(ROOT / "compute_handoff.py"), "gpu"], timeout=8)
    body = {"ok": ok, "output": out}
    GPU_CACHE.update(at=time.time(), body=body)
    return body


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
            value.get("grants") != ["worker.status"]):
        raise ValueError("Saved Worker credential grants are invalid.")
    return {
        "credential_id": value["credential_id"],
        "host_id": value["host_id"],
        "fingerprint": fingerprint,
        "grants": ["worker.status"],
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
    return _worker_credentials_from_config(read_json_object(CONFIG_PATH))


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
    with WORKER_CREDENTIAL_OPERATION_LOCK:
        return _enroll_worker_credential(payload)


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


def revoke_worker_credential(payload: dict) -> tuple[int, dict]:
    with WORKER_CREDENTIAL_OPERATION_LOCK:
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
    with WORKER_CREDENTIAL_OPERATION_LOCK:
        if STATE["running"] and mode != STATE["mode"]:
            return False, "Stop the current role before switching this machine."
        try:
            persist_role_state(mode, STATE["running"])
        except (OSError, ValueError) as error:
            return False, f"Role preference was not saved: {error}"
        STATE["mode"] = mode
        return True, f"Selected {mode.title()} mode."


def start_role() -> tuple[bool, str]:
    mode = STATE["mode"]
    if STATE["running"]:
        return True, f"{mode.title()} is already running."
    if mode == "worker":
        ok, message = lifecycle.start_worker()
        if not ok:
            STATE["issue"] = message
            return False, message
    else:
        try:
            SCANNER.start()
        except OSError as error:
            STATE["issue"] = f"LAN discovery could not start: {error}"
            return False, STATE["issue"]
    try:
        persist_role_state(mode, True)
    except (OSError, ValueError) as error:
        if mode == "worker":
            lifecycle.stop_worker()
        else:
            SCANNER.stop()
        return False, f"{mode.title()} did not start because its state could not be saved: {error}"
    STATE.update(running=True, issue="")
    return True, f"{mode.title()} is running."


def stop_role() -> tuple[bool, str]:
    mode = STATE["mode"]
    if mode == "worker":
        ok, message = lifecycle.stop_worker()
        if not ok:
            try:
                persist_role_state(mode, False)
            except (OSError, ValueError) as error:
                message += f" The stopped state could not be saved: {error}"
            STATE.update(running=False, issue=message)
            return False, message
    else:
        SCANNER.stop()
    try:
        persist_role_state(mode, False)
    except (OSError, ValueError) as error:
        STATE.update(running=False, issue=f"Stopped, but the saved role state could not be updated: {error}")
        return False, STATE["issue"]
    STATE.update(running=False, issue="")
    return True, message if mode == "worker" else f"{mode.title()} stopped."


def connect_to_worker(target: str, ssh_port: int = 22) -> tuple[bool, str]:
    if not isinstance(target, str) or not re.fullmatch(r"[A-Za-z0-9_.@-]+", target) or target.startswith("-"):
        return False, "Worker target must be an SSH alias or user@host."
    if isinstance(ssh_port, bool) or not isinstance(ssh_port, int) or not 1 <= ssh_port <= 65535:
        return False, "SSH port must be an integer from 1 to 65535."
    try:
        with config_lock(CONFIG_PATH):
            original = read_json_object(CONFIG_PATH)
        previous_target = (original.get("ssh_host") or original.get("target") or "", original.get("ssh_port", 22))
        candidate = {**original, "ssh_host": target, "ssh_port": ssh_port,
                     "remote_workdir": original.get("remote_workdir") or "~/compute-handoff-work"}
        from compute_handoff import request_worker
        response = request_worker(candidate, {"op": "status"})
        if response.get("ok") is not True:
            return False, str(response.get("error") or "SSH reached the target, but it is not a ready Compute Relay Worker.")
        with config_lock(CONFIG_PATH):
            current = read_json_object(CONFIG_PATH)
            current_target = (current.get("ssh_host") or current.get("target") or "", current.get("ssh_port", 22))
            if current_target != previous_target:
                return False, "The saved Worker changed during this check. Review it and retry."
            current["target"] = target
            current["ssh_host"] = target
            current["ssh_port"] = ssh_port
            current.setdefault("remote_workdir", "~/compute-handoff-work")
            atomic_write_json(CONFIG_PATH, current, mode=0o600)
    except SystemExit as error:
        return False, str(error) or "Could not verify SSH access to this Worker."
    except (OSError, ValueError) as error:
        return False, f"Worker settings were not saved: {error}"
    return True, f"Verified SSH and Compute Relay Worker status for {target}. This uses the SSH trust settings already on this computer."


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

        if path == "/api/state":
            import getpass
            cfg = {}
            if CONFIG_PATH.exists():
                try:
                    cfg = read_json_object(CONFIG_PATH)
                except (OSError, ValueError) as error:
                    STATE["issue"] = f"Configuration needs attention: {error}"
            role_running = STATE["running"] if STATE["mode"] == "host" else lifecycle.worker_is_running()
            STATE["running"] = role_running
            self._send_json({
                "mode": STATE["mode"],
                "role_running": role_running,
                "role_issue": STATE["issue"],
                "app_version": os.environ.get("COMPUTE_RELAY_APP_VERSION", ""),
                "hostname": socket.gethostname(),
                "os": f"{platform.system()} {platform.release()}",
                "ip": get_local_ip(),
                "user": getpass.getuser(),
                "fingerprint": get_ssh_fingerprint(),
                "beacon_running": role_running and STATE["mode"] == "worker",
                "ssh_server_ready": lifecycle.ssh_server_ready(worker_ssh_port()),
                "ssh_setup_port": worker_ssh_port(),
                "credential_enrollment_supported": platform.system() == "Linux",
                "configured_target": (cfg.get("target") or cfg.get("ssh_host") or ""),
                "configured_ssh_port": cfg.get("ssh_port", 22),
                "ssh_port": worker_ssh_port(),
            })
            return

        if path == "/api/workers":
            self._send_json({"workers": SCANNER.list_workers()})
            return

        if path == "/api/worker-credentials":
            try:
                self._send_json({"credentials": worker_credential_list()})
            except (OSError, TypeError, ValueError) as error:
                self._send_json({"error": f"Saved Worker credential settings need attention: {error}"}, status=409)
            return

        if path == "/api/status":
            ok, out = run_cmd([sys.executable, str(ROOT / "compute_handoff.py"), "status"], timeout=10)
            self._send_json({"ok": ok, "output": out})
            return

        if path == "/api/processes":
            self._send_json(process_snapshot())
            return

        if path == "/api/tasks":
            self._send_json(active_worker_tasks())
            return

        if path == "/api/gpu":
            self._send_json(gpu_snapshot())
            return

        if path == "/api/local-models":
            ok, out = run_cmd([sys.executable, str(ROOT / "compute_handoff.py"), "models"], timeout=30)
            self._send_json({"ok": ok, "output": out})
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
            }
            max_length = 16 * 1024 if path in credential_routes else 65536
            if length < 0 or length > max_length:
                raise ValueError("Request is too large")
            raw = self.rfile.read(length).decode("utf-8", errors="strict") if length else "{}"
            parse_options = {"object_pairs_hook": _unique_request_object} if path in credential_routes else {}
            payload = json.loads(raw or "{}", **parse_options)
            if not isinstance(payload, dict):
                raise ValueError("Request must be a JSON object")
        except (UnicodeDecodeError, ValueError, json.JSONDecodeError) as error:
            self._send_json({"ok": False, "error": str(error)}, status=400)
            return

        if path == "/api/worker-credentials/enroll":
            status, response = enroll_worker_credential(payload)
            self._send_json(response, status=status)
            return

        if path == "/api/worker-credentials/revoke":
            status, response = revoke_worker_credential(payload)
            self._send_json(response, status=status)
            return

        if path == "/api/mode":
            mode = payload.get("mode", "host")
            if mode not in ("host", "worker"):
                self._send_json({"ok": False, "error": "Invalid mode"}, status=400)
                return
            ok, message = apply_mode(mode)
            self._send_json({"ok": ok, "mode": STATE["mode"], "message": message}, status=200 if ok else 409)
            return

        if path == "/api/role/start":
            ok, message = start_role()
            self._send_json({"ok": ok, "message": message}, status=200 if ok else 409)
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

        if path == "/api/pair":
            target = payload.get("target")
            fingerprint = payload.get("fingerprint")
            confirmed = payload.get("confirmed")
            password = payload.get("password", "")
            if not isinstance(target, str) or not target.strip():
                self._send_json({"ok": False, "error": "Enter the Worker address in user@host format."}, status=400)
                return
            ok, msg = pairing.pair_worker(
                target.strip(), payload.get("ssh_port", 22), fingerprint, confirmed, password,
                config_path=CONFIG_PATH,
            )
            self._send_json({"ok": ok, "message": msg, "error": None if ok else msg}, status=200 if ok else 400)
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
            project = str(payload.get("project_path", "")).strip()
            task = str(payload.get("task_name", "")).strip()
            prompt = str(payload.get("prompt", ""))
            if not project or not task or not prompt.strip():
                self._send_json({"ok": False, "error": "project_path, task_name, and prompt are required."}, status=400)
                return
            if len(prompt) > 8000:
                self._send_json({"ok": False, "error": "The prompt is limited to 8000 characters."}, status=400)
                return
            try:
                max_steps = int(payload.get("max_steps") or 12)
                timeout = int(payload.get("timeout_seconds") or 1800)
            except (TypeError, ValueError):
                self._send_json({"ok": False, "error": "max_steps and timeout_seconds must be integers."}, status=400)
                return
            cmd = [sys.executable, str(ROOT / "compute_handoff.py"), "local-agent", project, task,
                   "--prompt", prompt, "--max-steps", str(max_steps), "--timeout-seconds", str(timeout)]
            local_project = str(payload.get("local_project_path") or "").strip()
            if local_project:
                cmd.extend(["--local-project-path", local_project])
            model = str(payload.get("model") or "").strip()
            if model:
                cmd.extend(["--model", model])
            ok, out = run_cmd(cmd, timeout=max(60, min(7200, timeout) + 120))
            self._send_json({"ok": ok, "output": out})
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
A2A_SERVER = None
A2A_STOP = threading.Event()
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
    request = {"workspace": a2a_workspace(), "limits": a2a_limits(), **payload}
    try:
        proc = subprocess.run(
            [sys.executable, str(ROOT / "compute_relay_worker.py")],
            input=json.dumps(request), capture_output=True, text=True, timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return {"ok": False, "error": "Worker operation failed: " + str(error)}
    lines = (proc.stdout or "").strip().splitlines()
    if not lines:
        return {"ok": False, "error": (proc.stderr or "Worker returned no output").strip()[:2000]}
    try:
        return json.loads(lines[-1])
    except ValueError:
        return {"ok": False, "error": "Worker returned invalid JSON"}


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
        path = urllib.parse.urlparse(self.path).path
        if path == "/.well-known/agent-card.json":
            self._send_json(run_worker_op({"op": "a2a_card", "url": self._card_url()}))
            return
        self._send_json({"error": "Not found"}, status=404)

    def do_POST(self) -> None:
        path = urllib.parse.urlparse(self.path).path
        if path not in ("/", "/a2a"):
            self._send_json({"error": "Not found"}, status=404)
            return
        if not self._authorized():
            self._rpc_error(None, -32600, "Unauthorized", status=401)
            return
        length = int(self.headers.get("Content-Length", "0") or 0)
        raw = self.rfile.read(length).decode("utf-8", errors="replace") if length else ""
        try:
            payload = json.loads(raw)
        except ValueError:
            self._rpc_error(None, -32700, "Parse error")
            return
        if not isinstance(payload, dict) or payload.get("jsonrpc") != "2.0" or not isinstance(payload.get("method"), str):
            self._rpc_error(payload.get("id") if isinstance(payload, dict) else None, -32600, "Invalid Request")
            return
        request_id = payload.get("id")
        method = payload["method"]
        op_payload = a2a_rpc_payload(method, payload.get("params"))
        if op_payload is None:
            self._rpc_error(request_id, -32601, "Method not found")
            return
        result = run_worker_op(op_payload, timeout=60)
        body, error, code = a2a_rpc_result(method, result)
        if error is not None:
            self._rpc_error(request_id, code, error)
            return
        self._send_json({"jsonrpc": "2.0", "id": request_id, "result": body})


def a2a_run_task(task_id: str) -> None:
    try:
        result = run_worker_op({"op": "a2a_run", "task_id": task_id}, timeout=7500)
        print(f"A2A task {task_id}: {result.get('task', {}).get('status', {}).get('state', 'error')}")
    finally:
        A2A_RUNNING["active"] = False


def a2a_queue_loop() -> None:
    while not A2A_STOP.wait(5):
        try:
            if A2A_RUNNING["active"]:
                continue
            listing = run_worker_op({"op": "a2a_list", "state": "TASK_STATE_SUBMITTED", "limit": 100}, timeout=30)
            for task in listing.get("tasks", []):
                if (task.get("metadata") or {}).get("assigned_to") == "worker":
                    A2A_RUNNING["active"] = True
                    threading.Thread(target=a2a_run_task, args=(task["id"],), daemon=True).start()
                    break
        except Exception:
            continue


def start_a2a_server():
    A2A_STOP.clear()
    server = http.server.ThreadingHTTPServer(("127.0.0.1", A2A_PORT), A2AHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    threading.Thread(target=a2a_queue_loop, daemon=True).start()
    print(f"A2A agent endpoint on http://127.0.0.1:{A2A_PORT}")
    return server


def worker_service_main() -> int:
    if not lifecycle.ssh_server_ready(worker_ssh_port()):
        print("SSH service is not reachable on the configured local port.", file=sys.stderr)
        return 1
    active, message = lifecycle.set_worker_service_active(True)
    if not active:
        print(message, file=sys.stderr)
        return 1
    server = None
    try:
        BEACON.start()
        try:
            server = start_a2a_server()
        except OSError as error:
            print(f"Optional A2A endpoint is unavailable: {error}", file=sys.stderr)
        stopped = threading.Event()
        import signal
        for signum in (signal.SIGTERM, signal.SIGINT):
            signal.signal(signum, lambda *_: stopped.set())
        while not stopped.wait(1):
            pass
    finally:
        A2A_STOP.set()
        BEACON.stop()
        if server is not None:
            server.shutdown()
            server.server_close()
        lifecycle.set_worker_service_active(False)
    return 0


def load_saved_role() -> None:
    try:
        config = read_json_object(CONFIG_PATH)
    except (OSError, ValueError) as error:
        STATE["issue"] = f"Configuration needs attention: {error}"
        config = {}
    mode = config.get("selected_role")
    if mode in ("host", "worker"):
        STATE["mode"] = mode
    if STATE["mode"] == "worker":
        STATE["running"] = lifecycle.worker_is_running()
    elif config.get("role_running") is True:
        try:
            SCANNER.start()
            STATE["running"] = SCANNER.is_running()
        except OSError as error:
            STATE.update(running=False, issue=f"LAN discovery could not start: {error}")


def integrate_agent(agent: str) -> tuple[bool, str]:
    """Install the Compute Handoff skill and register the compute_relay MCP server."""
    handoff_script = str(ROOT / "compute_handoff.py")
    mcp_args = ["-B", handoff_script, "--config", str(CONFIG_PATH), "mcp"]
    skill_src = ROOT / "skills" / "compute-handoff" / "SKILL.md"
    home = pathlib.Path.home()

    def _verify_mcp_server() -> tuple[bool, str]:
        if not CONFIG_PATH.is_file():
            return False, "Pair a Worker first. Relay checks the MCP server using the saved Worker settings."
        client = {"name": "Compute Relay setup", "version": "1.0.0"}
        request_meta = {
            "io.modelcontextprotocol/protocolVersion": "2026-07-28",
            "io.modelcontextprotocol/clientInfo": client,
            "io.modelcontextprotocol/clientCapabilities": {},
        }
        def _read_response(process: subprocess.Popen, expected_id: int) -> dict:
            deadline = time.monotonic() + 5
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
        return True, f"MCP server verified with {len(tools)} tools."

    if agent not in ("antigravity", "codex", "claude", "vscode", "opencode"):
        return False, f"Unknown agent: {agent}"
    verified, verification_message = _verify_mcp_server()
    if not verified:
        return False, verification_message

    def _copy_skill(dest_dir: pathlib.Path) -> str:
        if not skill_src.exists():
            return f"skill source missing at {skill_src}"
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
            for name in list(mcp):
                if name not in ("servers", "timeout"):
                    servers.setdefault(name, mcp.pop(name))
            previous = servers.get("compute_relay", {})
            if not isinstance(previous, dict):
                raise ValueError(f"compute_relay entry must be an object in {cfg_path}")
            entry = {**previous, "type": "local", "command": [sys.executable, *mcp_args], "disabled": False}
            entry.pop("enabled", None)
            servers["compute_relay"] = entry
            atomic_write_json(cfg_path, data)
        return f"mcp -> {cfg_path}"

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
        s_msg = _copy_skill(home / ".gemini" / "config" / "skills" / "compute-handoff")
        antigravity_config = AGY_MCP_PATH
        if antigravity_config.is_symlink():
            antigravity_config = _resolve_user_symlink(antigravity_config, directory=False)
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
        s_msg = _copy_skill(copilot_home / "skills" / "compute-handoff")
        copilot_mcp = copilot_home / "mcp-config.json"
        m_msg = _update_json(
            copilot_mcp,
            "mcpServers",
            {"type": "stdio", "command": sys.executable, "args": mcp_args},
        )
        return True, f"VS Code Copilot configured ({s_msg}; {m_msg}; {verification_message})"

    if agent == "opencode":
        s_msg = _copy_skill(home / ".config" / "opencode" / "skills" / "compute-handoff")
        m_msg = _update_opencode(home / ".config" / "opencode" / "opencode.json")
        return True, f"OpenCode configured ({s_msg}; {m_msg}; {verification_message})"

    return False, f"Unknown agent: {agent}"


def main() -> int:
    global A2A_SERVER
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
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Compute Relay App.")
    finally:
        BEACON.stop()
        SCANNER.stop()
        server.server_close()
        A2A_STOP.set()
        if A2A_SERVER is not None:
            A2A_SERVER.shutdown()
            A2A_SERVER.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
