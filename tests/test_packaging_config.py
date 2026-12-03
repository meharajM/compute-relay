from __future__ import annotations

import json
from pathlib import Path
import unittest


class PackagingConfigTests(unittest.TestCase):
    def test_extra_python_resources_exclude_bytecode(self):
        package = json.loads((Path(__file__).parents[1] / "desktop-app" / "package.json").read_text())
        resources = {item["from"]: item for item in package["build"]["extraResources"]}
        for source in ("build/python-runtime", "../app", "../desktop", "../browser", "../skills"):
            with self.subTest(source=source):
                filters = resources[source]["filter"]
                self.assertIn("!**/__pycache__/**", filters)
                self.assertIn("!**/*.pyc", filters)
                self.assertIn("!**/*.pyo", filters)


if __name__ == "__main__":
    unittest.main()
