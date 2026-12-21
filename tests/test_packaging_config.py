from __future__ import annotations

import importlib.util
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

from app.build_info import inspect_build


class PackagingConfigTests(unittest.TestCase):
    def test_windows_package_stages_a_relocatable_host_runtime_and_nsis_installer(self):
        root = Path(__file__).resolve().parents[1]
        package = json.loads((root / "desktop-app" / "package.json").read_text())
        self.assertIn("stage:runtime:win", package["scripts"])
        self.assertIn("build:win", package["scripts"])
        self.assertEqual(package["build"]["win"]["target"][0]["target"], "nsis")
        self.assertEqual(package["build"]["win"]["target"][0]["arch"], ["x64"])
        self.assertTrue((root / "desktop-app" / package["build"]["win"]["icon"]).is_file())
        self.assertFalse(package["build"]["nsis"]["perMachine"])
        requirements = (root / "desktop-app" / "python-runtime-windows-requirements.txt").read_text()
        self.assertIn("zeroconf==0.154.1", requirements)
        self.assertIn("ifaddr==0.2.0", requirements)
        windows_stage = (root / "scripts" / "stage-python-runtime-windows.ps1").read_text()
        self.assertIn("--require-hashes", windows_stage)
        self.assertIn("--requirements $requirements", windows_stage)

        workflow = (root / ".github" / "workflows" / "desktop-package-smoke.yml").read_text()
        windows_job = workflow.split("  windows-package:", 1)[1].split("\n\n  sign-candidate:", 1)[0]
        self.assertIn("runs-on: windows-2025", windows_job)
        self.assertIn("npm run build:win", windows_job)
        self.assertIn("NSIS installer", windows_job)
        self.assertIn("zeroconf", windows_job)

    def test_linux_package_requires_graphical_authorization_helper(self):
        package = json.loads((Path(__file__).parents[1] / "desktop-app" / "package.json").read_text())
        self.assertIn("pkexec", package["build"]["deb"]["depends"])
        self.assertIn("gpgv", package["build"]["deb"]["depends"])
        self.assertIn("python3", package["build"]["deb"]["depends"])

    def test_linux_package_includes_electron_desktop_dependencies(self):
        package = json.loads((Path(__file__).parents[1] / "desktop-app" / "package.json").read_text())
        self.assertTrue({"libasound2t64 | libasound2", "libgbm1", "libgtk-3-0", "libnotify4", "libnss3", "libxss1", "libxtst6",
                         "xdg-utils", "libatspi2.0-0", "libuuid1", "libsecret-1-0"}
                        .issubset(package["build"]["deb"]["depends"]))

    def test_apple_signing_secrets_are_scoped_to_signed_mac_build(self):
        workflow = (Path(__file__).parents[1] / ".github" / "workflows" /
                    "desktop-package-smoke.yml").read_text(encoding="utf-8")
        for name in ("CSC_LINK", "CSC_KEY_PASSWORD", "APPLE_ID",
                     "APPLE_APP_SPECIFIC_PASSWORD", "APPLE_TEAM_ID"):
            with self.subTest(name=name):
                line = next(line for line in workflow.splitlines() if line.lstrip().startswith(f"{name}:"))
                self.assertIn("matrix.target == 'mac' && inputs.signed_candidate", line)

    def test_linux_package_hook_refreshes_only_through_the_protected_worker_helper(self):
        root = Path(__file__).resolve().parents[1]
        package = json.loads((root / "desktop-app" / "package.json").read_text())
        self.assertEqual(package["build"]["deb"]["afterInstall"], "../packaging/linux/after-install.sh")
        hook = (root / "packaging/linux/after-install.sh").read_text(encoding="utf-8")
        self.assertIn('"$relay_dir/runtime/bin/python3" -I -B "$helper" refresh-active-worker', hook)
        self.assertLess(hook.index("chmod 0644 -- \"$helper\""),
                        hook.index('"$relay_dir/runtime/bin/python3" -I -B "$helper" refresh-active-worker'))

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


class BuildInfoPackagingTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        workspace = Path(temporary.name)
        self.source = workspace / "source"
        self.source.mkdir()
        self.root = workspace / "relay"
        scripts = {
            "app/relay_app.py": "app/relay_app.py",
            "app/build_info.py": "app/build_info.py",
            "compute_handoff.py": "compute_handoff.py",
            "doctor.py": "doctor.py",
            "setup.sh": "setup.sh",
            "packaging/linux/worker_helper.py": "linux_worker_helper.py",
        }
        for original, packaged in scripts.items():
            source_file = self.source / original
            source_file.parent.mkdir(parents=True, exist_ok=True)
            source_file.write_text(f"# {original}\n", encoding="utf-8")
            resource = self.root / packaged
            resource.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source_file, resource)

        self.git("init", "-q")
        self.git("add", ".")
        tree = self.git("write-tree")
        self.commit = self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.org",
                               "commit-tree", tree, "-m", "Fixture")
        self.git("update-ref", "HEAD", self.commit)

        generator = Path(__file__).resolve().parents[1] / "scripts/generate-build-info.py"
        spec = importlib.util.spec_from_file_location("generate_build_info", generator)
        self.generator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.generator)
        self.manifest = self.root / "build-info.json"

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.source), *args], text=True).strip()

    def generate(self, *, commit=None, required=True, platform="linux"):
        self.generator.generate(self.source, self.root, "0.2.14", platform, "arm64",
                                self.commit if commit is None else commit, required)

    def test_packaged_scripts_verify_and_tampering_is_detected(self):
        self.generate()
        data = json.loads(self.manifest.read_text())
        self.assertEqual(set(data["files"]), {
            "app/build_info.py", "app/relay_app.py", "compute_handoff.py", "doctor.py",
            "setup.sh", "linux_worker_helper.py",
        })
        result = inspect_build(self.root)
        self.assertTrue(result["verified"])
        self.assertEqual(result["commit"], self.commit)
        (self.root / "app/relay_app.py").write_text("# changed\n")
        self.assertEqual(inspect_build(self.root)["status"], "mismatch")
        with self.assertRaisesRegex(ValueError, "packaged bytes differ"):
            self.generate()
        self.assertFalse(self.manifest.exists())

    def test_mac_resources_verify_without_linux_helper(self):
        (self.root / "linux_worker_helper.py").unlink()
        self.generate(platform="darwin")
        self.assertTrue(inspect_build(self.root)["verified"])
        self.assertNotIn("linux_worker_helper.py", json.loads(self.manifest.read_text())["files"])

    def test_windows_resources_verify_without_linux_helper(self):
        (self.root / "linux_worker_helper.py").unlink()
        self.generate(platform="win32")
        result = inspect_build(self.root)
        self.assertTrue(result["verified"])
        self.assertEqual(result["platform"], "win32")
        self.assertNotIn("linux_worker_helper.py", json.loads(self.manifest.read_text())["files"])

    def test_desktop_archive_is_bound_to_manifest(self):
        archive = self.root.parent / "app.asar"
        archive.write_bytes(b"packaged desktop")
        self.generator.generate(self.source, self.root, "0.2.14", "linux", "arm64",
                                self.commit, True, archive)
        self.assertEqual(json.loads(self.manifest.read_text())["desktop_asar_sha256"],
                         hashlib.sha256(b"packaged desktop").hexdigest())
        archive.unlink()
        with self.assertRaisesRegex(ValueError, "desktop archive"):
            self.generator.generate(self.source, self.root, "0.2.14", "linux", "arm64",
                                    self.commit, True, archive)
        self.assertFalse(self.manifest.exists())

    def test_linux_release_keyring_is_bound_to_the_build_manifest(self):
        keyring = self.root / "release-keyring.gpg"
        keyring.write_bytes(b"public release key")
        self.generate()
        self.assertTrue(inspect_build(self.root)["verified"])
        self.assertIn("release-keyring.gpg", json.loads(self.manifest.read_text())["files"])
        keyring.write_bytes(b"substituted key")
        self.assertEqual(inspect_build(self.root)["status"], "mismatch")

    def test_missing_or_wrong_ci_commit_and_dirty_source(self):
        self.generate()
        self.generate(commit="", required=False)
        self.assertEqual(inspect_build(self.root)["status"], "missing")
        with self.assertRaisesRegex(ValueError, "full CI commit"):
            self.generate(commit="")
        with self.assertRaisesRegex(ValueError, "does not match"):
            self.generate(commit="0" * 40)
        (self.source / "app/relay_app.py").write_text("# dirty\n")
        with self.assertRaisesRegex(ValueError, "modified tracked source"):
            self.generate()
        self.assertFalse(self.manifest.exists())

    def test_untracked_source_and_wrong_package_inventory_fail(self):
        extra = self.source / "app/extra.py"
        extra.touch()
        with self.assertRaisesRegex(ValueError, "untracked source"):
            self.generate()
        extra.unlink()
        (self.root / "app/extra.py").touch()
        with self.assertRaisesRegex(ValueError, "inventory differs"):
            self.generate()

    @unittest.skipUnless(shutil.which("node"), "Node is required to exercise afterPack")
    def test_after_pack_requires_ci_sha_and_omits_dev_manifest(self):
        config = Path(__file__).resolve().parents[1] / "desktop-app/electron-builder.config.js"
        app_out_dir = self.root.parent
        resources = app_out_dir / "Compute Relay.app/Contents/Resources"
        resources.mkdir(parents=True)
        self.root.rename(resources / "relay")
        manifest = resources / "relay/build-info.json"
        manifest.write_text("{}")
        code = """
            require(process.argv[1]).afterPack({
                appOutDir: process.argv[2], arch: 3, electronPlatformName: "darwin",
                packager: { appInfo: { productFilename: "Compute Relay" } },
            }).catch(() => process.exitCode = 1);
        """
        env = {**os.environ, "GITHUB_SHA": "", "GITHUB_ACTIONS": "", "COMPUTE_RELAY_RELEASE": ""}
        command = ["node", "-e", code, str(config), str(app_out_dir)]
        dev = subprocess.run(command, env={**env, "CI": ""}, capture_output=True, text=True)
        self.assertEqual(dev.returncode, 0, dev.stderr)
        self.assertIn("unverified", dev.stderr)
        self.assertFalse(manifest.exists())
        ci = subprocess.run(command, env={**env, "CI": "true"}, capture_output=True, text=True)
        self.assertNotEqual(ci.returncode, 0)
        self.assertIn("full CI commit", ci.stderr)
        self.assertFalse(manifest.exists())


if __name__ == "__main__":
    unittest.main()
