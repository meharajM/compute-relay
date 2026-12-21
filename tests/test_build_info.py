import hashlib
import json
import os
import stat
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from app import build_info


class BuildInfoTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "relay"
        self.payload = self.root / "app/relay_app.py"
        self.payload.parent.mkdir(parents=True)
        self.payload.write_bytes(b"relay")
        self.manifest = self.root / "build-info.json"
        self.digest = hashlib.sha256(b"relay").hexdigest()
        self.identity = dict(version="0.2.14", commit="a" * 40, platform="linux",
                             arch="x64", protocol=1)

    def write_manifest(self, **changes):
        data = {**self.identity, "files": {"app/relay_app.py": self.digest}, **changes}
        self.manifest.write_text(json.dumps(data), encoding="utf-8")

    def assert_failure(self, status):
        result = build_info.inspect_build(self.root)
        self.assertIs(result["verified"], False)
        self.assertEqual(result["status"], status)
        self.assertNotIn("commit", result)

    def test_missing(self):
        self.assert_failure("missing")
        self.assertFalse(self.manifest.exists())

    def test_malformed(self):
        for raw in (b"{", b"\xff", b"[]", b"[" * 3000):
            self.manifest.write_bytes(raw)
            self.assert_failure("invalid")
        for changes in (dict(files={}), dict(files={"doctor.py": "bad"}),
                        dict(commit=None), dict(protocol=True), dict(version=""),
                        dict(desktop_asar_sha256="bad"), dict(desktop_asar_sha256=None)):
            with self.subTest(changes=changes):
                self.write_manifest(**changes)
                self.assert_failure("invalid")

    def test_duplicate_key(self):
        self.write_manifest()
        raw = self.manifest.read_bytes()
        self.manifest.write_bytes(b'{"protocol": 2, ' + raw[1:])
        self.assert_failure("invalid")

    def test_tampered_or_missing_payload(self):
        self.write_manifest()
        self.payload.write_bytes(b"other")
        self.assert_failure("mismatch")
        self.payload.unlink()
        self.assert_failure("mismatch")

    def test_traversal_and_unexpected_paths(self):
        for path in ("../doctor.py", str(self.payload), "app/../doctor.py",
                     "app//relay_app.py", "app\\relay_app.py", "private.txt"):
            with self.subTest(path=path):
                self.write_manifest(files={path: self.digest})
                self.assert_failure("invalid")

    def test_symlinks(self):
        self.write_manifest()
        for path, status in ((self.payload, "mismatch"), (self.payload.parent, "mismatch"),
                             (self.manifest, "unreadable")):
            outside = self.root.parent / path.name
            path.rename(outside)
            path.symlink_to(outside)
            self.assert_failure(status)
            path.unlink()
            outside.rename(path)

    def test_limits(self):
        (self.root / "doctor.py").write_bytes(b"relay")
        self.write_manifest(files={"app/relay_app.py": self.digest, "doctor.py": self.digest})
        with patch.object(build_info, "_MAX_MANIFEST", 10):
            self.assert_failure("invalid")
        with patch.object(build_info, "_MAX_FILE", 4):
            self.assert_failure("mismatch")
        with patch.object(build_info, "_MAX_TOTAL", 9):
            self.assert_failure("mismatch")

    def test_valid(self):
        (self.root / "setup.sh").write_bytes(b"setup")
        self.write_manifest(files={"app/relay_app.py": self.digest,
                                   "setup.sh": hashlib.sha256(b"setup").hexdigest()})
        self.assertEqual(build_info.inspect_build(self.root),
                         {"verified": True, "status": "verified", **self.identity})

    def test_windows_path_verifier_accepts_a_valid_windows_manifest(self):
        self.identity["platform"] = "win32"
        self.write_manifest()
        self.assertEqual(build_info._inspect_build_windows(self.root),
                         {"verified": True, "status": "verified", **self.identity})

    def test_windows_path_verifier_reports_a_manifest_reparse_point_as_unreadable(self):
        self.identity["platform"] = "win32"
        self.write_manifest()
        real_lstat = os.lstat

        def reparse_manifest(path):
            if os.fspath(path) == os.path.join(str(self.root), "build-info.json"):
                return SimpleNamespace(st_mode=stat.S_IFREG, st_file_attributes=0x400, st_size=1)
            return real_lstat(path)

        with patch.object(build_info.os, "lstat", side_effect=reparse_manifest):
            self.assertEqual(build_info._inspect_build_windows(self.root),
                             {"status": "unreadable", "verified": False})

    def test_windows_path_verifier_rejects_a_reparse_like_app_directory(self):
        self.identity["platform"] = "win32"
        self.write_manifest()
        real_lstat = os.lstat

        def reparse_app(path):
            if os.fspath(path) == os.path.join(str(self.root), "app"):
                return SimpleNamespace(st_mode=stat.S_IFDIR, st_file_attributes=0x400, st_size=0)
            return real_lstat(path)

        with patch.object(build_info.os, "lstat", side_effect=reparse_app):
            result = build_info._inspect_build_windows(self.root)
        self.assertEqual(result, {"status": "mismatch", "verified": False,
                                  "file": "app/relay_app.py"})
