from __future__ import annotations

import base64
import json
import os
import shutil
import subprocess
import sys
import time
import unittest
from pathlib import Path


CLI = Path(__file__).resolve().parents[1] / "desktop" / "accessibility.py"
SYSTEM_PYTHON = "/usr/bin/python3"


@unittest.skipUnless(sys.platform.startswith("linux") and Path(SYSTEM_PYTHON).exists() and shutil.which("Xvfb"), "Linux AT-SPI and Xvfb required")
class AccessibilityIntegrationTests(unittest.TestCase):
    def test_isolated_accessibility_tree_actions_and_screenshot(self):
        bus = Path(f"/run/user/{os.getuid()}/bus")
        if not bus.exists():
            self.skipTest("active user D-Bus session required")
        modules = subprocess.run([SYSTEM_PYTHON, "-c", "import gi, pyatspi"], capture_output=True)
        if modules.returncode:
            self.skipTest("Python GI and pyatspi required")
        number = next((i for i in range(141, 200) if not Path(f"/tmp/.X11-unix/X{i}").exists()), None)
        if number is None:
            self.skipTest("no free test display")
        env = {**os.environ, "DISPLAY": f":{number}", "DBUS_SESSION_BUS_ADDRESS": f"unix:path={bus}", "NO_AT_BRIDGE": "0"}
        xvfb = subprocess.Popen(["Xvfb", env["DISPLAY"], "-screen", "0", "800x600x24", "-nolisten", "tcp"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        app = None
        try:
            time.sleep(.5)
            self.assertIsNone(xvfb.poll(), xvfb.stderr.read().decode() if xvfb.poll() is not None else "")
            code = '''
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk
window = Gtk.Window(title="Compute Relay isolated accessibility test")
box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
label = Gtk.Label(label="Waiting")
button = Gtk.Button(label="Relay button")
button.connect("clicked", lambda widget: label.set_text("Activated"))
entry = Gtk.Entry()
entry.get_accessible().set_name("Relay entry")
password = Gtk.Entry()
password.set_visibility(False)
password.get_accessible().set_name("Relay password")
for widget in (label, button, entry, password):
    box.pack_start(widget, True, True, 0)
window.add(box)
window.show_all()
Gtk.main()
'''
            app = subprocess.Popen([SYSTEM_PYTHON, "-c", code], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

            def call(request, ok=True):
                completed = subprocess.run([SYSTEM_PYTHON, str(CLI)], input=json.dumps(request), env=env,
                                           capture_output=True, text=True, timeout=12, check=False)
                try:
                    result = json.loads(completed.stdout)
                except json.JSONDecodeError:
                    self.fail(f"invalid CLI output: {completed.stdout!r}; stderr: {completed.stderr!r}")
                self.assertEqual(result["ok"], ok, result)
                return result

            for _ in range(30):
                result = call({"op": "applications"})
                if any(item["pid"] == app.pid for item in result["applications"]):
                    break
                if app.poll() is not None:
                    self.fail(f"test application exited: {app.stderr.read().decode()}")
                time.sleep(.2)
            else:
                self.fail("test application was not exposed by AT-SPI")

            listing = call({"op": "tree", "pid": app.pid, "max_nodes": 100})
            nodes = listing["nodes"]
            button = next(item for item in nodes if item.get("name") == "Relay button")
            entry = next(item for item in nodes if item.get("name") == "Relay entry")
            password = next(item for item in nodes if item.get("name") == "Relay password")
            self.assertIn("click", button["actions"])
            target = {"pid": app.pid, "path": button["path"], "expected_name": button["name"], "expected_role": button["role"]}
            stale = call({"op": "action", **target, "expected_name": "wrong", "action": "click"}, ok=False)
            self.assertIn("target identity changed", stale["error"])
            call({"op": "action", **target, "action": "click"})
            listing = call({"op": "tree", "pid": app.pid, "max_nodes": 100})
            self.assertTrue(any(item.get("name") == "Activated" for item in listing["nodes"]))
            text_target = {"pid": app.pid, "path": entry["path"], "expected_name": entry["name"], "expected_role": entry["role"]}
            call({"op": "set_text", **text_target, "text": "hello from Dell"})
            self.assertEqual(call({"op": "read_text", **text_target})["text"], "hello from Dell")
            password_target = {"pid": app.pid, "path": password["path"], "expected_name": password["name"], "expected_role": password["role"]}
            blocked = call({"op": "set_text", **password_target, "text": "not a password"}, ok=False)
            self.assertIn("password fields", blocked["error"])
            limited = call({"op": "tree", "pid": app.pid, "max_nodes": 1})
            self.assertEqual(len(limited["nodes"]), 1)
            self.assertTrue(limited["truncated"])
            image = call({"op": "screenshot", "max_width": 320})["screenshot"]
            self.assertEqual(image["width"], 320)
            self.assertTrue(base64.b64decode(image["data"]).startswith(b"\xff\xd8"))
        finally:
            if app and app.poll() is None:
                app.terminate()
                app.wait(timeout=5)
            if xvfb.poll() is None:
                xvfb.terminate()
                xvfb.wait(timeout=5)
            if app and app.stderr:
                app.stderr.close()
            if xvfb.stderr:
                xvfb.stderr.close()


if __name__ == "__main__":
    unittest.main()
