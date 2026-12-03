from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import compute_handoff

try:
    import tomllib
except ImportError:
    tomllib = None

from app import relay_app
from app.config_io import atomic_write_json, config_lock, read_json_object


class ConfigIOTests(unittest.TestCase):
    def test_atomic_json_update_keeps_mode_and_unknown_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text('{"custom": {"keep": true}}\n', encoding="utf-8")
            path.chmod(0o640)
            with config_lock(path):
                config = read_json_object(path)
                config["ssh_port"] = 2222
                atomic_write_json(path, config)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), {"custom": {"keep": True}, "ssh_port": 2222})
            self.assertEqual(path.stat().st_mode & 0o777, 0o640)

    def test_symlink_and_malformed_config_are_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "target.json"
            target.write_text('{"keep": true}\n', encoding="utf-8")
            link = root / "link.json"
            link.symlink_to(target)
            with patch.object(relay_app, "CONFIG_PATH", link):
                ok, _ = relay_app.connect_to_worker("dev@192.0.2.2")
            self.assertFalse(ok)
            self.assertEqual(target.read_text(encoding="utf-8"), '{"keep": true}\n')

            malformed = root / "malformed.json"
            malformed.write_text("{not json", encoding="utf-8")
            with patch.object(relay_app, "CONFIG_PATH", malformed):
                ok, _ = relay_app.connect_to_worker("dev@192.0.2.2")
            self.assertFalse(ok)
            self.assertEqual(malformed.read_text(encoding="utf-8"), "{not json")

    def test_connect_updates_target_without_dropping_other_settings(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text(json.dumps({"ssh_host": "old", "recipes": {"keep": {"argv": ["true"]}}, "custom": 7}))
            with patch.object(relay_app, "CONFIG_PATH", path), patch.object(compute_handoff, "request_worker", return_value={"ok": True}) as request:
                ok, message = relay_app.connect_to_worker("dev@192.0.2.2", 2222)
            self.assertTrue(ok)
            self.assertIn("Verified SSH", message)
            self.assertEqual(request.call_args.args[1], {"op": "status"})
            saved = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(saved["ssh_host"], "dev@192.0.2.2")
            self.assertEqual(saved["ssh_port"], 2222)
            self.assertEqual(saved["recipes"], {"keep": {"argv": ["true"]}})
            self.assertEqual(saved["custom"], 7)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_failed_worker_check_keeps_previous_target_and_settings(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            original = {"ssh_host": "working", "ssh_port": 2222, "recipes": {"keep": True}}
            path.write_text(json.dumps(original))
            with patch.object(relay_app, "CONFIG_PATH", path), patch.object(compute_handoff, "request_worker", return_value={"ok": False, "error": "worker unavailable"}):
                ok, message = relay_app.connect_to_worker("new@192.0.2.8")
            self.assertFalse(ok)
            self.assertIn("worker unavailable", message)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), original)


class AgentConfigTests(unittest.TestCase):
    def test_active_worker_tasks_render_task_name_and_goal_without_changing_config(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "config.json"
            original = {"ssh_host": "dev@192.0.2.8", "remote_workdir": "~/work", "custom": {"keep": True}}
            config.write_text(json.dumps(original), encoding="utf-8")
            response = {"ok": True, "tasks": [{
                "metadata": {"task_name": "fix-tests", "project_path": "/work/project", "goal": "Repair failing tests"},
                "status": {"state": "TASK_STATE_WORKING"},
            }]}
            with patch.object(relay_app, "CONFIG_PATH", config), patch.object(compute_handoff, "request_worker", return_value=response):
                tasks = relay_app.active_worker_tasks()
            self.assertEqual(tasks["tasks"], [{
                "title": "fix-tests", "project": "/work/project",
                "description": "Repair failing tests", "state": "Working",
            }])
            self.assertEqual(json.loads(config.read_text(encoding="utf-8")), original)

    def test_antigravity_mcp_update_preserves_existing_fields_and_adds_mcp_mode(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            relay_config = home / ".config" / "compute-handoff" / "config.json"
            relay_config.parent.mkdir(parents=True)
            relay_config.write_text(json.dumps({"ssh_host": "dev@192.0.2.8", "remote_workdir": "~/work"}))
            config = home / ".gemini" / "antigravity" / "mcp_config.json"
            config.parent.mkdir(parents=True)
            config.write_text(json.dumps({"mcpServers": {"other": {"args": ["keep"]}, "compute_relay": {"env": {"keep": "yes"}}}}))
            with patch.dict(os.environ, {"HOME": str(home)}), patch.object(relay_app, "CONFIG_PATH", relay_config), patch.object(relay_app, "AGY_MCP_PATH", config):
                ok, message = relay_app.integrate_agent("antigravity")
            self.assertTrue(ok)
            self.assertIn("MCP server verified", message)
            data = json.loads(config.read_text(encoding="utf-8"))
            entry = data["mcpServers"]["compute_relay"]
            self.assertEqual(entry["args"], [str(relay_app.ROOT / "compute_handoff.py"), "--config", str(relay_config), "mcp"])
            self.assertEqual(entry["command"], relay_app.sys.executable)
            self.assertEqual(entry["env"], {"keep": "yes"})
            self.assertEqual(data["mcpServers"]["other"], {"args": ["keep"]})

    @unittest.skipIf(tomllib is None, "Codex config editing uses the bundled Python 3.11+ runtime")
    def test_codex_toml_repair_preserves_other_settings_and_sections(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            relay_config = home / ".config" / "compute-handoff" / "config.json"
            relay_config.parent.mkdir(parents=True)
            relay_config.write_text(json.dumps({"ssh_host": "dev@192.0.2.8", "remote_workdir": "~/work"}))
            config = home / ".codex" / "config.toml"
            config.parent.mkdir(parents=True)
            config.write_text(
                '[mcp_servers."compute_relay"]\ncommand = "python3"\nargs = [\n  "old.py",\n  "--legacy",\n]\nstartup_timeout_sec = 30\n\n'
                '[mcp_servers.other]\ncommand = "other"\nargs = ["keep"]\n',
                encoding="utf-8",
            )
            with patch.dict(os.environ, {"HOME": str(home)}), patch.object(relay_app, "CONFIG_PATH", relay_config):
                ok, _ = relay_app.integrate_agent("codex")
            self.assertTrue(ok)
            parsed = tomllib.loads(config.read_text(encoding="utf-8"))
            entry = parsed["mcp_servers"]["compute_relay"]
            self.assertEqual(entry["command"], relay_app.sys.executable)
            self.assertEqual(entry["args"], [str(relay_app.ROOT / "compute_handoff.py"), "--config", str(relay_config), "mcp"])
            self.assertEqual(entry["startup_timeout_sec"], 30)
            self.assertEqual(parsed["mcp_servers"]["other"]["args"], ["keep"])

    def test_malformed_mcp_json_is_not_reset(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            relay_config = home / ".config" / "compute-handoff" / "config.json"
            relay_config.parent.mkdir(parents=True)
            relay_config.write_text(json.dumps({"ssh_host": "dev@192.0.2.8", "remote_workdir": "~/work"}))
            config = home / ".gemini" / "antigravity" / "mcp_config.json"
            config.parent.mkdir(parents=True)
            config.write_text("{broken", encoding="utf-8")
            with patch.dict(os.environ, {"HOME": str(home)}), patch.object(relay_app, "CONFIG_PATH", relay_config), patch.object(relay_app, "AGY_MCP_PATH", config):
                with self.assertRaises(ValueError):
                    relay_app.integrate_agent("antigravity")
            self.assertEqual(config.read_text(encoding="utf-8"), "{broken")


if __name__ == "__main__":
    unittest.main()
