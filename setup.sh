#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
MODE=${1:-}

fail() {
    printf 'setup: %s\n' "$*" >&2
    exit 1
}

usage() {
    cat <<'EOF'
Usage:
  ./setup.sh worker [--allow-from HOST_IP]  Install Linux Worker prerequisites (status-only flow)
  ./setup.sh mac                            Install/refresh the local CLI, Codex MCP config, and skill
EOF
}

setup_worker() {
    ALLOW_FROM=
    if [ "$#" -eq 3 ] && [ "$2" = "--allow-from" ]; then
        ALLOW_FROM=$3
        command -v python3 >/dev/null 2>&1 || fail "Python 3 is required to validate the Mac address."
        python3 - "$ALLOW_FROM" <<'PY' || fail "--allow-from must be a unicast IPv4 address."
import ipaddress, sys
try:
    ip = ipaddress.ip_address(sys.argv[1])
    if ip.version != 4 or ip.is_unspecified or ip.is_loopback or ip.is_multicast or ip.is_reserved:
        raise ValueError("not a unicast IPv4 address")
except ValueError:
    sys.exit(1)
PY
        command -v ufw >/dev/null 2>&1 || fail "UFW is not installed; configure the worker firewall manually."
    elif [ "$#" -ne 1 ]; then
        usage >&2
        exit 2
    fi
    [ "$(uname -s)" = "Linux" ] || fail "worker setup must run on Linux Mint."
    [ -r /etc/os-release ] || fail "cannot identify this Linux distribution."
    . /etc/os-release
    case "${ID:-} ${ID_LIKE:-}" in
        *debian*|*ubuntu*) ;;
        *) fail "worker installer supports Debian/Ubuntu-based Mint only." ;;
    esac
    command -v sudo >/dev/null 2>&1 || fail "sudo is required to install system packages."
    command -v getent >/dev/null 2>&1 || fail "getent is required to check for an existing Relay identity before package setup."
    if getent passwd compute-relay >/dev/null 2>&1 || getent group compute-relay >/dev/null 2>&1; then
        fail "A compute-relay identity already exists; use the Compute Relay app to apply SSH policy before starting the service."
    fi
    sudo apt-get update
    sudo apt-get install -y openssh-server python3
    if [ -n "$ALLOW_FROM" ]; then
        sudo ufw allow proto tcp from "$ALLOW_FROM" to any port 22
    fi
    python3 "$ROOT/doctor.py" worker || fail "worker checks failed; run ./doctor.py worker for details."
    printf '\nLinux Worker prerequisites are ready. This does not install or verify the packaged forced-command helper.\n'
    printf 'When a compatible Worker package is installed, approve the Host Relay key locally and verify status from Host mode.\n'
    printf 'Approved text inference requires a running Host, Worker approval, and a local Magnitude model. Browser, shell, Git and A2A access remain unavailable.\n'
}

install_cli() {
    [ "$(uname -s)" = "Darwin" ] || fail "Mac setup must run on macOS."
    command -v python3 >/dev/null 2>&1 || fail "Python 3 is required. Install it first, then rerun setup."
    command -v ssh >/dev/null 2>&1 || fail "OpenSSH client is required."
    command -v ssh-keygen >/dev/null 2>&1 || fail "OpenSSH ssh-keygen is required."
    command -v ssh-keyscan >/dev/null 2>&1 || fail "OpenSSH ssh-keyscan is required."
    python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' || fail "Python 3.10 or newer is required."

    BIN_DIR="$HOME/.local/bin"
    COMMAND_PATH="$BIN_DIR/compute-handoff"
    mkdir -p "$BIN_DIR"
    CLI_ALIAS_NOTE=
    if [ -L "$COMMAND_PATH" ]; then
        if ! python3 -c 'import os,sys; sys.exit(0 if os.path.samefile(sys.argv[1],sys.argv[2]) else 1)' "$COMMAND_PATH" "$ROOT/compute_handoff.py"; then
            CLI_ALIAS_NOTE="$COMMAND_PATH is a different symlink and was left unchanged; MCP now launches the current source directly."
        fi
    elif [ -e "$COMMAND_PATH" ]; then
        CLI_ALIAS_NOTE="$COMMAND_PATH already exists and was left unchanged; MCP now launches the current source directly."
    else
        ln -s "$ROOT/compute_handoff.py" "$COMMAND_PATH"
    fi

    SKILL_DIR="$HOME/.codex/skills/compute-handoff"
    if [ -L "$SKILL_DIR" ] || [ -L "$SKILL_DIR/SKILL.md" ]; then
        printf 'Existing Codex skill symlink left unchanged: %s\n' "$SKILL_DIR"
    elif [ ! -e "$SKILL_DIR" ]; then
        mkdir -p "$HOME/.codex/skills"
        cp -R "$ROOT/skills/compute-handoff" "$SKILL_DIR"
        printf 'Installed the Codex compute-handoff skill.\n'
    else
        mkdir -p "$SKILL_DIR"
        if [ -f "$SKILL_DIR/SKILL.md" ] && ! cmp -s "$ROOT/skills/compute-handoff/SKILL.md" "$SKILL_DIR/SKILL.md"; then
            cp "$SKILL_DIR/SKILL.md" "$SKILL_DIR/SKILL.md.backup-$(date -u +%Y%m%dT%H%M%SZ)"
        fi
        cp "$ROOT/skills/compute-handoff/SKILL.md" "$SKILL_DIR/SKILL.md"
        printf 'Updated the Codex compute-handoff skill.\n'
    fi
}

install_mcp_config() {
    python3 - "$HOME/.codex/config.toml" "$HOME/.config/compute-handoff/config.json" "$ROOT/compute_handoff.py" <<'PY'
import json
import os
import pathlib
import re
import sys
import tempfile

config_path = pathlib.Path(sys.argv[1]).expanduser()
if config_path.is_symlink():
    raise SystemExit("Refusing to edit a symlinked Codex config file.")
config_path = config_path.resolve()
relay_config = pathlib.Path(sys.argv[2]).resolve()
source_script = pathlib.Path(sys.argv[3]).resolve()
command = sys.executable
arguments = ["-B", str(source_script), "--config", str(relay_config), "mcp"]
text = config_path.read_text(encoding="utf-8") if config_path.exists() else ""
lines = text.splitlines(keepends=True)
server_name = "compute_relay"
header = re.compile(r'^\s*\[mcp_servers\.(?:compute_relay|"compute_relay")\]\s*(?:#.*)?$')
section_start = next((i for i, line in enumerate(lines) if header.match(line.rstrip("\r\n"))), None)
created = section_start is None
if created:
    if lines and not lines[-1].endswith("\n"):
        lines[-1] += "\n"
    if lines and lines[-1].strip():
        lines.append("\n")
    lines.extend(["[mcp_servers.compute_relay]\n"])
    section_start = len(lines) - 1

def assignment_end(start):
    depth = 0
    quote = None
    escaped = False
    for index in range(start, len(lines)):
        line = lines[index]
        source = line.split("=", 1)[1] if index == start else line
        for char in source:
            if quote:
                if quote == '"' and escaped:
                    escaped = False
                elif quote == '"' and char == "\\":
                    escaped = True
                elif char == quote:
                    quote = None
                continue
            if char == "#":
                break
            if char in ('"', "'"):
                quote = char
            elif char in ("[", "{"):
                depth += 1
            elif char in ("]", "}"):
                depth -= 1
                if depth < 0:
                    raise SystemExit("Invalid TOML array or inline table in Compute Relay MCP config.")
        if depth == 0 and quote is None:
            return index
    raise SystemExit("Incomplete TOML value in Compute Relay MCP config; leaving it unchanged.")

def section_end(start):
    table_header = re.compile(r'^\s*(?:\[\[[^\[\]\r\n]+\]\]|\[[^\[\]\r\n]+\])\s*(?:#.*)?$')
    assignment = re.compile(r'^\s*[A-Za-z0-9_."-]+\s*=')
    index = start + 1
    while index < len(lines):
        candidate = lines[index].rstrip("\r\n")
        if table_header.match(candidate):
            return index
        if assignment.match(candidate):
            index = assignment_end(index) + 1
        else:
            index += 1
    return len(lines)

def set_assignment(name, value):
    start = section_start
    end = section_end(start)
    key_pattern = re.compile(r'^\s*' + re.escape(name) + r'\s*=')
    assignment = next((i for i in range(start + 1, end) if key_pattern.match(lines[i])), None)
    replacement = name + " = " + value + "\n"
    if assignment is None:
        lines.insert(end, replacement)
    else:
        last = assignment_end(assignment)
        lines[assignment:last + 1] = [replacement]

set_assignment("command", json.dumps(command, ensure_ascii=False))
set_assignment("args", json.dumps(arguments, ensure_ascii=False))
if created:
    set_assignment("enabled", "true")
    set_assignment("startup_timeout_sec", "10")
    set_assignment("tool_timeout_sec", "87000")
config_path.parent.mkdir(parents=True, exist_ok=True)
fd, temp_name = tempfile.mkstemp(prefix="config.", dir=str(config_path.parent))
try:
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        stream.writelines(lines)
    os.chmod(temp_name, 0o600)
    os.replace(temp_name, config_path)
finally:
    if os.path.exists(temp_name):
        os.unlink(temp_name)
print(("Added" if created else "Updated") + " Compute Relay MCP command/args in " + str(config_path))
print("Restart Codex to load or reload the Compute Relay status tools.")
PY
}

setup_mac() {
    if [ "$#" -ne 0 ]; then
        fail "Target-based SSH setup is disabled. Pair a Worker in the Compute Relay desktop app using the Relay-only key flow."
    fi
    CONFIG="$HOME/.config/compute-handoff/config.json"
    if [ ! -e "$CONFIG" ]; then
        mkdir -p "$(dirname "$CONFIG")"
        cp "$ROOT/config.example.json" "$CONFIG"
        chmod 600 "$CONFIG"
    fi
    install_mcp_config
    install_cli
    if [ -n "$CLI_ALIAS_NOTE" ]; then
        printf '%s\n' "$CLI_ALIAS_NOTE" >&2
    fi
    printf 'Local Compute Relay CLI installed. Pair and verify a Worker in the desktop app; this script does not connect to a Worker.\n'
}

case "$MODE" in
    worker) setup_worker "$@" ;;
    termux-worker) fail "Termux Worker setup is unavailable during the status-only transport cutover." ;;
    mac) shift; setup_mac "$@" ;;
    browser)
        fail "Browser setup is unavailable during the status-only transport cutover."
        ;;
    -h|--help|help) usage ;;
    *) usage >&2; exit 2 ;;
esac
