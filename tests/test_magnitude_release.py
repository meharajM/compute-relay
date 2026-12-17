import hashlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import magnitude_release as release


# Signed upstream metadata captured for the pinned Linux amd64 release.
OFFER = {
    "release": {
        "version": "0.3.37", "bytes": 201899256,
        "sha256": "50245ae88f77a186876c0860b521357922502f9be32fd63d311d50c08406ff66",
        "signature": "veXAgA8myY3PlNHro1U87WkvV7Yndhw5odYnQRHPnqfayjIcczEc7u6Ur9i4+QRzgZhwXKbXIRCvU2xXlgORCA==",
    },
    "download": "https://github.com/magnitudedev/magnitude/releases/download/%40magnitudedev/cli%400.3.37/magnitude-desktop_0.3.37-108_amd64.deb",
}


class MagnitudeReleaseTests(unittest.TestCase):
    def test_invalid_metadata_and_redirects(self):
        for offer in (
            {**OFFER, "download": "https://evil.example/file.deb"},
            {**OFFER, "download": "https://github.com/magnitudedev/magnitude/releases/download/x/%2e%2e/file.deb"},
            {**OFFER, "release": {**OFFER["release"], "version": "0.3.38"}},
            {**OFFER, "release": {**OFFER["release"], "bytes": True}},
        ):
            with self.subTest(offer=offer), self.assertRaises(ValueError):
                release.verify_deb_offer(json.dumps(offer).encode())
        for url in ("http://github.com/x", "https://github.com.evil.test/x", "https://user@github.com/x"):
            self.assertFalse(release._allowed_url(url))

    @unittest.skipUnless(shutil.which("openssl") and __import__("sys").platform.startswith("linux"), "Linux OpenSSL required")
    def test_upstream_signature_and_tamper(self):
        self.assertEqual(release.verify_deb_offer(json.dumps(OFFER).encode())["version"], release.VERSION)
        offer = {**OFFER, "release": {**OFFER["release"], "bytes": 201899257}}
        with self.assertRaises(ValueError):
            release.verify_deb_offer(json.dumps(offer).encode())

    def test_download_checks_length_digest_and_removes_partial(self):
        data = b"test package"
        offer = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "download": OFFER["download"]}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "package.deb"
            with patch.object(release, "_open", return_value=io.BytesIO(data)):
                release.download_deb(offer, path)
            self.assertEqual(path.read_bytes(), data)
            path.unlink()
            for invalid in (data[:-1], data + b"x", b"x" * len(data)):
                with patch.object(release, "_open", return_value=io.BytesIO(invalid)), self.assertRaises(ValueError):
                    release.download_deb(offer, path)
                self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
