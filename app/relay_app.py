#!/usr/bin/env python3
"""Cross-platform Compute Relay App (Host & Worker modes with LAN discovery)."""

from __future__ import annotations

import argparse
import http.server
import json
import os
import re
import tempfile
import pathlib
import platform
import shutil
import socket
import subprocess
import sys
import time
import urllib.parse
import webbrowser

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.discovery import HostScanner, WorkerBeacon, get_local_ip, get_ssh_fingerprint

CONFIG_PATH = pathlib.Path.home() / ".config" / "compute-handoff" / "config.json"
AGY_MCP_PATH = pathlib.Path.home() / ".gemini" / "antigravity" / "mcp_config.json"

STATE = {
    "mode": "host" if platform.system() == "Darwin" else "worker",
}
BEACON = WorkerBeacon()
SCANNER = HostScanner()
GPU_CACHE: dict = {"at": 0.0, "body": None}

HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>Compute Relay App</title>
<style>
  :root {
    --bg: #0b0e14; --card: #131822; --border: #232b3a;
    --text: #e6edf3; --muted: #8b949e; --accent: #58a6ff;
    --ok: #3fb950; --err: #f85149;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: var(--bg); color: var(--text); padding: 20px; line-height: 1.45;
  }
  .wrap { max-width: 980px; margin: 0 auto; }
  header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 18px; flex-wrap: wrap; gap: 10px; }
  h1 { margin: 0; font-size: 20px; font-weight: 600; }
  .muted { color: var(--muted); font-size: 12px; }
  .tabs { display: flex; gap: 8px; }
  label { display: block; font-size: 12px; color: var(--muted); margin: 10px 0 4px; }
  input, textarea, select {
    width: 100%; background: #090c10; color: var(--text); border: 1px solid var(--border);
    border-radius: 6px; padding: 8px; font-family: ui-monospace, monospace; font-size: 12px;
  }
  textarea { min-height: 90px; resize: vertical; }
  button {
    background: #21262d; color: var(--text); border: 1px solid var(--border);
    border-radius: 6px; padding: 7px 12px; font-size: 12px; font-weight: 500; cursor: pointer;
  }
  button.primary { background: #1f6feb; border-color: #388bfd; }
  button.active { background: #238636; border-color: #2ea043; }
  button:hover { filter: brightness(1.15); }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 14px; }
  .card { background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 16px; margin-bottom: 14px; }
  .card h2 { margin: 0 0 10px; font-size: 13px; text-transform: uppercase; letter-spacing: .05em; color: var(--muted); }
  pre {
    background: #090c10; border: 1px solid var(--border); border-radius: 6px;
    padding: 10px; overflow-x: auto; font-size: 12px; margin: 0; white-space: pre-wrap; word-break: break-word;
  }
  .worker-item {
    display: flex; justify-content: space-between; align-items: center; gap: 10px;
    padding: 10px; border: 1px solid var(--border); border-radius: 8px; background: #090c10; margin-bottom: 8px;
  }
  .proc-item { padding: 10px; border: 1px solid var(--border); border-radius: 8px; background: #090c10; margin-bottom: 8px; }
  .proc-top { display: flex; justify-content: space-between; gap: 10px; align-items: flex-start; }
  .proc-cmd { font: 12px ui-monospace, SFMono-Regular, Menlo, monospace; white-space: pre-wrap; word-break: break-word; margin-top: 6px; color: #c9d1d9; }
  .pill { font-size: 11px; padding: 2px 8px; border-radius: 999px; border: 1px solid var(--border); white-space: nowrap; }
  .pill.ok { color: var(--ok); border-color: #238636; }
  .pill.warn { color: #d29922; border-color: #9e6a03; }
  .pill.err { color: var(--err); border-color: #da3633; }
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>Compute Relay</h1>
      <div class="muted" id="meta">Loading...</div>
    </div>
    <div class="tabs">
      <button id="btnHost" onclick="setMode('host')">Host Mode</button>
      <button id="btnWorker" onclick="setMode('worker')">Worker Mode</button>
    </div>
  </header>

  <div id="hostView" style="display:none;">
    <div class="card">
      <h2 id="workersTitle">Discovered Workers on LAN</h2>
      <div id="workersList" class="muted">Scanning local network...</div>
    </div>
    <div class="grid">
      <div class="card">
        <h2>Host &amp; Worker Status</h2>
        <pre id="hostStatus">Loading...</pre>
      </div>
      <div class="card">
        <h2>Active Worker Processes</h2>
        <div id="procOut" class="muted">Loading...</div>
      </div>
    </div>
    <div class="card">
      <h2>Worker GPUs</h2>
      <div id="gpuOut" class="muted">Loading...</div>
    </div>
    <div class="card">
      <h2>AI Agent Integrations</h2>
      <div class="muted" style="margin-bottom:10px;">One-click install for the <code>compute-handoff</code> skill and <code>compute_relay</code> MCP server:</div>
      <div style="display:flex;flex-wrap:wrap;gap:8px;">
        <button class="primary" onclick="integrateAgent('antigravity')">Antigravity</button>
        <button class="primary" onclick="integrateAgent('codex')">Codex</button>
        <button class="primary" onclick="integrateAgent('claude')">Claude</button>
        <button class="primary" onclick="integrateAgent('vscode')">VS Code Copilot</button>
        <button class="primary" onclick="integrateAgent('opencode')">OpenCode</button>
      </div>
      <pre id="integrateStatus" style="margin-top:10px;">Click an agent above to configure it.</pre>
    </div>
    <div class="card">
      <h2>Worker Local Model Agent</h2>
      <div class="muted">Runs a task with Ollama on the worker inside a fresh Git worktree. It never commits, pushes, or opens a PR.</div>
      <label for="agentProject">Project path on worker</label>
      <input id="agentProject" placeholder="~/compute-handoff-work/PROJECT" />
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
      <h2>Worker Broadcast &amp; Setup</h2>
      <pre id="workerInfo">Loading...</pre>
      <div style="margin-top:10px;">
        <button class="primary" onclick="runDoctor()">Run Worker Doctor</button>
      </div>
      <pre id="workerDoctor" style="margin-top:10px;">Click "Run Worker Doctor" to verify SSH and dependencies.</pre>
    </div>
  </div>
</div>

<script>
async function api(path, opts) {
  const r = await fetch(path, opts);
  return r.json();
}
async function setMode(mode) {
  await api('/api/mode', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ mode })
  });
  refresh();
}
async function connectWorker(target) {
  const d = await api('/api/connect', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ target })
  });
  alert(d.message || d.error);
  refresh();
}
async function runDoctor() {
  document.getElementById('workerDoctor').textContent = 'Running doctor...';
  const d = await api('/api/doctor', { method: 'POST' });
  document.getElementById('workerDoctor').textContent = d.output || d.error || 'Done';
}
async function integrateAgent(agent) {
  const el = document.getElementById('integrateStatus');
  el.textContent = 'Configuring ' + agent + '...';
  const d = await api('/api/integrate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ agent })
  });
  el.textContent = d.ok ? d.message : ('Error: ' + (d.error || d.message || 'Failed'));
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
    task_name: document.getElementById('agentTask').value.trim(),
    model: document.getElementById('agentModel').value,
    prompt: document.getElementById('agentPrompt').value
  };
  if (!body.project_path || !body.task_name || !body.prompt) {
    out.textContent = 'Project path, task name, and prompt are required.';
    return;
  }
  out.textContent = 'Running on the worker... this can take several minutes.';
  const d = await api('/api/local-agent', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body)
  });
  out.textContent = d.output || d.error || 'No output.';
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
async function refresh() {
  const s = await api('/api/state');
  document.getElementById('meta').textContent = `${s.hostname} • ${s.os} • IP ${s.ip}`;
  document.getElementById('btnHost').className = s.mode === 'host' ? 'active' : '';
  document.getElementById('btnWorker').className = s.mode === 'worker' ? 'active' : '';
  document.getElementById('hostView').style.display = s.mode === 'host' ? 'block' : 'none';
  document.getElementById('workerView').style.display = s.mode === 'worker' ? 'block' : 'none';

  if (s.mode === 'host') {
    const [st, pr, w] = await Promise.all([api('/api/status'), api('/api/processes'), api('/api/workers')]);
    document.getElementById('hostStatus').textContent = st.output || 'Not connected';
    renderProcesses('procOut', pr);
    const el = document.getElementById('workersList');
    const connected = st.ok;
    const target = (s.configured_target || '').trim();
    document.getElementById('workersTitle').textContent = connected ? 'Connected Worker' : 'Discovered Workers on LAN';
    if (connected) {
      const host = (st.output.match(/^Worker:\s*(.+)$/m) || [,'Unknown worker'])[1].trim();
      const match = (w.workers || []).find(x => x.target === target);
      const fp = match ? match.fingerprint : (s.fingerprint || 'unknown');
      const ip = match ? match.ip : (target.includes('@') ? target.split('@').pop() : target);
      el.innerHTML = `
        <div class="worker-item">
          <div>
            <strong>${esc(host)}</strong> <span class="muted">(${esc(target || ip || 'configured target')})</span><br/>
            <span class="muted">Status: connected • SSH Fingerprint: ${esc(fp)}</span>
          </div>
          <div style="display:flex;gap:8px;">
            <button onclick="refresh()">Refresh</button>
            ${target ? `<button class="primary" onclick="connectWorker('${esc(target)}')">Reconnect</button>` : ''}
          </div>
        </div>`;
    } else if (!(w.workers || []).length) {
      el.innerHTML = '<div class="muted">No workers broadcasting on LAN yet. Start Compute Relay in Worker Mode on your Linux machine.</div>';
    } else {
      el.innerHTML = w.workers.map(x => `
        <div class="worker-item">
          <div>
            <strong>${esc(x.hostname)}</strong> <span class="muted">(${esc(x.target)})</span><br/>
            <span class="muted">SSH Fingerprint: ${esc(x.fingerprint)}</span>
          </div>
          <button class="primary" onclick="connectWorker('${esc(x.target)}')">Connect &amp; Setup</button>
        </div>
      `).join('');
    }
    refreshGpu();
    if (connected) loadModels(false);
  } else {
    document.getElementById('workerInfo').textContent =
      `Beacon: ${s.beacon_running ? 'Broadcasting on LAN (UDP 45454)' : 'Stopped'}\n` +
      `Target: ${s.user}@${s.ip}\n` +
      `SSH Fingerprint: ${s.fingerprint}\n` +
      `SSH service: ${s.ssh_status}`;
  }
}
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


def gpu_snapshot() -> dict:
    # The CLI is normally fast, but a 5s cache keeps a hung probe off the 3s poll.
    if GPU_CACHE["body"] is not None and time.time() - GPU_CACHE["at"] < 5:
        return GPU_CACHE["body"]
    ok, out = run_cmd([sys.executable, str(ROOT / "compute_handoff.py"), "gpu"], timeout=8)
    body = {"ok": ok, "output": out}
    GPU_CACHE.update(at=time.time(), body=body)
    return body


def apply_mode(mode: str) -> None:
    STATE["mode"] = mode
    if mode == "worker":
        worker_ssh_status(start=True)
        SCANNER.stop()
        BEACON.start()
    else:
        BEACON.stop()
        SCANNER.start()


def worker_ssh_status(start: bool = False) -> str:
    if platform.system() != "Linux":
        return "unavailable"
    ok, _ = run_cmd(["systemctl", "is-active", "--quiet", "ssh"], timeout=5)
    if not ok and start:
        run_cmd(["sudo", "-n", "systemctl", "start", "ssh"], timeout=8)
        ok, _ = run_cmd(["systemctl", "is-active", "--quiet", "ssh"], timeout=5)
    return "active" if ok else "inactive; run sudo systemctl start ssh or ./setup.sh worker"


def connect_to_worker(target: str) -> tuple[bool, str]:
    if not re.fullmatch(r"[A-Za-z0-9_.@-]+", target) or target.startswith("-"):
        return False, "Invalid SSH target."
    try:
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8")) if CONFIG_PATH.exists() else {}
        if not isinstance(cfg, dict):
            raise ValueError("config must be an object")
    except (OSError, ValueError) as error:
        return False, "Cannot read existing configuration: " + str(error)
    command = ["ssh", "-T", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes", "-o", "ConnectTimeout=7"]
    if cfg.get("identity_file"):
        command.extend(["-i", os.path.expanduser(cfg["identity_file"]), "-o", "IdentitiesOnly=yes"])
    command.extend([target, "true"])
    ok, output = run_cmd(command, timeout=10)
    if not ok:
        return False, "SSH connection failed. Complete host key verification and pairing with ./setup.sh mac " + target + ". " + output
    cfg["ssh_host"] = target
    cfg.pop("target", None)
    cfg.setdefault("remote_workdir", "~/compute-handoff-work")
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix="config.", dir=str(CONFIG_PATH.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(cfg, stream, indent=2)
            stream.write("\n")
        os.replace(temporary, CONFIG_PATH)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return True, "Connected to " + target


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

    def do_GET(self) -> None:
        path = urllib.parse.urlparse(self.path).path
        if path == "/":
            body = HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if path == "/api/state":
            import getpass
            cfg = {}
            if CONFIG_PATH.exists():
                try:
                    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
                except Exception:
                    cfg = {}
            self._send_json({
                "mode": STATE["mode"],
                "hostname": socket.gethostname(),
                "os": f"{platform.system()} {platform.release()}",
                "ip": get_local_ip(),
                "user": getpass.getuser(),
                "fingerprint": get_ssh_fingerprint(),
                "beacon_running": BEACON.is_running(),
                "ssh_status": worker_ssh_status() if STATE["mode"] == "worker" else "",
                "configured_target": (cfg.get("ssh_host") or cfg.get("target") or ""),
            })
            return

        if path == "/api/workers":
            self._send_json({"workers": SCANNER.list_workers()})
            return

        if path == "/api/status":
            ok, out = run_cmd([sys.executable, str(ROOT / "compute_handoff.py"), "status"], timeout=10)
            self._send_json({"ok": ok, "output": out})
            return

        if path == "/api/processes":
            self._send_json(process_snapshot())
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
        path = urllib.parse.urlparse(self.path).path
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8", errors="replace") if length else "{}"
        payload = json.loads(raw or "{}")

        if path == "/api/mode":
            mode = payload.get("mode", "host")
            if mode not in ("host", "worker"):
                self._send_json({"ok": False, "error": "Invalid mode"}, status=400)
                return
            apply_mode(mode)
            self._send_json({"ok": True, "mode": mode})
            return

        if path == "/api/connect":
            target = payload.get("target", "").strip()
            if not target:
                self._send_json({"ok": False, "error": "Missing target"}, status=400)
                return
            ok, msg = connect_to_worker(target)
            self._send_json({"ok": ok, "message": msg}, status=200 if ok else 400)
            return

        if path == "/api/doctor":
            ok, out = run_cmd([sys.executable, str(ROOT / "doctor.py"), "worker"], timeout=15)
            self._send_json({"ok": ok, "output": out})
            return

        if path == "/api/integrate":
            agent = str(payload.get("agent", "")).strip().lower()
            ok, msg = integrate_agent(agent)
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
            model = str(payload.get("model") or "").strip()
            if model:
                cmd.extend(["--model", model])
            ok, out = run_cmd(cmd, timeout=max(60, min(7200, timeout) + 120))
            self._send_json({"ok": ok, "output": out})
            return

        self._send_json({"error": "Not found"}, status=404)


def integrate_agent(agent: str) -> tuple[bool, str]:
    """Install compute-handoff skill (when applicable) and register compute_relay MCP server."""
    handoff_script = str(ROOT / "compute_handoff.py")
    skill_src = ROOT / "skills" / "compute-handoff" / "SKILL.md"
    home = pathlib.Path.home()

    def _copy_skill(dest_dir: pathlib.Path) -> str:
        if not skill_src.exists():
            return f"skill source missing at {skill_src}"
        dest_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(skill_src, dest_dir / "SKILL.md")
        return f"skill -> {dest_dir / 'SKILL.md'}"

    def _update_json(cfg_path: pathlib.Path, key: str, entry: dict) -> str:
        cfg_path.parent.mkdir(parents=True, exist_ok=True)
        data = {}
        if cfg_path.exists():
            try:
                data = json.loads(cfg_path.read_text(encoding="utf-8") or "{}")
            except Exception:
                data = {}
        section = data.setdefault(key, {})
        section["compute_relay"] = entry
        cfg_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        return f"mcp -> {cfg_path}"

    if agent == "antigravity":
        s_msg = _copy_skill(home / ".agents" / "skills" / "compute-handoff")
        m_msg = _update_json(
            AGY_MCP_PATH,
            "mcpServers",
            {"command": sys.executable, "args": [handoff_script, "mcp"]},
        )
        return True, f"Antigravity configured ({s_msg}; {m_msg})"

    if agent == "codex":
        s_msg = _copy_skill(home / ".codex" / "skills" / "compute-handoff")
        codex_cfg = home / ".codex" / "config.toml"
        codex_cfg.parent.mkdir(parents=True, exist_ok=True)
        existing = codex_cfg.read_text(encoding="utf-8") if codex_cfg.exists() else ""
        if "[mcp_servers.compute_relay]" not in existing:
            block = (
                f'\n[mcp_servers.compute_relay]\n'
                f'command = {json.dumps(sys.executable)}\n'
                f'args = [{json.dumps(handoff_script)}, "mcp"]\n'
            )
            codex_cfg.write_text(existing.rstrip() + "\n" + block, encoding="utf-8")
        return True, f"Codex configured ({s_msg}; mcp -> {codex_cfg})"

    if agent == "claude":
        s_msg = _copy_skill(home / ".claude" / "skills" / "compute-handoff")
        m_msg = _update_json(
            home / ".claude.json",
            "mcpServers",
            {"command": sys.executable, "args": [handoff_script, "mcp"]},
        )
        return True, f"Claude configured ({s_msg}; {m_msg})"

    if agent == "vscode":
        if platform.system() == "Darwin":
            vscode_mcp = home / "Library" / "Application Support" / "Code" / "User" / "mcp.json"
        else:
            vscode_mcp = home / ".config" / "Code" / "User" / "mcp.json"
        m_msg = _update_json(
            vscode_mcp,
            "servers",
            {"type": "stdio", "command": sys.executable, "args": [handoff_script, "mcp"]},
        )
        return True, f"VS Code Copilot configured ({m_msg})"

    if agent == "opencode":
        s_msg = _copy_skill(home / ".config" / "opencode" / "skills" / "compute-handoff")
        m_msg = _update_json(
            home / ".config" / "opencode" / "opencode.json",
            "mcp",
            {"type": "local", "command": [sys.executable, handoff_script, "mcp"], "enabled": True},
        )
        return True, f"OpenCode configured ({s_msg}; {m_msg})"

    return False, f"Unknown agent: {agent}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Compute Relay Host/Worker App")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--mode", choices=["host", "worker"], default=STATE["mode"])
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()

    apply_mode(args.mode)
    server = http.server.ThreadingHTTPServer((args.host, args.port), Handler)
    url = f"http://{args.host}:{args.port}"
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
