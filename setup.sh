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
  ./setup.sh worker [--allow-from MAC_IP]  Install worker dependencies and enable SSH
  ./setup.sh mac [user@host|alias]       Install the Mac CLI; optionally connect to a worker
  ./setup.sh browser                     Install the optional Linux browser bridge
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
    sudo apt-get update
    sudo apt-get install -y openssh-server python3 git bash python3-gi python3-pyatspi gir1.2-atspi-2.0 gir1.2-gtk-3.0
    sudo systemctl enable --now ssh
    mkdir -p "$HOME/compute-handoff-work"
    if [ -n "$ALLOW_FROM" ]; then
        sudo ufw allow proto tcp from "$ALLOW_FROM" to any port 22
    fi
    python3 "$ROOT/doctor.py" worker || fail "worker checks failed; run ./doctor.py worker for details."
    if command -v firefox >/dev/null 2>&1; then
        if ! command -v npm >/dev/null 2>&1; then sudo apt-get install -y npm; fi
        python3 "$ROOT/browser/relay_browser.py" install || fail "browser setup failed; rerun ./setup.sh browser for details."
    else
        printf 'Firefox not found; CLI worker is ready. Install Firefox and run ./setup.sh browser for browser control.\n'
    fi
    printf '\nWorker ready. No Codex process or worker daemon was installed.\n'
    printf 'Use the address and fingerprint above when running Mac setup.\n'
}

install_cli() {
    [ "$(uname -s)" = "Darwin" ] || fail "Mac setup must run on macOS."
    command -v python3 >/dev/null 2>&1 || fail "Python 3 is required. Install it first, then rerun setup."
    command -v ssh >/dev/null 2>&1 || fail "OpenSSH client is required."
    command -v ssh-keygen >/dev/null 2>&1 || fail "OpenSSH ssh-keygen is required."
    command -v git >/dev/null 2>&1 || fail "Git is required. Install it first, then rerun setup."
    python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' || fail "Python 3.10 or newer is required."

    BIN_DIR="$HOME/.local/bin"
    COMMAND_PATH="$BIN_DIR/compute-handoff"
    mkdir -p "$BIN_DIR"
    if [ -L "$COMMAND_PATH" ]; then
        python3 -c 'import os,sys; sys.exit(0 if os.path.samefile(sys.argv[1],sys.argv[2]) else 1)' "$COMMAND_PATH" "$ROOT/compute_handoff.py" || fail "$COMMAND_PATH already points to another file; leaving it unchanged."
    elif [ -e "$COMMAND_PATH" ]; then
        fail "$COMMAND_PATH already exists and is not a symlink; leaving it unchanged."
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
    BROWSER_MODE=$1
    python3 - "$HOME/.codex/config.toml" "$COMMAND_PATH" "$BROWSER_MODE" <<'PY'
import json
import os
import pathlib
import re
import sys
import tempfile

config_path = pathlib.Path(sys.argv[1])
command = sys.argv[2]
browser_enabled = sys.argv[3] == "browser"
if config_path.is_symlink():
    raise SystemExit("Refusing to edit a symlinked Codex config file.")
text = config_path.read_text(encoding="utf-8") if config_path.exists() else ""
servers = [("compute_relay", "mcp", 10, 87000)]
if browser_enabled:
    servers.append(("compute_relay_browser", "browser-mcp", 30, 300))
missing = []
for name, argument, startup, timeout in servers:
    section = re.compile(r'^\s*\[mcp_servers\.(?:' + re.escape(name) + r'|"' + re.escape(name) + r'")\]\s*$', re.MULTILINE)
    if section.search(text):
        print("Existing " + name + " MCP entry left unchanged in " + str(config_path))
        continue
    missing.append(
        "\n[mcp_servers." + name + "]\n"
        "command = " + json.dumps(command) + "\n"
        "args = [" + json.dumps(argument) + "]\n"
        "enabled = true\n"
        "startup_timeout_sec = " + str(startup) + "\n"
        "tool_timeout_sec = " + str(timeout) + "\n"
    )
if missing:
    config_path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix="config.", dir=str(config_path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(text.rstrip() + "\n" + "".join(missing))
        os.chmod(temp_name, 0o600)
        os.replace(temp_name, config_path)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)
    print("Added " + str(len(missing)) + " Compute Relay MCP server(s) to " + str(config_path))
print("Restart Codex to load or reload the Linux workstation tools.")
PY
}

write_config() {
    TARGET=$1
    KEY=$2
    CONFIG="$HOME/.config/compute-handoff/config.json"
    mkdir -p "$(dirname "$CONFIG")"
    python3 - "$CONFIG" "$ROOT/config.example.json" "$TARGET" "$KEY" <<'PY'
import json
import os
import pathlib
import sys
import tempfile

config_path = pathlib.Path(sys.argv[1])
example_path = pathlib.Path(sys.argv[2])
target, identity_file = sys.argv[3:5]
if config_path.is_symlink():
    raise SystemExit("Refusing to replace a symlinked config file.")
if config_path.exists():
    data = json.loads(config_path.read_text(encoding="utf-8"))
else:
    data = json.loads(example_path.read_text(encoding="utf-8"))
existing_host = data.get("ssh_host")
if existing_host not in (None, "dell", target):
    print(f"Updating configured worker from {existing_host!r} to {target!r}.")
data["ssh_host"] = target
data["identity_file"] = identity_file
if data.get("remote_workdir") in (None, "/home/your-user/compute-handoff-work"):
    data["remote_workdir"] = "~/compute-handoff-work"
config_path.parent.mkdir(parents=True, exist_ok=True)
fd, temp_name = tempfile.mkstemp(prefix="config.", dir=str(config_path.parent))
try:
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2)
        stream.write("\n")
    os.chmod(temp_name, 0o600)
    os.replace(temp_name, config_path)
finally:
    if os.path.exists(temp_name):
        os.unlink(temp_name)
print(config_path)
PY
}

setup_mac() {
    [ "$#" -le 2 ] || fail "provide at most one worker address."
    TARGET=${2:-}
    install_cli
    if [ -z "$TARGET" ]; then
        CONFIG="$HOME/.config/compute-handoff/config.json"
        if [ ! -e "$CONFIG" ]; then
            mkdir -p "$(dirname "$CONFIG")"
            cp "$ROOT/config.example.json" "$CONFIG"
            chmod 600 "$CONFIG"
        fi
        printf 'Mac CLI installed. Add ssh_host and remote_workdir in %s to connect a worker.\n' "$CONFIG"
        printf 'Run it with: %s status\n' "$HOME/.local/bin/compute-handoff"
        return
    fi
    case "$TARGET" in
        -*|*[!A-Za-z0-9_.@-]*) fail "worker must be an SSH alias or user@host without spaces." ;;
    esac

    python3 "$ROOT/doctor.py" mac "$TARGET" --preflight || fail "worker preflight failed; run ./doctor.py mac $TARGET for details."

    mkdir -p "$HOME/.ssh"
    chmod 700 "$HOME/.ssh"
    KEY="$HOME/.ssh/id_ed25519"
    if [ ! -f "$KEY" ]; then
        KEY="$HOME/.ssh/compute-handoff_ed25519"
        if [ ! -f "$KEY" ]; then
            ssh-keygen -t ed25519 -C "compute-handoff@$(hostname)" -f "$KEY"
        fi
    fi
    [ -f "$KEY.pub" ] || fail "public key is missing: $KEY.pub"

    if command -v ssh-add >/dev/null 2>&1; then
        ssh-add --apple-use-keychain "$KEY" >/dev/null 2>&1 || ssh-add "$KEY" >/dev/null 2>&1 || true
    fi

    if ! ssh -i "$KEY" -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=5 "$TARGET" true >/dev/null 2>&1; then
        if command -v ssh-copy-id >/dev/null 2>&1; then
            ssh-copy-id -o StrictHostKeyChecking=ask -o ConnectTimeout=7 -o ConnectionAttempts=1 -i "$KEY.pub" "$TARGET" || fail "SSH key installation failed; run ./doctor.py mac $TARGET for details."
        else
            cat "$KEY.pub" | ssh -o StrictHostKeyChecking=ask -o PubkeyAuthentication=no -o PreferredAuthentications=password,keyboard-interactive -o ConnectTimeout=7 "$TARGET" 'umask 077; mkdir -p "$HOME/.ssh"; touch "$HOME/.ssh/authorized_keys"; key=$(cat); grep -qxF "$key" "$HOME/.ssh/authorized_keys" || printf "%s\n" "$key" >> "$HOME/.ssh/authorized_keys"; chmod 700 "$HOME/.ssh"; chmod 600 "$HOME/.ssh/authorized_keys"'
        fi
    fi

    ssh -i "$KEY" -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=7 "$TARGET" 'command -v python3 >/dev/null && command -v git >/dev/null && command -v bash >/dev/null && mkdir -p "$HOME/compute-handoff-work"' || fail "worker setup is incomplete; run ./setup.sh worker on Mint, then rerun this command."
    write_config "$TARGET" "$KEY"
    BROWSER_MODE=
    if ssh -i "$KEY" -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=7 "$TARGET" 'test -f "$HOME/.local/share/compute-relay-browser/relay_browser.py"'; then
        BROWSER_MODE=browser
    else
        printf 'Linux browser bridge is not installed. Run ./setup.sh browser on Linux to enable it.\n'
    fi
    install_mcp_config "$BROWSER_MODE"
    "$HOME/.local/bin/compute-handoff" status
    printf '\nMac controller connected to %s.\n' "$TARGET"
}

case "$MODE" in
    worker) setup_worker "$@" ;;
    mac) setup_mac "$@" ;;
    browser)
        [ "$#" -eq 1 ] || fail "browser setup takes no extra arguments."
        [ "$(uname -s)" = "Linux" ] || fail "browser setup must run on Linux."
        python3 "$ROOT/browser/relay_browser.py" install
        ;;
    -h|--help|help) usage ;;
    *) usage >&2; exit 2 ;;
esac
