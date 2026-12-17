"""Verify the pinned Magnitude Linux desktop release using its upstream signature."""
import base64
import binascii
import json
import hashlib
import os
import time
import re
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import unquote, urlsplit
from urllib.request import build_opener, HTTPSHandler, HTTPRedirectHandler, ProxyHandler

# From https://magnitude.dev/install.sh. Review against upstream before rotating.
PUBLISHER_KEY = b"""-----BEGIN PUBLIC KEY-----
MCowBQYDK2VwAyEAYoPuh5Zs/iMSu4hc9m78Sz0Lw5pNfxVx/lu66bLqZZE=
-----END PUBLIC KEY-----
"""
VERSION = "0.3.37"
OFFER_URL = ("https://magnitude.dev/api/installer?os=linux&arch=x64&package=deb"
             "&version=" + VERSION + "&offer=1")
MAX_OFFER_BYTES = 16384
MAX_PACKAGE_BYTES = 2147483648


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate release field.")
        result[key] = value
    return result


def verify_deb_offer(raw: bytes) -> dict:
    """Reject untrusted metadata before downloading or installing any package."""
    try:
        if not isinstance(raw, bytes) or len(raw) > MAX_OFFER_BYTES:
            raise ValueError("Invalid release offer size.")
        offer = json.loads(raw, object_pairs_hook=_unique)
        if not isinstance(offer, dict) or set(offer) != {"release", "download"}:
            raise ValueError("Invalid release offer.")
        release = offer["release"]
        if not isinstance(release, dict) or set(release) != {"version", "bytes", "sha256", "signature"}:
            raise ValueError("Invalid release metadata.")
        version, size, digest = release["version"], release["bytes"], release["sha256"]
        if (version != VERSION or type(size) is not int or not 0 < size <= MAX_PACKAGE_BYTES
                or not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest)):
            raise ValueError("Unexpected release metadata.")
        url = offer["download"]
        if not isinstance(url, str) or not url.isascii() or any(ord(c) < 33 for c in url) or len(url) > 2048:
            raise ValueError("Invalid release URL.")
        parsed = urlsplit(url)
        path = unquote(parsed.path)
        if (parsed.scheme != "https" or parsed.netloc != "github.com" or parsed.query or parsed.fragment
                or not parsed.path.startswith("/magnitudedev/magnitude/releases/download/")
                or re.search(r"%(?:2f|5c|00)", parsed.path, re.I)
                or not path.endswith(".deb") or "\\" in path or "\x00" in path
                or any(part in ("", ".", "..") for part in path.split("/")[1:])):
            raise ValueError("Unexpected release URL.")
        signature = base64.b64decode(release["signature"], validate=True)
        if len(signature) != 64:
            raise ValueError("Invalid release signature.")
        signed = f"magnitude-update-release-v1\nlinux\nx64\ndeb\n{version}\n{size}\n{digest}\n"
        with tempfile.TemporaryDirectory(prefix="relay-signature-") as directory:
            root = Path(directory)
            (root / "key.pem").write_bytes(PUBLISHER_KEY)
            (root / "signature").write_bytes(signature)
            (root / "message").write_bytes(signed.encode("ascii"))
            check = subprocess.run(
                ["/usr/bin/openssl", "pkeyutl", "-verify", "-pubin", "-inkey", str(root / "key.pem"),
                 "-rawin", "-in", str(root / "message"), "-sigfile", str(root / "signature")],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10, check=False,
                env={"PATH": "/usr/bin:/bin"},
            )
            if check.returncode:
                raise ValueError("Invalid release signature.")
        return {"version": version, "bytes": size, "sha256": digest, "download": url}
    except (TypeError, UnicodeError, binascii.Error, OSError, subprocess.SubprocessError, RecursionError) as error:
        raise ValueError("Cannot verify release offer.") from error

def _allowed_url(url):
    if not isinstance(url, str) or not url.isascii() or any(ord(c) < 33 for c in url):
        return False
    try:
        parsed = urlsplit(url)
        return (parsed.scheme == "https" and not parsed.username and not parsed.password
                and parsed.port in (None, 443) and parsed.hostname in {
                    "magnitude.dev", "github.com", "release-assets.githubusercontent.com",
                    "objects.githubusercontent.com", "github-releases.githubusercontent.com",
                })
    except ValueError:
        return False


class _SafeRedirect(HTTPRedirectHandler):
    max_redirections = 5
    max_repeats = 2

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not _allowed_url(newurl):
            raise ValueError("Unexpected release redirect.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _open(url):
    if not _allowed_url(url):
        raise ValueError("Unexpected release location.")
    # Ignore caller-controlled proxy and certificate environment settings in the helper.
    import ssl
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_default_certs()
    opener = build_opener(ProxyHandler({}), HTTPSHandler(context=context), _SafeRedirect())
    return opener.open(url, timeout=30)


def fetch_deb_offer():
    with _open(OFFER_URL) as response:
        raw = response.read(MAX_OFFER_BYTES + 1)
    return verify_deb_offer(raw)


def download_deb(offer, path):
    """Download a verified offer into a new file in caller-owned private staging."""
    # Offer must originate from verify_deb_offer in the same trusted process.
    size, digest, url = offer["bytes"], offer["sha256"], offer["download"]
    if (type(size) is not int or not 0 < size <= MAX_PACKAGE_BYTES
            or not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest)
            or not isinstance(url, str)
            or not url.startswith("https://github.com/magnitudedev/magnitude/releases/download/")):
        raise ValueError("Invalid verified release.")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        with os.fdopen(fd, "wb") as output, _open(url) as response:
            total, checksum, deadline = 0, hashlib.sha256(), time.monotonic() + 600
            while True:
                if time.monotonic() > deadline:
                    raise ValueError("Release download timed out.")
                chunk = response.read(min(1024 * 1024, size - total + 1))
                if not chunk:
                    break
                total += len(chunk)
                if total > size:
                    raise ValueError("Release download exceeds its signed size.")
                checksum.update(chunk)
                output.write(chunk)
            if total != size or checksum.hexdigest() != digest:
                raise ValueError("Release download does not match its signed digest.")
            output.flush()
            os.fsync(output.fileno())
    except BaseException:
        os.unlink(path)
        raise
