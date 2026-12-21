from __future__ import annotations

import os
from pathlib import Path
import unittest
from unittest.mock import patch

from app import platform_paths


class PlatformPathsTests(unittest.TestCase):
    def test_windows_config_uses_roaming_app_data(self):
        with patch.object(platform_paths, "_is_windows", return_value=True), patch.dict(
                os.environ, {"APPDATA": "/profile/roaming"}):
            self.assertEqual(
                platform_paths.config_path(),
                Path("/profile/roaming") / "Compute Relay" / "config.json",
            )

    def test_windows_ssh_uses_local_app_data(self):
        with patch.object(platform_paths, "_is_windows", return_value=True), patch.dict(
                os.environ, {"LOCALAPPDATA": "/profile/local"}):
            self.assertEqual(
                platform_paths.ssh_directory(),
                Path("/profile/local") / "Compute Relay" / "ssh",
            )

    def test_non_windows_paths_keep_the_existing_contract(self):
        if os.name == "nt":
            self.skipTest("POSIX path contract")
        home = Path.home()
        self.assertEqual(platform_paths.config_directory(), home / ".config" / "compute-handoff")
        self.assertEqual(platform_paths.ssh_directory(),
                         home / ".local" / "share" / "compute-relay" / "ssh")


if __name__ == "__main__":
    unittest.main()
