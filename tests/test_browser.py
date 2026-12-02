from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import mock_open, patch

from browser import relay_browser


class BrowserBridgeTests(unittest.TestCase):
    def test_managed_root_refuses_unmanaged_and_symlinked_directories(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "browser"
            root.mkdir(mode=0o700)
            (root / "keep").write_text("unchanged", encoding="utf-8")
            with patch.object(relay_browser, "ROOT", root):
                with self.assertRaisesRegex(RuntimeError, "not managed"):
                    relay_browser.managed_root()
            self.assertEqual((root / "keep").read_text(encoding="utf-8"), "unchanged")
            alias = Path(temp) / "alias"
            alias.symlink_to(root, target_is_directory=True)
            with patch.object(relay_browser, "ROOT", alias):
                with self.assertRaisesRegex(RuntimeError, "symlink"):
                    relay_browser.managed_root()

    def test_resource_gate_rejects_low_memory(self):
        with patch("builtins.open", mock_open(read_data="MemAvailable: 500 kB\n")), \
             patch.object(relay_browser.shutil, "disk_usage") as disk:
            self.assertIn("memory", relay_browser.resource_problem("/tmp"))
            disk.assert_not_called()

    @unittest.skipUnless(sys.platform == "linux", "the browser bridge only runs on Linux")
    def test_profile_symlink_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "managed"
            with patch.object(relay_browser, "ROOT", root), \
                 patch.object(relay_browser, "resource_problem", return_value=None), \
                 patch.object(relay_browser, "verify_runtime", return_value=(Path("/bin/true"), Path("/bin/true"))):
                relay_browser.managed_root()
                (root / "profile").symlink_to(Path(temp), target_is_directory=True)
                with self.assertRaisesRegex(RuntimeError, "profile is a symlink"):
                    relay_browser.serve()

    @unittest.skipUnless(sys.platform == "linux", "the browser bridge only runs on Linux")
    def test_nested_firefox_profile_symlink_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "managed"
            with patch.object(relay_browser, "ROOT", root), \
                 patch.object(relay_browser, "resource_problem", return_value=None), \
                 patch.object(relay_browser, "verify_runtime", return_value=(Path("/bin/true"), Path("/bin/true"))):
                relay_browser.managed_root()
                (root / "profile").mkdir(mode=0o700)
                (root / "profile" / "firefox_mcp_profile").symlink_to(Path(temp), target_is_directory=True)
                with self.assertRaisesRegex(RuntimeError, "Firefox MCP profile is a symlink"):
                    relay_browser.serve()

    @unittest.skipUnless(sys.platform == "linux", "the browser bridge only runs on Linux")
    def test_stdio_server_preserves_protocol_and_closes_on_eof(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "managed"
            server = Path(temp) / "fake_server.py"
            server.write_text("import sys\nsys.stderr.write('visit https://example.com/?token=secret\\n')\nfor line in sys.stdin: print(line, end='', flush=True)\n", encoding="utf-8")
            code = (
                "from pathlib import Path; import sys; "
                "from browser import relay_browser as b; "
                "b.ROOT=Path(sys.argv[1]); "
                "b.resource_problem=lambda path: None; "
                "b.verify_runtime=lambda path: (Path(sys.executable), Path(sys.argv[2])); "
                "raise SystemExit(b.serve())"
            )
            payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "ping"}) + "\n"
            result = subprocess.run([sys.executable, "-c", code, str(root), str(server)], input=payload,
                                    text=True, capture_output=True, timeout=15, check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout), json.loads(payload))
            self.assertIn("[URL redacted]", result.stderr)
            self.assertNotIn("token=secret", result.stderr)
            self.assertEqual((root / "profile").stat().st_mode & 0o777, 0o700)

    def test_stop_group_still_signals_descendants_after_leader_exits(self):
        from types import SimpleNamespace
        process = SimpleNamespace(pid=424242, poll=lambda: 0, wait=lambda timeout: 0)
        with patch.object(relay_browser.os, "killpg") as signal_group:
            relay_browser.stop_group(process)
        signal_group.assert_called_once_with(424242, relay_browser.signal.SIGTERM)

    def test_stop_group_targets_only_own_subprocess(self):
        owned = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"], start_new_session=True)
        unrelated = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"], start_new_session=True)
        try:
            relay_browser.stop_group(owned)
            self.assertIsNotNone(owned.poll())
            self.assertIsNone(unrelated.poll())
        finally:
            relay_browser.stop_group(owned)
            relay_browser.stop_group(unrelated)


if __name__ == "__main__":
    unittest.main()
