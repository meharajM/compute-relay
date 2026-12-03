#!/usr/bin/env python3
"""Read-only setup checks for a Compute Relay controller or worker."""

import argparse
import getpass
import ipaddress
import json
import os
import pathlib
import re
import shutil
import socket
import subprocess
import sys
import threading
import time


ROOT = pathlib.Path(__file__).resolve().parent
CONFIG = pathlib.Path.home() / ".config/compute-handoff/config.json"
TARGET_RE = re.compile(r"[A-Za-z0-9_.@-]+\Z")


def run(argv, timeout=8, input_text=None):
    try:
        return subprocess.run(argv, input=input_text, capture_output=True, text=True, timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        return subprocess.CompletedProcess(argv, 1, "", str(error))


def report(level, message):
    print(f"[{level}] {message}")


def valid_target(target):
    return isinstance(target, str) and bool(TARGET_RE.fullmatch(target)) and not target.startswith("-")


def ssh_settings(target):
    result = run(["ssh", "-G", "-o", "BatchMode=yes", target])
    if result.returncode:
        raise ValueError(result.stderr.strip() or "could not read SSH configuration")
    settings = {}
    for line in result.stdout.splitlines():
        key, _, value = line.partition(" ")
        if key in ("hostname", "port", "user", "proxycommand", "proxyjump") and key not in settings:
            settings[key] = value.strip()
    try:
        port = int(settings.get("port", "22"))
    except ValueError:
        raise ValueError("SSH configuration has an invalid port")
    if not settings.get("hostname") or not 1 <= port <= 65535:
        raise ValueError("SSH configuration has an invalid hostname or port")
    return settings["hostname"], port, any(settings.get(k, "none").lower() != "none" for k in ("proxycommand", "proxyjump"))


def network_probe(host, port, timeout=5):
    """Bound DNS and connection time; UDP connect only selects the local route."""
    result = {}

    def probe():
        try:
            addresses = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
            deadline = time.monotonic() + timeout
            for family, socktype, protocol, _, address in addresses:
                try:
                    with socket.socket(family, socket.SOCK_DGRAM) as route:
                        route.connect(address)
                        result["local_ip"] = route.getsockname()[0]
                except OSError:
                    pass
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                try:
                    with socket.socket(family, socktype, protocol) as connection:
                        connection.settimeout(remaining)
                        connection.connect(address)
                    result.update(ok=True, remote_ip=address[0])
                    return
                except OSError as error:
                    result["error"] = str(error)
            result.setdefault("error", "no reachable address")
        except OSError as error:
            result["error"] = str(error)

    thread = threading.Thread(target=probe, daemon=True)
    thread.start()
    thread.join(timeout + 1)
    if thread.is_alive():
        return {"ok": False, "local_ip": result.get("local_ip"), "error": "name lookup or connection timed out"}
    return {"ok": False, **result}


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
    missing = [name for name in ("ssh", "python3", "git") if not shutil.which(name)]
    if missing or sys.version_info < (3, 10):
        report("ERROR", "Mac needs Python 3.10+, Git, and OpenSSH; missing: " + (", ".join(missing) or "a supported Python version"))
        return 1

    config = {}
    if config_path.exists():
        try:
            config = json.loads(config_path.read_text(encoding="utf-8"))
            if not isinstance(config, dict):
                raise ValueError("config root is not an object")
        except (OSError, ValueError) as error:
            report("ERROR", f"Cannot read {config_path}: {error}")
            return 1
    target = target or config.get("ssh_host")
    if not valid_target(target):
        report("ERROR", "Provide an SSH alias or Linux username@address, for example: ./doctor.py mac user@192.168.1.42")
        return 1
    report("OK", f"SSH target: {target}")
    configured_port = port_override if port_override is not None else (config.get("ssh_port", 22) if config.get("ssh_host") == target else 22)
    if isinstance(configured_port, bool) or not isinstance(configured_port, int) or not 1 <= configured_port <= 65535:
        report("ERROR", "Configured SSH port must be an integer from 1 to 65535.")
        return 1
    try:
        host, port, proxy = ssh_settings(target)
        if configured_port != 22:
            port = configured_port
    except ValueError as error:
        report("ERROR", str(error))
        return 1

    try:
        address = ipaddress.ip_address(host)
        if not address.is_private and not address.is_loopback:
            report("NOTE", "This is not a private LAN address; check it if the worker is on your local Wi-Fi.")
    except ValueError:
        pass

    if not proxy:
        network = network_probe(host, port)
        if network.get("local_ip"):
            report("OK", "Mac address used for this connection: " + network["local_ip"])
        if not network["ok"]:
            report("ERROR", f"Cannot reach {host} on SSH port {port}: {network.get('error', 'connection failed')}")
            print("Check the worker address, SSH service, Wi-Fi isolation, and firewall. Run ./doctor.py worker on Linux.")
            firewall_hint(network.get("local_ip"), port)
            return 1
        report("OK", f"SSH port {port} is reachable")
        key = fingerprint(host, port)
        if key:
            report("NOTE", "Unverified network ED25519 fingerprint: " + key)
            print("Compare it with the local fingerprint shown by ./doctor.py worker before trusting it.")
        else:
            report("NOTE", "Could not obtain an ED25519 fingerprint; verify the SSH prompt against the worker before accepting it.")
    else:
        report("NOTE", "SSH uses a proxy or jump host; direct port and fingerprint checks are skipped.")

    identity = config.get("identity_file") if config.get("ssh_host") == target else None
    command = ["ssh", "-T", "-p", str(port), "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes", "-o", "ConnectTimeout=5", "-o", "ConnectionAttempts=1"]
    if isinstance(identity, str) and identity:
        command += ["-i", os.path.expanduser(identity), "-o", "IdentitiesOnly=yes"]
    command += [target, "true"]
    auth = run(command, timeout=8)
    error = auth.stderr.lower()
    if "remote host identification has changed" in error or "offending" in error or "revoked" in error:
        report("ERROR", "SSH host key changed or was revoked. Verify the worker identity before updating known_hosts.")
        return 1
    if auth.returncode:
        if "host key verification failed" in error or "host key is known" in error:
            report("NOTE", "SSH host key is not verified. Compare fingerprints, then run setup to confirm it.")
        elif "permission denied" in error:
            report("NOTE", "SSH key login is not ready. Run setup and enter the worker account password when prompted.")
        else:
            report("NOTE", "SSH login is not ready: " + (auth.stderr.strip().splitlines()[-1] if auth.stderr.strip() else "connection failed"))
        if not preflight:
            return 1
    else:
        report("OK", "SSH host key and key-based login are verified")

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
        report("WARN", "Codex MCP entry is missing or disabled; rerun setup and restart Codex.")
    else:
        report("OK", "Codex MCP entry exists; restart Codex after changing it.")
    if config.get("ssh_host") == target:
        status = run([sys.executable, str(ROOT / "compute_handoff.py"), "--config", str(config_path), "status"], timeout=30)
        if status.returncode:
            report("ERROR", "Worker status failed: " + (status.stderr.strip() or "unknown error"))
            return 1
        print(status.stdout.strip())
    else:
        report("NOTE", "Target differs from saved config; run setup before using Compute Relay tools.")
        return 1
    return 1 if mcp_missing else 0


def worker_doctor():
    is_termux = (
        bool(os.environ.get("PREFIX"))
        and (bool(os.environ.get("TERMUX_VERSION")) or pathlib.Path(os.environ["PREFIX"], "etc/ssh/sshd_config").is_file())
    ) or pathlib.Path("/data/data/com.termux/files/usr/etc/ssh/sshd_config").is_file()
    if is_termux:
        return termux_worker_doctor()
    if not sys.platform.startswith("linux"):
        report("ERROR", "Worker checks must run on Linux.")
        return 1
    missing = [name for name in ("python3", "bash", "git", "ssh-keyscan", "ssh-keygen", "systemctl") if not shutil.which(name)]
    if missing:
        report("ERROR", "Missing dependencies: " + ", ".join(missing) + ". Run ./setup.sh worker.")
        return 1
    service = run(["systemctl", "is-active", "ssh"])
    if service.stdout.strip() != "active":
        report("ERROR", "SSH service is not active. Run ./setup.sh worker.")
        return 1
    report("OK", "SSH service is active")
    enabled = run(["systemctl", "is-enabled", "ssh"])
    if enabled.stdout.strip() != "enabled":
        report("WARN", "SSH service may not start automatically; check systemctl is-enabled ssh.")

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
    print(f"On the Mac, use ./setup.sh mac {getpass.getuser()}@WORKER_IP with the reachable address above.")

    listener_ok = True
    if shutil.which("ss"):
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

    key = fingerprint(ips[0]) or fingerprint("127.0.0.1")
    if key:
        report("OK", "Local SSH ED25519 fingerprint: " + key)
        print("Compare this with the Mac's network fingerprint before accepting the SSH host key.")
    else:
        report("WARN", "Could not read an ED25519 host fingerprint from the local SSH service.")

    if shutil.which("ufw"):
        command = ["ufw", "status"] if os.geteuid() == 0 else ["sudo", "-n", "ufw", "status"]
        firewall = run(command) if command[0] != "sudo" or shutil.which("sudo") else None
        if firewall and firewall.returncode == 0:
            status = next((line.strip() for line in firewall.stdout.splitlines() if line.lower().startswith("status:")), "unknown")
            report("NOTE", "UFW " + status)
            if status.lower() == "status: active":
                print("If SSH from the Mac times out, allow its address with: ./setup.sh worker --allow-from MAC_IP")
        else:
            report("NOTE", "UFW status needs permission; run sudo ufw status on this worker.")
    else:
        report("NOTE", "UFW is not installed; another firewall may still be active.")
    accessibility = run(["/usr/bin/python3", "-c", "import pyatspi, gi; gi.require_version('Gdk', '3.0'); from gi.repository import Gdk"])
    if accessibility.returncode == 0:
        report("OK", "Linux accessibility libraries are installed; desktop control also needs an active X11 session.")
    else:
        report("NOTE", "Linux accessibility libraries are missing; rerun ./setup.sh worker.")
    browser = pathlib.Path.home() / ".local/share/compute-relay-browser/relay_browser.py"
    if browser.is_file() and not browser.is_symlink() and shutil.which("firefox"):
        report("OK", "Dedicated Firefox browser bridge is installed.")
    else:
        report("NOTE", "Browser bridge is not installed; install Firefox and run ./setup.sh browser.")
    authorized = pathlib.Path.home() / ".ssh/authorized_keys"
    report("OK" if authorized.is_file() else "NOTE", "Login key file " + ("exists" if authorized.is_file() else "is not present yet; Mac setup can create it") + ": " + str(authorized))
    return 0 if listener_ok else 1


def termux_worker_doctor():
    prefix = pathlib.Path(os.environ["PREFIX"])
    missing = [name for name in ("python3", "bash", "git", "sshd", "ssh-keygen") if not shutil.which(name)]
    if missing:
        report("ERROR", "Missing Termux packages: " + ", ".join(missing) + ". Run ./setup.sh termux-worker.")
        return 1
    host_key = prefix / "etc/ssh/ssh_host_ed25519_key.pub"
    if not host_key.is_file():
        report("ERROR", "Termux SSH host key is missing. Run ./setup.sh termux-worker.")
        return 1
    result = run(["sshd", "-t"])
    if result.returncode:
        report("ERROR", "Termux sshd configuration is invalid: " + (result.stderr.strip() or "sshd -t failed"))
        return 1
    report("OK", "Termux worker packages and sshd configuration are ready (SSH port 8022).")
    key = run(["ssh-keygen", "-lf", str(host_key)])
    if key.returncode == 0:
        parts = key.stdout.split()
        report("OK", "Local SSH ED25519 fingerprint: " + (parts[1] if len(parts) > 1 else key.stdout.strip()))
    battery = run(["termux-battery-status"], timeout=4) if shutil.which("termux-battery-status") else None
    try:
        battery_data = json.loads(battery.stdout) if battery and battery.returncode == 0 else {}
    except ValueError:
        battery_data = {}
    if not isinstance(battery_data.get("percentage"), int) or not isinstance(battery_data.get("status"), str):
        report("WARN", "Battery gating needs the Termux:API companion app and `pkg install termux-api`.")
    else:
        report("OK", "Termux battery reporting is available.")
    report("NOTE", "Android may stop background processes. Start the worker from Termux when you want this device available.")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Check Compute Relay setup without changing keys or firewall rules.")
    parser.add_argument("mode", choices=("mac", "worker"), help="machine to diagnose")
    parser.add_argument("target", nargs="?", help="worker SSH alias or user@host (Mac only)")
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
