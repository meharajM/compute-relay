from __future__ import annotations

import sys
import os
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "packaging" / "linux"))
import worker_helper


class LinuxWorkerHelperTests(unittest.TestCase):
    def test_system_service_uses_target_users_home(self):
        unit = worker_helper.service_unit("/opt/Compute Relay/runtime/bin/python3", "/opt/Compute Relay/app/relay_app.py")
        self.assertIn("User=%i", unit)
        self.assertIn("WorkingDirectory=~", unit)
        self.assertIn("Environment=PYTHONDONTWRITEBYTECODE=1", unit)
        self.assertNotIn("Environment=HOME=", unit)
        self.assertNotIn("WorkingDirectory=%h", unit)

    def test_start_restarts_an_active_service_to_load_updated_worker_code(self):
        commands = []
        completed = subprocess.CompletedProcess(["systemctl"], 0, "", "")
        with patch.dict(os.environ, {"PKEXEC_UID": str(os.getuid())}), \
                patch.object(worker_helper.sys, "argv", ["worker-helper", "start"]), \
                patch.object(worker_helper.os, "geteuid", return_value=0), \
                patch.object(worker_helper, "trusted_install", return_value=(Path("/runtime"), Path("/app"))), \
                patch.object(worker_helper, "install_packages"), \
                patch.object(worker_helper, "prepare_ssh"), \
                patch.object(worker_helper, "install_unit"), \
                patch.object(worker_helper, "run", side_effect=lambda argv: commands.append(argv) or True), \
                patch.object(worker_helper.subprocess, "run", return_value=completed):
            self.assertEqual(worker_helper.main(), None)
        self.assertIn(["/usr/bin/systemctl", "restart", f"compute-relay-worker@{worker_helper.pwd.getpwuid(os.getuid()).pw_name}.service"], commands)


if __name__ == "__main__":
    unittest.main()
