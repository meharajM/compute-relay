#!/usr/bin/env python3
"""Read-only setup checks for a Compute Relay controller or worker."""

import argparse
import ipaddress
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys


ROOT = pathlib.Path(__file__).resolve().parent
CONFIG = pathlib.Path.home() / ".config/compute-handoff/config.json"


def run(argv, timeout=8, input_text=None):
    try:
        return subprocess.run(argv, input=input_text, capture_output=True, text=True, timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        return subprocess.CompletedProcess(argv, 1, "", str(error))


def report(level, message):
    print(f"[{level}] {message}")


def fingerprint(host, port=22):
    if not shutil.which("ssh-keyscan") or not shutil.which("ssh-keygen"):
        return None
    scan = run(["ssh-keyscan", "-T", "4", "-p", str(port), "-t", "ed25519", host], timeout=6)
    if scan.returncode or not scan.stdout.strip():
        return None
    result = run(["ssh-keygen", "-lf", "-"], input_text=scan.stdout)
    match = re.search(r"\bSHA256:[A-Za-z0-9+/]+", result.stdout)
    return match.group(0) if result.returncode == 0 and match else None


def firewall_hint(local_ip, port):
    try:
        ip = ipaddress.ip_address(local_ip)
        if ip.version != 4 or ip.is_loopback:
            return
    except ValueError:
        return
    print("If the worker uses UFW and blocks this Mac, run on the worker:")
    print(f"  sudo ufw allow proto tcp from {ip} to any port {port}")


def mac_doctor(target, config_path=CONFIG, preflight=False, port_override=None):
    if sys.platform != "darwin":
        report("ERROR", "Mac checks must run on macOS.")
        return 1
    missing = [name for name in ("ssh", "python3") if not shutil.which(name)]
    if missing or sys.version_info < (3, 10):
        report("ERROR", "Mac needs Python 3.10+ and OpenSSH; missing: " + (", ".join(missing) or "a supported Python version"))
        return 1

    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
        if not isinstance(config, dict):
            raise ValueError("config root is not an object")
    except (OSError, ValueError) as error:
        report("ERROR", f"Cannot read {config_path}: {error}")
        return 1

    saved_host = config.get("ssh_host")
    if target is not None and target != saved_host:
        report("ERROR", "The requested target is not the saved Relay pairing. Pair through the Host app first.")
        return 1
    try:
        from app.pairing import _host_name
        _host_name(saved_host)
    except (ImportError, ValueError):
        report("ERROR", "Saved Worker address is invalid. Pair through the Host app first.")
        return 1
    port = config.get("ssh_port", 22)
    if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
        report("ERROR", "Saved Worker SSH port is invalid.")
        return 1
    if port_override is not None and port_override != port:
        report("ERROR", "The requested port does not match the saved Relay pairing.")
        return 1
    if config.get("managed_pairing") is not True or type(config.get("pairing_protocol")) is not int or config.get("pairing_protocol") != 1:
        report("ERROR", "No verified Relay-managed Worker pairing is saved. Pair through the Host app first.")
        return 1

    status = run([sys.executable, str(ROOT / "compute_handoff.py"), "--config", str(config_path), "status"], timeout=30)
    if status.returncode:
        report("ERROR", "Saved Relay worker.status check failed: " + (status.stderr.strip() or "transport unavailable"))
        return 1
    report("OK", "Relay-only identity and aggregate worker.status verified")
    print(status.stdout.strip())
    if preflight:
        return 0

    codex_config = pathlib.Path.home() / ".codex/config.toml"
    try:
        text = codex_config.read_text(encoding="utf-8")
    except OSError:
        text = ""
    entry = re.search(r'^\s*\[mcp_servers\.(?:compute_relay|"compute_relay")\]\s*$(.*?)(?=^\s*\[|\Z)', text, re.M | re.S)
    mcp_missing = not entry or bool(re.search(r'^\s*enabled\s*=\s*false\b', entry.group(1), re.M))
    if mcp_missing:
        report("WARN", "Codex MCP entry is missing or disabled; rerun local integration and restart Codex.")
    else:
        report("OK", "Codex MCP entry exists; restart Codex after changing it.")
    return 1 if mcp_missing else 0


def worker_doctor():
    is_termux = (
        bool(os.environ.get("PREFIX"))
        and (bool(os.environ.get("TERMUX_VERSION")) or pathlib.Path(os.environ["PREFIX"], "etc/ssh/sshd_config").is_file())
    ) or pathlib.Path("/data/data/com.termux/files/usr/etc/ssh/sshd_config").is_file()
    if is_termux:
        report("ERROR", "Termux Workers are unavailable during the status-only transport cutover.")
        return 1
    if not sys.platform.startswith("linux"):
        report("ERROR", "Worker checks must run on Linux.")
        return 1
    missing = [name for name in ("python3", "ssh-keyscan", "ssh-keygen", "systemctl") if not shutil.which(name)]
    if missing:
        report("ERROR", "Missing dependencies: " + ", ".join(missing) + ". Run ./setup.sh worker.")
        return 1
    service = run(["systemctl", "is-active", "ssh"])
    service_active = service.returncode == 0 and service.stdout.strip() == "active"
    if service_active:
        report("OK", "SSH service is active")
        enabled = run(["systemctl", "is-enabled", "ssh"])
        if enabled.stdout.strip() != "enabled":
            report("WARN", "SSH service may not start automatically; check systemctl is-enabled ssh.")
    else:
        service_state = service.stdout.strip() or "not active"
        report("NOTE", f"SSH service is {service_state}; Start Worker in the Compute Relay app to apply its SSH policy before starting the service.")

    addresses = run(["hostname", "-I"]).stdout.split()
    ips = []
    for value in addresses:
        try:
            ip = ipaddress.ip_address(value)
            if ip.version == 4 and not ip.is_loopback and not ip.is_link_local:
                ips.append(str(ip))
        except ValueError:
            pass
    if not ips:
        report("ERROR", "No usable IPv4 address found. Connect the worker to the network.")
        return 1
    default_ip = None
    if shutil.which("ip"):
        route = run(["ip", "-4", "route", "get", "1.1.1.1"])
        match = re.search(r"\bsrc\s+(\S+)", route.stdout)
        if match and match.group(1) in ips:
            ips.remove(match.group(1))
            ips.insert(0, match.group(1))
            default_ip = match.group(1)
    report("OK", "Worker IPv4 address(es): " + ", ".join(ips))
    if default_ip:
        print("Default-route address: " + default_ip)
    print("On the Host, pair in the Compute Relay desktop app using this address and the Worker-local key approval screen.")

    listener_ok = True
    if not service_active:
        report("NOTE", "SSH listener and fingerprint checks are deferred until the Compute Relay app applies its policy and starts SSH.")
    elif shutil.which("ss"):
        listening = run(["ss", "-H", "-ltn", "( sport = :22 )"])
        rows = [line.split() for line in listening.stdout.splitlines() if len(line.split()) >= 4]
        local = [row[3] for row in rows]
        if listening.returncode or not local:
            report("WARN", "No SSH listener found on port 22; check for a custom SSH port.")
            listener_ok = False
        elif all(address.startswith(("127.", "[::1]:")) for address in local):
            report("WARN", "SSH appears to listen only on loopback; check the server ListenAddress setting.")
            listener_ok = False
        else:
            report("OK", "Port 22 listener(s): " + ", ".join(local))
    else:
        report("WARN", "Cannot check listening ports because ss is unavailable.")

    if service_active:
        key = fingerprint(ips[0]) or fingerprint("127.0.0.1")
        if key:
            report("OK", "Local SSH ED25519 fingerprint: " + key)
            print("Compare this with the Host app before preparing a Relay-only pairing.")
        else:
            report("WARN", "Could not read an ED25519 host fingerprint from the local SSH service.")

    if shutil.which("ufw"):
        command = ["ufw", "status"] if os.geteuid() == 0 else ["sudo", "-n", "ufw", "status"]
        firewall = run(command) if command[0] != "sudo" or shutil.which("sudo") else None
        if firewall and firewall.returncode == 0:
            status = next((line.strip() for line in firewall.stdout.splitlines() if line.lower().startswith("status:")), "unknown")
            report("NOTE", "UFW " + status)
            if status.lower() == "status: active":
                print("If the Host cannot connect, review the firewall rule for the Worker's SSH port.")
        else:
            report("NOTE", "UFW status needs permission; run sudo ufw status on this worker.")
    else:
        report("NOTE", "UFW is not installed; another firewall may still be active.")
    report("NOTE", "Task, browser, process, GPU, model, Git, and A2A capabilities remain unavailable.")
    return 0 if listener_ok else 1


def main():
    parser = argparse.ArgumentParser(description="Check Compute Relay setup without changing keys or firewall rules.")
    parser.add_argument("mode", choices=("mac", "worker"), help="machine to diagnose")
    parser.add_argument("target", nargs="?", help="saved Worker hostname or IP; must already be Relay-paired (Mac only)")
    parser.add_argument("--config", type=pathlib.Path, default=CONFIG, help="Mac controller config path")
    parser.add_argument("--port", type=int, help="SSH port override")
    parser.add_argument("--preflight", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.mode == "worker":
        if args.target or args.preflight:
            parser.error("target and --preflight are only for Mac checks")
        return worker_doctor()
    return mac_doctor(args.target, args.config.expanduser(), args.preflight, args.port)


if __name__ == "__main__":
    raise SystemExit(main())
