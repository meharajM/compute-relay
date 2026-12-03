#!/usr/bin/env python3
"""Minimal zero-dependency web UI for Compute Relay (Host & Worker)."""

from __future__ import annotations

import argparse
import http.server
import json
import os
import pathlib
import platform
import socket
import subprocess
import sys
import urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.config_io import atomic_write_text, config_lock, read_json_object

IS_MAC = platform.system() == "Darwin"
IS_LINUX = platform.system() == "Linux"
CONFIG_PATH = pathlib.Path.home() / ".config" / "compute-handoff" / "config.json"

HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>Compute Relay UI</title>
<style>
  :root {
    --bg: #0b0e14; --card: #131822; --border: #232b3a;
    --text: #e6edf3; --muted: #8b949e; --accent: #58a6ff;
    --ok: #3fb950; --warn: #d29922; --err: #f85149;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: var(--bg); color: var(--text); padding: 20px; line-height: 1.45;
  }
  .wrap { max-width: 980px; margin: 0 auto; }
  header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 18px; flex-wrap: wrap; gap: 10px; }
  h1 { margin: 0; font-size: 20px; font-weight: 600; }
  .badge { padding: 3px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; background: #1f2937; border: 1px solid var(--border); }
  .badge.ok { color: var(--ok); border-color: #238636; }
  .badge.err { color: var(--err); border-color: #da3633; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 14px; }
  .card { background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 16px; }
  .card h2 { margin: 0 0 12px; font-size: 14px; text-transform: uppercase; letter-spacing: .05em; color: var(--muted); }
  pre {
    background: #090c10; border: 1px solid var(--border); border-radius: 6px;
    padding: 10px; overflow-x: auto; font-size: 12px; margin: 0; white-space: pre-wrap; word-break: break-word;
  }
  .proc-item { padding: 10px; border: 1px solid var(--border); border-radius: 6px; background: #090c10; margin-bottom: 8px; }
  .proc-top { display:flex; justify-content:space-between; gap:10px; align-items:flex-start; }
  .proc-cmd { font:12px ui-monospace,monospace; white-space:pre-wrap; word-break:break-word; margin-top:6px; color:#c9d1d9; }
  .pill { font-size:11px; padding:2px 8px; border-radius:999px; border:1px solid var(--border); white-space:nowrap; }
  .pill.ok{color:var(--ok);border-color:#238636;} .pill.warn{color:var(--warn);border-color:#9e6a03;} .pill.err{color:var(--err);border-color:#da3633;}
  label { display: block; font-size: 12px; color: var(--muted); margin: 8px 0 4px; }
  input, textarea {
    width: 100%; background: #090c10; color: var(--text); border: 1px solid var(--border);
    border-radius: 6px; padding: 8px; font-family: ui-monospace, monospace; font-size: 12px;
  }
  textarea { min-height: 140px; resize: vertical; }
  .row { display: flex; gap: 8px; margin-top: 10px; flex-wrap: wrap; }
  button {
    background: #21262d; color: var(--text); border: 1px solid var(--border);
    border-radius: 6px; padding: 7px 12px; font-size: 12px; font-weight: 500; cursor: pointer;
  }
  button.primary { background: #1f6feb; border-color: #388bfd; }
  button:hover { filter: brightness(1.15); }
  .muted { color: var(--muted); font-size: 12px; }
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>Compute Relay</h1>
      <div class="muted" id="meta">Loading...</div>
    </div>
    <div style="display:flex;gap:8px;align-items:center;">
      <span class="badge" id="roleBadge">...</span>
      <button onclick="refreshAll()">Refresh</button>
    </div>
  </header>

  <div class="grid">
    <div class="card">
      <h2>Live Monitor</h2>
      <pre id="statusOut">Loading...</pre>
    </div>

    <div class="card">
      <h2>Doctor &amp; Setup</h2>
      <div class="row" style="margin-top:0;margin-bottom:10px;">
        <button class="primary" onclick="runDoctor()">Run Doctor</button>
      </div>
      <pre id="doctorOut">Click "Run Doctor" to check SSH, MCP, and worker health.</pre>
    </div>
  </div>

  <div class="card" style="margin-top:14px;">
    <h2>Active Worker Processes</h2>
    <div id="procOut" class="muted">Loading...</div>
  </div>

  <div class="card" style="margin-top:14px;" id="configCard">
    <h2>Configuration</h2>
    <div class="muted" id="configPath"></div>
    <textarea id="configText" spellcheck="false"></textarea>
    <div class="row">
      <button class="primary" onclick="saveConfig()">Save Config</button>
      <span class="muted" id="saveMsg" style="align-self:center;"></span>
    </div>
  </div>
</div>

<script>
async function api(path, opts) {
  const res = await fetch(path, opts);
  return res.json();
}
async function refreshStatus() {
  const d = await api('/api/status');
  document.getElementById('meta').textContent = `${d.hostname} • ${d.os} • Python ${d.python}`;
  const badge = document.getElementById('roleBadge');
  badge.textContent = d.role.toUpperCase();
  badge.className = 'badge ' + (d.ok ? 'ok' : 'err');
  document.getElementById('statusOut').textContent = d.output || d.error || 'No output';
}
async function runDoctor() {
  document.getElementById('doctorOut').textContent = 'Running doctor...';
  const d = await api('/api/doctor', { method: 'POST' });
  document.getElementById('doctorOut').textContent = d.output || d.error || 'Done';
}
async function loadConfig() {
  const d = await api('/api/config');
  document.getElementById('configPath').textContent = d.path + (d.exists ? '' : ' (not created yet)');
  document.getElementById('configText').value = d.content || '';
}
async function saveConfig() {
  const msg = document.getElementById('saveMsg');
  msg.textContent = 'Saving...';
  const d = await api('/api/config', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ content: document.getElementById('configText').value })
  });
  msg.textContent = d.ok ? 'Saved!' : ('Error: ' + d.error);
}
function esc(s){return String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function procStatus(p){
  const st=String(p.stat||'').toUpperCase(), cpu=Number(p.cpu||0);
  if(st.includes('Z')) return {label:'zombie',cls:'err'};
  if(st.includes('T')) return {label:'stopped',cls:'warn'};
  if(st.includes('D')) return {label:'io-wait',cls:'warn'};
  if(st.includes('S')||st.includes('I')) return {label:cpu>20?'busy':'sleeping',cls:cpu>20?'warn':'ok'};
  if(st.includes('R')) return {label:cpu>80?'hot':'running',cls:cpu>80?'warn':'ok'};
  return {label:st||'unknown',cls:'warn'};
}
async function refreshProcesses() {
  const d = await api('/api/processes');
  const el = document.getElementById('procOut');
  if(!d.ok){ el.innerHTML = `<div class="muted">${esc(d.error||'Unable to load processes')}</div>`; return; }
  const procs = d.processes || [];
  if(!procs.length){ el.innerHTML = '<div class="muted">No active processes reported.</div>'; return; }
  el.innerHTML = procs.map(p=>{ const s=procStatus(p); return `<div class="proc-item"><div class="proc-top"><div><strong>PID ${esc(p.pid)}</strong> <span class="muted">CPU ${esc(p.cpu)}% • MEM ${esc(p.mem)}% • ${esc(p.etime)} • ${esc(p.stat)}</span></div><span class="pill ${s.cls}">${s.label}</span></div><div class="proc-cmd">${esc(p.args||p.command||'')}</div></div>`; }).join('');
}
function refreshAll() { refreshStatus(); refreshProcesses(); loadConfig(); }
refreshAll();
setInterval(() => { refreshStatus(); refreshProcesses(); }, 4000);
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
    ps_cmd = "ps -eo pid=,pcpu=,pmem=,etime=,stat=,args= --sort=-pcpu | head -n 20"
    if IS_MAC:
        ok, out = run_cmd([sys.executable, str(ROOT / "compute_handoff.py"), "exec", ps_cmd], timeout=12)
    else:
        ok, out = run_cmd(["bash", "-lc", ps_cmd], timeout=12)
    procs = parse_process_lines(out) if ok else []
    return {"ok": ok, "processes": procs, "output": out}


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
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/":
            body = HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if parsed.path == "/api/status":
            role = "host" if IS_MAC else "worker"
            if IS_MAC:
                ok, out = run_cmd([sys.executable, str(ROOT / "compute_handoff.py"), "status"], timeout=12)
            else:
                ok, out = run_cmd([sys.executable, str(ROOT / "doctor.py"), "worker"], timeout=12)
            self._send_json({
                "ok": ok,
                "role": role,
                "hostname": socket.gethostname(),
                "os": f"{platform.system()} {platform.release()}",
                "python": platform.python_version(),
                "output": out,
            })
            return

        if parsed.path == "/api/processes":
            self._send_json(process_snapshot())
            return

        if parsed.path == "/api/config":
            try:
                content = json.dumps(read_json_object(CONFIG_PATH), indent=2) + "\n"
                exists = CONFIG_PATH.exists()
            except (OSError, ValueError) as exc:
                self._send_json({"ok": False, "error": str(exc)}, status=400)
                return
            self._send_json({"path": str(CONFIG_PATH), "exists": exists, "content": content})
            return

        self._send_json({"error": "Not found"}, status=404)

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/doctor":
            if IS_MAC:
                ok, out = run_cmd([sys.executable, str(ROOT / "compute_handoff.py"), "doctor"], timeout=20)
            else:
                ok, out = run_cmd([sys.executable, str(ROOT / "doctor.py"), "worker"], timeout=20)
            self._send_json({"ok": ok, "output": out})
            return

        if parsed.path == "/api/processes":
            self._send_json(process_snapshot())
            return

        if parsed.path == "/api/config":
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8", errors="replace")
            try:
                payload = json.loads(raw)
                content = payload.get("content", "")
                if not isinstance(content, str) or not isinstance(json.loads(content), dict):
                    raise ValueError("Config must be a JSON object")
                with config_lock(CONFIG_PATH):
                    atomic_write_text(CONFIG_PATH, content.rstrip() + "\n", mode=0o600)
                self._send_json({"ok": True})
            except Exception as exc:
                self._send_json({"ok": False, "error": str(exc)}, status=400)
            return

        self._send_json({"error": "Not found"}, status=404)


def serve(host: str = "127.0.0.1", port: int = 8765) -> int:
    server = http.server.ThreadingHTTPServer((host, port), Handler)
    print(f"Compute Relay UI running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping UI server.")
    finally:
        server.server_close()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Compute Relay minimal web UI")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    return serve(args.host, args.port)


if __name__ == "__main__":
    raise SystemExit(main())
