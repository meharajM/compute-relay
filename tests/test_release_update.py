import hashlib
import io
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

from app import release_update


class DesktopReleaseUpdateTests(unittest.TestCase):
    def setUp(self):
        self.tag = "v0.2.13"
        self.name = "compute-relay-desktop_0.2.13_amd64.deb"
        self.payload = b"package"
        self.asset = {
            "name": self.name,
            "state": "uploaded",
            "digest": "sha256:" + hashlib.sha256(self.payload).hexdigest(),
            "size": len(self.payload),
            "browser_download_url": "https://untrusted.invalid/file",
        }
        self.release = {
            "tag_name": self.tag, "draft": False, "prerelease": False, "assets": [self.asset],
        }

    def test_only_newer_stable_matching_release_is_offered(self):
        update = release_update.select_update(self.release, "0.2.9", "linux")
        self.assertEqual(update["version"], "0.2.13")
        self.assertEqual(
            update["url"], f"https://github.com/meharajM/compute-relay/releases/download/{self.tag}/{self.name}",
        )
        for version in ("0.2.13", "0.2.14", "0.10.0"):
            self.assertIsNone(release_update.select_update(self.release, version, "linux"))
        self.assertIsNone(release_update.select_update({**self.release, "prerelease": True}, "0.2.12", "linux"))
        with self.assertRaisesRegex(RuntimeError, "no verified package"):
            release_update.select_update(self.release, "0.2.12", "mac")
        self.asset["name"] = "Compute.Relay-0.2.13-arm64-mac.zip"
        self.assertTrue(release_update.select_update(self.release, "0.2.12", "mac")["url"].endswith(".zip"))
        self.asset["digest"] = None
        with self.assertRaisesRegex(RuntimeError, "no verified package"):
            release_update.select_update(self.release, "0.2.12", "mac")

    def test_linux_never_installs_a_tampered_download(self):
        update = release_update.select_update(self.release, "0.2.12", "linux")
        with patch.object(release_update, "linux_package_state", return_value=("0.2.12", True)), \
             patch.object(release_update, "latest_update", return_value=update), \
             patch.object(release_update, "open_release_url", return_value=io.BytesIO(b"tainted")), \
             patch.object(release_update.subprocess, "run") as run:
            with self.assertRaisesRegex(RuntimeError, "failed verification"):
                release_update.install_linux_update("0.2.13")
        run.assert_not_called()

    def test_linux_installs_verified_package_and_checks_configured_version(self):
        update = release_update.select_update(self.release, "0.2.12", "linux")

        def install(argv, **kwargs):
            package = Path(argv[-1])
            self.assertEqual(package.read_bytes(), self.payload)
            self.assertEqual(package.parent.stat().st_mode & 0o777, 0o700)
            self.assertIn("--no-remove", argv)
            return subprocess.CompletedProcess(argv, 0)

        with patch.object(release_update, "linux_package_state", side_effect=[
            ("0.2.12", True), ("0.2.12", True), ("0.2.13", True),
        ]), patch.object(release_update, "latest_update", return_value=update), \
             patch.object(release_update, "open_release_url", return_value=io.BytesIO(self.payload)), \
             patch.object(release_update.subprocess, "check_output", side_effect=[
                 "compute-relay-desktop\n", "0.2.13\n", "amd64\n",
             ]), patch.object(release_update.subprocess, "run", side_effect=install) as run:
            self.assertTrue(release_update.install_linux_update("0.2.13"))
        run.assert_called_once()
