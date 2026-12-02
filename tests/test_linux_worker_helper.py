from __future__ import annotations

import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "packaging" / "linux"))
import worker_helper


class LinuxWorkerHelperTests(unittest.TestCase):
    def test_system_service_uses_target_users_home(self):
        unit = worker_helper.service_unit("/opt/Compute Relay/runtime/bin/python3", "/opt/Compute Relay/app/relay_app.py")
        self.assertIn("User=%i", unit)
        self.assertIn("WorkingDirectory=~", unit)
        self.assertNotIn("Environment=HOME=", unit)
        self.assertNotIn("WorkingDirectory=%h", unit)


if __name__ == "__main__":
    unittest.main()
