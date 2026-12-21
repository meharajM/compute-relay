import subprocess
import unittest
from unittest.mock import patch

from app import setup_checks as checks


class SetupChecksTests(unittest.TestCase):
    def setUp(self):
        def mock(target, **kwargs):
            p = patch.object(*target, **kwargs)
            self.addCleanup(p.stop)
            return p.start()

        mock((checks.sys, "platform"), new="linux")
        self.which = mock((checks.shutil, "which"), side_effect=lambda name: name)
        self.pkexec = mock((checks, "_trusted_pkexec"), return_value=True)
        self.read = mock((checks.Path, "read_text"), return_value="cpu memory pids")
        self.ai = mock((checks, "check_ai_readiness"), return_value={
            "status": "models_available", "model_count": 1,
        })
        self.build = mock((checks, "inspect_build"), return_value={"verified": True})
        self.responses = {
            "--version": (0, b"bubblewrap 0.9.0\n"),
            "is-system-running": (0, b"running\n"),
            "is-active": (0, b"inactive\ninactive\nactive\n"),
        }

        def run(argv, **kwargs):
            self.assertGreater(kwargs["timeout"], 0)
            return subprocess.CompletedProcess(argv, *self.responses[argv[1]])

        self.run_command = mock((checks.subprocess, "run"), side_effect=run)

    def states(self, role="worker"):
        result = checks.inspect_setup(role)
        self.assertEqual(set(result), {"role", "components"})
        self.assertEqual(result["role"], role)
        states = {}
        for item in result["components"]:
            self.assertEqual(set(item), {"id", "state", "detail", "required"})
            self.assertIs(item["required"], role != "ai" and item["id"] != "ai_inventory")
            self.assertTrue(item["detail"])
            self.assertNotIn(item["id"], states)
            states[item["id"]] = item["state"]
        return states

    def test_host(self):
        root = checks.Path(checks.__file__).resolve().parents[1] / "runtime"
        with patch.object(checks.sys, "prefix", str(root)):
            with patch.object(checks.sys, "version_info", (3, 11)):
                self.assertEqual(self.states("host"), {
                    "build_resources": "consistent", "bundled_runtime": "ready", "ssh": "ready",
                })
            with patch.object(checks.sys, "version_info", (3, 10)):
                self.assertEqual(self.states("host")["bundled_runtime"], "incompatible")
        self.which.side_effect = lambda name: None
        self.assertEqual(self.states("host"), {
            "build_resources": "consistent", "bundled_runtime": "missing", "ssh": "missing",
        })
        self.run_command.assert_not_called()

    def test_windows_host_uses_the_root_python_executable(self):
        root = checks.Path(checks.__file__).resolve().parents[1] / "runtime"
        with patch.object(checks.sys, "platform", "win32"), \
                patch.object(checks.sys, "prefix", str(root)), \
                patch.object(checks.sys, "version_info", (3, 11)):
            self.assertEqual(self.states("host")["bundled_runtime"], "ready")
        self.which.assert_any_call(str(root / "python.exe"))

    def test_optional_ai_only_discovers_executable(self):
        self.assertEqual(self.states("ai"), {"magnitude": "ready"})
        self.which.side_effect = lambda name: None
        self.assertEqual(self.states("ai"), {"magnitude": "missing"})
        self.run_command.assert_not_called()
        self.read.assert_not_called()

    def test_worker_socket_activation(self):
        ids = ("sshd", "bwrap", "systemd", "cgroup_v2", "pkexec",
               "avahi-browse", "avahi-publish-service")
        self.assertEqual(self.states(), {
            **dict.fromkeys(ids, "ready"), "build_resources": "consistent", "ai_inventory": "available",
        })

    def test_broken_pkexec_is_not_ready(self):
        self.pkexec.return_value = False
        self.assertEqual(self.states()["pkexec"], "incompatible")

    def test_unverified_build_is_reported_without_claiming_identity(self):
        self.build.return_value = {"verified": False, "status": "missing"}
        self.assertEqual(self.states("host")["build_resources"], "unverified")

    def test_ai_inventory_is_optional_and_does_not_certify_generation(self):
        for status, expected in (("unavailable", "unavailable"), ("empty_inventory", "empty")):
            self.ai.return_value = {"status": status, "model_count": None}
            self.assertEqual(self.states()["ai_inventory"], expected)

    def test_missing_tools(self):
        self.which.side_effect = lambda name: None
        self.read.side_effect = FileNotFoundError
        self.pkexec.return_value = False
        self.assertEqual(set(self.states().values()), {"missing", "incompatible", "available", "consistent"})
        self.run_command.assert_not_called()

    def test_stopped_services(self):
        self.responses["is-active"] = (3, b"inactive\nfailed\ninactive\n")
        self.responses["is-system-running"] = (1, b"offline")
        states = self.states()
        self.assertEqual(states["sshd"], "stopped")
        self.assertEqual(states["systemd"], "stopped")

    def test_exact_version_and_controllers(self):
        self.read.return_value = "cpu pids"
        for version in (b"0.8.0", b"0.10.0"):
            self.responses["--version"] = (0, b"bubblewrap " + version)
            states = self.states()
            self.assertEqual(states["bwrap"], "incompatible")
            self.assertEqual(states["cgroup_v2"], "incompatible")

    def test_failed_probes_are_independent(self):
        self.run_command.side_effect = subprocess.TimeoutExpired("probe", 3)
        self.read.side_effect = PermissionError
        states = self.states()
        for name in ("sshd", "systemd", "bwrap", "cgroup_v2"):
            self.assertEqual(states[name], "unknown")
        self.assertEqual(states["pkexec"], "ready")

    def test_unsupported_platform_and_role(self):
        with patch.object(checks.sys, "platform", "darwin"):
            self.assertEqual(self.states(), {"build_resources": "consistent", "linux": "incompatible"})
        with self.assertRaises(ValueError):
            checks.inspect_setup("other")
        self.which.assert_not_called()
