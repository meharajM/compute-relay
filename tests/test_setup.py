from __future__ import annotations

import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class SetupTests(unittest.TestCase):
    def test_mac_setup_refreshes_relay_command_and_args_but_preserves_settings(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            fake_bin = home / "fake-bin"
            fake_bin.mkdir()
            (fake_bin / "python3").symlink_to(sys.executable)
            for name, body in {
                "uname": "#!/bin/sh\nprintf 'Darwin\\n'\n",
                "ssh": "#!/bin/sh\nexit 0\n",
                "ssh-keygen": "#!/bin/sh\nexit 0\n",
                "ssh-keyscan": "#!/bin/sh\nexit 0\n",
            }.items():
                path = fake_bin / name
                path.write_text(body, encoding="utf-8")
                path.chmod(0o755)

            config_dir = home / ".codex"
            config_dir.mkdir()
            cli_dir = home / ".local" / "bin"
            cli_dir.mkdir(parents=True)
            stale_source = home / "old-checkout" / "compute_handoff.py"
            stale_source.parent.mkdir()
            stale_source.write_text("# stale checkout\n", encoding="utf-8")
            cli_alias = cli_dir / "compute-handoff"
            cli_alias.symlink_to(stale_source)
            config_path = config_dir / "config.toml"
            config_path.write_text(
                '[mcp_servers.compute_relay]\n'
                'command = "/stale/compute-handoff" # stale path\n'
                'args = [\n'
                '  "--config",\n'
                '  "/old/config.json",\n'
                '  "browser-mcp",\n'
                ']\n'
                'nested = [\n'
                '  ["keep nested value"],\n'
                ']\n'
                'enabled = false\n'
                'startup_timeout_sec = 3\n'
                'tool_timeout_sec = 99\n'
                'env = { KEEP = "unchanged" }\n'
                '\n[mcp_servers.other]\n'
                'command = "/other/server"\n'
                'args = ["keep"]\n',
                encoding="utf-8",
            )

            env = dict(os.environ, HOME=str(home), PATH=str(fake_bin) + os.pathsep + os.environ.get("PATH", ""))
            result = subprocess.run(
                ["/bin/sh", str(ROOT / "setup.sh"), "mac"],
                env=env, capture_output=True, text=True, check=False,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            text = config_path.read_text(encoding="utf-8")
            command = re.search(r'(?m)^command\s*=\s*(.+)$', text)
            args = re.search(r'(?m)^args\s*=\s*(.+)$', text)
            self.assertIsNotNone(command)
            self.assertIsNotNone(args)
            self.assertEqual(Path(json.loads(command.group(1))).resolve(), Path(sys.executable).resolve())
            self.assertEqual(json.loads(args.group(1)), [
                "-B", str((ROOT / "compute_handoff.py").resolve()), "--config",
                str((home / ".config/compute-handoff/config.json").resolve()), "mcp",
            ])
            for preserved in (
                "enabled = false", "startup_timeout_sec = 3", "tool_timeout_sec = 99",
                'nested = [\n  ["keep nested value"],\n]\n',
                'env = { KEEP = "unchanged" }', '[mcp_servers.other]',
                'command = "/other/server"', 'args = ["keep"]',
            ):
                self.assertIn(preserved, text)
            self.assertNotIn("/stale/compute-handoff", text)
            self.assertNotIn("browser-mcp", text)
            self.assertTrue(cli_alias.is_symlink())
            self.assertEqual(cli_alias.resolve(), stale_source.resolve())
            self.assertIn("MCP now launches the current source directly", result.stderr)

    def test_mac_setup_refuses_symlinked_codex_config_without_changing_target(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            fake_bin = home / "fake-bin"
            fake_bin.mkdir()
            (fake_bin / "python3").symlink_to(sys.executable)
            for name, body in {
                "uname": "#!/bin/sh\nprintf 'Darwin\\n'\n",
                "ssh": "#!/bin/sh\nexit 0\n",
                "ssh-keygen": "#!/bin/sh\nexit 0\n",
                "ssh-keyscan": "#!/bin/sh\nexit 0\n",
            }.items():
                path = fake_bin / name
                path.write_text(body, encoding="utf-8")
                path.chmod(0o755)

            config_dir = home / ".codex"
            config_dir.mkdir()
            target = home / "external-config.toml"
            original = '[mcp_servers.compute_relay]\ncommand = "/untrusted"\n'
            target.write_text(original, encoding="utf-8")
            config_path = config_dir / "config.toml"
            config_path.symlink_to(target)
            env = dict(os.environ, HOME=str(home), PATH=str(fake_bin) + os.pathsep + os.environ.get("PATH", ""))

            result = subprocess.run(
                ["/bin/sh", str(ROOT / "setup.sh"), "mac"],
                env=env, capture_output=True, text=True, check=False,
            )

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Refusing to edit a symlinked Codex config file", result.stderr)
            self.assertTrue(config_path.is_symlink())
            self.assertEqual(target.read_text(encoding="utf-8"), original)

    def test_linux_setup_and_doctor_omit_task_only_dependencies_and_workspace(self):
        setup = (ROOT / "setup.sh").read_text(encoding="utf-8")
        doctor = (ROOT / "doctor.py").read_text(encoding="utf-8")
        self.assertIn("sudo apt-get install -y openssh-server python3", setup)
        for obsolete in ("python3-pyatspi", "gir1.2-atspi-2.0", "python3-gi", "bash", "git"):
            self.assertNotIn(obsolete, setup)
            self.assertNotIn('"' + obsolete + '"', doctor)
        self.assertNotIn('mkdir -p "$HOME/compute-handoff-work"', setup)

    def test_worker_setup_checks_existing_relay_identity_before_apt_and_never_starts_ssh(self):
        setup = (ROOT / "setup.sh").read_text(encoding="utf-8")
        worker_setup = setup.split("setup_worker() {", 1)[1].split("\n}\n\ninstall_cli()", 1)[0]
        identity_guard = worker_setup.index("getent passwd compute-relay")
        self.assertLess(identity_guard, worker_setup.index("sudo apt-get update"))
        self.assertLess(identity_guard, worker_setup.index("sudo apt-get install"))
        self.assertIn("getent group compute-relay", worker_setup)
        self.assertIn('fail "A compute-relay identity already exists', worker_setup)
        self.assertNotIn("systemctl enable --now ssh", worker_setup)

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            fake_bin = root / "bin"
            fake_bin.mkdir()
            os_release = root / "os-release"
            os_release.write_text("ID=ubuntu\nID_LIKE=debian\n", encoding="utf-8")
            script = root / "setup.sh"
            setup = setup.replace("[ -r /etc/os-release ]", '[ -r "$TEST_OS_RELEASE" ]', 1)
            setup = setup.replace(". /etc/os-release", '. "$TEST_OS_RELEASE"', 1)
            script.write_text(setup, encoding="utf-8")
            script.chmod(0o755)
            (fake_bin / "uname").write_text("#!/bin/sh\nprintf 'Linux\\n'\n", encoding="utf-8")
            (fake_bin / "getent").write_text(
                "#!/bin/sh\n"
                "if [ \"$1\" = passwd ] && [ \"$2\" = compute-relay ]; then\n"
                "  printf 'compute-relay:x:999:999:Relay:/var/lib/compute-relay:/bin/sh\\n'\n"
                "  exit 0\n"
                "fi\nexit 2\n",
                encoding="utf-8",
            )
            sudo_log = root / "sudo.log"
            (fake_bin / "sudo").write_text(
                "#!/bin/sh\nprintf '%s\\n' \"$*\" >> \"$SUDO_LOG\"\n",
                encoding="utf-8",
            )
            for command in fake_bin.iterdir():
                command.chmod(0o755)
            env = dict(
                os.environ,
                PATH=str(fake_bin) + os.pathsep + os.environ.get("PATH", ""),
                TEST_OS_RELEASE=str(os_release),
                SUDO_LOG=str(sudo_log),
            )
            result = subprocess.run(
                ["/bin/sh", str(script), "worker"], env=env,
                capture_output=True, text=True, check=False,
            )

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("A compute-relay identity already exists", result.stderr)
            self.assertFalse(sudo_log.exists(), "apt must not run when a Relay identity already exists")


if __name__ == "__main__":
    unittest.main()
