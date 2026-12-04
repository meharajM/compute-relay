from __future__ import annotations

import json
from pathlib import Path
import re
import unittest


class PackagingConfigTests(unittest.TestCase):
    def test_extra_python_resources_exclude_bytecode(self):
        package = json.loads((Path(__file__).parents[1] / "desktop-app" / "package.json").read_text())
        resources = {item["from"]: item for item in package["build"]["extraResources"]}
        for source in ("build/python-runtime", "../app", "../skills"):
            with self.subTest(source=source):
                filters = resources[source]["filter"]
                self.assertIn("!**/__pycache__/**", filters)
                self.assertIn("!**/*.pyc", filters)
                self.assertIn("!**/*.pyo", filters)

    def test_worker_credential_sources_and_local_api_routes_are_packaged(self):
        root = Path(__file__).resolve().parents[1]
        package = json.loads((root / "desktop-app" / "package.json").read_text())
        self.assertNotIn("git", package["build"]["deb"]["depends"])
        resources = {item["from"]: item for item in package["build"]["extraResources"]}
        self.assertNotIn("../compute_relay_worker.py", resources)
        self.assertNotIn("../desktop", resources)
        self.assertNotIn("../browser", resources)
        app_resource = resources["../app"]
        self.assertEqual(app_resource["to"], "relay/app")
        self.assertIn("**/*", app_resource["filter"])
        for source in (root / "app").glob("*.py"):
            self.assertNotRegex(
                source.read_text(encoding="utf-8"),
                re.compile(r"^\s*(?:from|import)\s+compute_relay_worker(?:\s|$)", re.MULTILINE),
                f"{source.name} imports the legacy task dispatcher",
            )
        for source in ("worker_credentials.py", "worker_protocol.py"):
            with self.subTest(source=source):
                self.assertTrue((root / "app" / source).is_file())
                self.assertFalse(any(pattern.startswith("!") and source in pattern
                                     for pattern in app_resource["filter"]))

        linux_resources = {item["from"]: item for item in package["build"]["linux"]["extraResources"]}
        self.assertEqual(
            linux_resources["../packaging/linux/worker_helper.py"]["to"],
            "relay/linux_worker_helper.py",
        )
        self.assertNotIn("compute_relay_worker.py", {
            item.get("to", "") for item in package["build"]["extraResources"]
        })
        main = (root / "desktop-app" / "main.js").read_text(encoding="utf-8")
        for route in (
            '["GET /api/worker-credentials", true]',
            '["POST /api/worker-credentials/enroll", true]',
            '["POST /api/worker-credentials/revoke", true]',
            '["POST /api/pair/share-start", true]',
            '["POST /api/pair/fetch-host-key", true]',
            '["POST /api/pair/inspect-host-key", true]',
        ):
            self.assertIn(route, main)


if __name__ == "__main__":
    unittest.main()
