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

    def test_connect_requires_verified_saved_relay_identity_and_preserves_config(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            original = {"ssh_host": "192.0.2.2", "ssh_port": 2222,
                        "managed_pairing": True, "pairing_protocol": 1,
                        "recipes": {"keep": {"argv": ["true"]}}, "custom": 7}
            path.write_text(json.dumps(original))
            with patch.object(relay_app, "CONFIG_PATH", path), \
                 patch.object(compute_handoff, "request_worker", return_value={"ok": True, "status": {"platform": "Linux"}}) as request:
                ok, message = relay_app.connect_to_worker("192.0.2.2", 2222)
            self.assertTrue(ok, message)
            self.assertIn("worker.status is available", message)
            self.assertIn("Keep Host running", message)
            self.assertIn("allow local inference on the Worker", message)
            self.assertEqual(request.call_args.args[1], {"op": "status"})
            saved = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(saved, original)

    def test_connect_cannot_switch_to_a_different_or_unpaired_target(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            original = {"ssh_host": "working", "ssh_port": 2222,
                        "managed_pairing": True, "pairing_protocol": 1, "recipes": {"keep": True}}
            path.write_text(json.dumps(original))
            with patch.object(relay_app, "CONFIG_PATH", path), patch.object(compute_handoff, "request_worker") as request:
                ok, message = relay_app.connect_to_worker("192.0.2.8")
            self.assertFalse(ok)
            self.assertIn("Prepare and verify pairing", message)
            request.assert_not_called()
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), original)


class AgentConfigTests(unittest.TestCase):
    def test_unrecognized_existing_compute_relay_entry_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            config = home / ".gemini" / "config" / "mcp_config.json"
            config.parent.mkdir(parents=True)
            original = {"mcpServers": {"compute_relay": {"command": "npx", "args": ["some-other-server"]}}}
            config.write_text(json.dumps(original), encoding="utf-8")
            with patch.dict(os.environ, {"HOME": str(home)}), patch.object(relay_app, "AGY_MCP_PATH", config):
                with self.assertRaisesRegex(ValueError, "belongs to another configuration"):
                    relay_app.integrate_agent("antigravity")
            self.assertEqual(json.loads(config.read_text(encoding="utf-8")), original)
            self.assertTrue((home / ".gemini/config/skills/compute-handoff/SKILL.md").is_file())

    def test_agent_integration_succeeds_without_saved_worker_pairing(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            config = home / ".gemini" / "config" / "mcp_config.json"
            config.parent.mkdir(parents=True)
            config.write_text(json.dumps({"mcpServers": {}}), encoding="utf-8")
            with patch.dict(os.environ, {"HOME": str(home)}), \
                    patch.object(relay_app, "CONFIG_PATH", home / ".config" / "compute-handoff" / "config.json"), \
                    patch.object(relay_app, "AGY_MCP_PATH", config):
                ok, message = relay_app.integrate_agent("antigravity")
            self.assertTrue(ok, message)
            self.assertIn("Local MCP bridge verified (1 available)", message)
            saved = json.loads(config.read_text(encoding="utf-8"))
            self.assertIn("compute_relay", saved["mcpServers"])
            self.assertFalse((home / ".config" / "compute-handoff" / "config.json").exists())

    def test_antigravity_mcp_update_preserves_existing_fields_and_adds_mcp_mode(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            relay_config = home / ".config" / "compute-handoff" / "config.json"
            relay_config.parent.mkdir(parents=True)
            relay_config.write_text(json.dumps({"ssh_host": "dev@192.0.2.8", "remote_workdir": "~/work"}))
            config = home / ".gemini" / "config" / "mcp_config.json"
            config.parent.mkdir(parents=True)
            config.write_text(json.dumps({"mcpServers": {"other": {"args": ["keep"]}, "compute_relay": {
                "command": "python3", "args": ["/old/compute_handoff.py", "mcp"], "env": {"keep": "yes"}
            }}}))
            with patch.dict(os.environ, {"HOME": str(home)}), patch.object(relay_app, "CONFIG_PATH", relay_config), patch.object(relay_app, "AGY_MCP_PATH", config):
                ok, message = relay_app.integrate_agent("antigravity")
            self.assertTrue(ok)
            self.assertIn("Local MCP bridge verified (1 available)", message)
            data = json.loads(config.read_text(encoding="utf-8"))
            entry = data["mcpServers"]["compute_relay"]
            self.assertEqual(entry["args"], ["-B", str(relay_app.ROOT / "compute_handoff.py"), "--config", str(relay_config), "mcp"])
            self.assertEqual(entry["command"], relay_app.sys.executable)
            self.assertEqual(entry["env"], {"keep": "yes"})
            self.assertEqual(data["mcpServers"]["other"], {"args": ["keep"]})
            skill = home / ".gemini" / "config" / "skills" / "compute-handoff" / "SKILL.md"
            self.assertEqual(skill.read_text(encoding="utf-8"), (relay_app.ROOT / "skills" / "compute-handoff" / "SKILL.md").read_text(encoding="utf-8"))

    def test_antigravity_updates_user_owned_symlink_target_and_keeps_link(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            relay_config = home / ".config" / "compute-handoff" / "config.json"
            relay_config.parent.mkdir(parents=True)
            relay_config.write_text(json.dumps({"ssh_host": "dev@192.0.2.8", "remote_workdir": "~/work"}))
            target = home / ".gemini" / "config" / "mcp_config.json"
            target.parent.mkdir(parents=True)
            target.write_text(json.dumps({"mcpServers": {"other": {"keep": True}}}))
            config_link = home / ".gemini" / "antigravity" / "mcp_config.json"
            config_link.parent.mkdir(parents=True)
            config_link.symlink_to(target)
            with patch.dict(os.environ, {"HOME": str(home)}), patch.object(relay_app, "CONFIG_PATH", relay_config), patch.object(relay_app, "AGY_MCP_PATH", config_link):
                ok, _ = relay_app.integrate_agent("antigravity")
            self.assertTrue(ok)
            self.assertTrue(config_link.is_symlink())
            data = json.loads(target.read_text(encoding="utf-8"))
            self.assertEqual(data["mcpServers"]["other"], {"keep": True})
            self.assertIn("compute_relay", data["mcpServers"])

    def test_antigravity_rejects_symlink_target_outside_user_home(self):
        with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryDirectory() as outside:
            home, outside = Path(directory), Path(outside)
            relay_config = home / ".config" / "compute-handoff" / "config.json"
            relay_config.parent.mkdir(parents=True)
            relay_config.write_text(json.dumps({"ssh_host": "dev@192.0.2.8", "remote_workdir": "~/work"}))
            target = outside / "mcp_config.json"
            target.write_text('{"preserve": true}')
            config_link = home / ".gemini" / "antigravity" / "mcp_config.json"
            config_link.parent.mkdir(parents=True)
            config_link.symlink_to(target)
            with patch.dict(os.environ, {"HOME": str(home)}), patch.object(relay_app, "CONFIG_PATH", relay_config), patch.object(relay_app, "AGY_MCP_PATH", config_link):
                with self.assertRaisesRegex(ValueError, "outside the user home"):
                    relay_app.integrate_agent("antigravity")
            self.assertEqual(target.read_text(encoding="utf-8"), '{"preserve": true}')

    def test_failed_skill_install_does_not_partially_register_mcp(self):
        with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryDirectory() as outside:
            home, outside = Path(directory), Path(outside)
            config = home / ".gemini" / "config" / "mcp_config.json"
            config.parent.mkdir(parents=True)
            original = {"mcpServers": {"other": {"keep": True}}}
            config.write_text(json.dumps(original), encoding="utf-8")
            skills = home / ".gemini" / "config" / "skills"
            skills.mkdir(parents=True)
            (skills / "compute-handoff").symlink_to(outside)
            with patch.dict(os.environ, {"HOME": str(home)}), \
                 patch.object(relay_app, "AGY_MCP_PATH", config):
                with self.assertRaisesRegex(ValueError, "outside the user home"):
                    relay_app.integrate_agent("antigravity")
            self.assertEqual(json.loads(config.read_text(encoding="utf-8")), original)

    def test_opencode_skill_symlink_updates_shared_user_skill(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            relay_config = home / ".config" / "compute-handoff" / "config.json"
            relay_config.parent.mkdir(parents=True)
            relay_config.write_text(json.dumps({"ssh_host": "dev@192.0.2.8", "remote_workdir": "~/work"}))
            shared_skill = home / ".codex" / "skills" / "compute-handoff"
            shared_skill.mkdir(parents=True)
            (shared_skill / "SKILL.md").write_text("old skill", encoding="utf-8")
            opencode_skill = home / ".config" / "opencode" / "skills" / "compute-handoff"
            opencode_skill.parent.mkdir(parents=True)
            opencode_skill.symlink_to(shared_skill)
            opencode_config = home / ".config" / "opencode" / "opencode.json"
            opencode_config.parent.mkdir(parents=True, exist_ok=True)
            opencode_config.write_text(json.dumps({"mcp": {
                "compute_relay": {"command": ["python3", "/old/compute_handoff.py", "mcp"], "enabled": True},
                "other": {"command": ["other"]}, "timeout": 30000,
            }}))
            with patch.dict(os.environ, {"HOME": str(home)}), patch.object(relay_app, "CONFIG_PATH", relay_config):
                ok, _ = relay_app.integrate_agent("opencode")
            self.assertTrue(ok)
            self.assertTrue(opencode_skill.is_symlink())
            self.assertEqual((shared_skill / "SKILL.md").read_text(encoding="utf-8"), (relay_app.ROOT / "skills" / "compute-handoff" / "SKILL.md").read_text(encoding="utf-8"))
            config = json.loads(opencode_config.read_text(encoding="utf-8"))
            relay = config["mcp"]["servers"]["compute_relay"]
            self.assertEqual(relay["type"], "local")
            self.assertEqual(relay["command"], [relay_app.sys.executable, "-B", str(relay_app.ROOT / "compute_handoff.py"), "--config", str(relay_config), "mcp"])
            self.assertFalse(relay["disabled"])
            self.assertNotIn("enabled", relay)
            self.assertEqual(config["mcp"]["other"], {"command": ["other"]})
            self.assertEqual(config["mcp"]["timeout"], 30000)

    def test_opencode_conflicts_preserve_config_and_skill(self):
        for entries in (
            {"compute_relay": {"url": "https://example.org", "type": "remote"}},
            {"compute_relay": {}},
            {"compute_relay": {"command": ["python3", "/old/compute_handoff.py", "mcp"]},
             "servers": {"compute_relay": {"command": ["other"]}}},
        ):
            with self.subTest(entries=entries), tempfile.TemporaryDirectory() as directory:
                home = Path(directory)
                relay_config = home / "relay.json"
                relay_config.write_text(json.dumps({"ssh_host": "dev@192.0.2.8", "remote_workdir": "~/work"}))
                cfg = home / ".config" / "opencode" / "opencode.json"
                cfg.parent.mkdir(parents=True)
                original = json.dumps({"mcp": entries})
                cfg.write_text(original)
                skill = cfg.parent / "skills" / "compute-handoff" / "SKILL.md"
                skill.parent.mkdir(parents=True)
                skill.write_text("existing skill")
                with patch.dict(os.environ, {"HOME": str(home)}), patch.object(relay_app, "CONFIG_PATH", relay_config):
                    with self.assertRaises(ValueError):
                        relay_app.integrate_agent("opencode")
                self.assertEqual(cfg.read_text(), original)
                self.assertEqual(skill.read_text(), "existing skill")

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
                '[mcp_servers."compute_relay"]\ncommand = "python3"\nargs = [\n  "/old/compute_handoff.py",\n  "mcp",\n]\nstartup_timeout_sec = 30\n\n'
                '[mcp_servers.other]\ncommand = "other"\nargs = ["keep"]\n',
                encoding="utf-8",
            )
            with patch.dict(os.environ, {"HOME": str(home)}), patch.object(relay_app, "CONFIG_PATH", relay_config):
                ok, _ = relay_app.integrate_agent("codex")
            self.assertTrue(ok)
            parsed = tomllib.loads(config.read_text(encoding="utf-8"))
            entry = parsed["mcp_servers"]["compute_relay"]
            self.assertEqual(entry["command"], relay_app.sys.executable)
            self.assertEqual(entry["args"], ["-B", str(relay_app.ROOT / "compute_handoff.py"), "--config", str(relay_config), "mcp"])
            self.assertEqual(entry["startup_timeout_sec"], 30)
            self.assertEqual(parsed["mcp_servers"]["other"]["args"], ["keep"])

    def test_malformed_mcp_json_is_not_reset(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            relay_config = home / ".config" / "compute-handoff" / "config.json"
            relay_config.parent.mkdir(parents=True)
            relay_config.write_text(json.dumps({"ssh_host": "dev@192.0.2.8", "remote_workdir": "~/work"}))
            config = home / ".gemini" / "config" / "mcp_config.json"
            config.parent.mkdir(parents=True)
            config.write_text("{broken", encoding="utf-8")
            with patch.dict(os.environ, {"HOME": str(home)}), patch.object(relay_app, "CONFIG_PATH", relay_config), patch.object(relay_app, "AGY_MCP_PATH", config):
                with self.assertRaises(ValueError):
                    relay_app.integrate_agent("antigravity")
            self.assertEqual(config.read_text(encoding="utf-8"), "{broken")

    def test_vscode_copilot_config_uses_portable_global_path(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            relay_config = home / ".config" / "compute-handoff" / "config.json"
            relay_config.parent.mkdir(parents=True)
            relay_config.write_text(json.dumps({"ssh_host": "dev@192.0.2.8", "remote_workdir": "~/work"}))
            copilot_home = home / "copilot-home"
            config = copilot_home / "mcp-config.json"
            config.parent.mkdir(parents=True)
            config.write_text(json.dumps({"mcpServers": {"other": {"command": "keep"}}, "custom": []}))
            with patch.dict(os.environ, {"HOME": str(home), "COPILOT_HOME": str(copilot_home)}), patch.object(relay_app, "CONFIG_PATH", relay_config), patch.object(relay_app.platform, "system", return_value="Linux"):
                ok, _ = relay_app.integrate_agent("vscode")
            self.assertTrue(ok)
            skill = copilot_home / "skills" / "compute-handoff" / "SKILL.md"
            self.assertEqual(skill.read_text(encoding="utf-8"), (relay_app.ROOT / "skills" / "compute-handoff" / "SKILL.md").read_text(encoding="utf-8"))
            data = json.loads(config.read_text(encoding="utf-8"))
            entry = data["mcpServers"]["compute_relay"]
            self.assertEqual(entry["type"], "stdio")
            self.assertEqual(entry["args"], ["-B", str(relay_app.ROOT / "compute_handoff.py"), "--config", str(relay_config), "mcp"])
            self.assertEqual(data["mcpServers"]["other"], {"command": "keep"})
            self.assertEqual(data["custom"], [])
            self.assertFalse((home / ".config" / "Code" / "User" / "mcp.json").exists())


if __name__ == "__main__":
    unittest.main()
