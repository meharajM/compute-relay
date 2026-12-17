"""Select stable desktop updates and verify Linux packages before installation."""

import hashlib
import json
import os
import re
import ssl
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

PACKAGE = "compute-relay-desktop"
REPOSITORY = "meharajM/compute-relay"
RELEASE_API = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"
MAX_METADATA = 1024 * 1024
MAX_PACKAGE = 512 * 1024 * 1024
VERSION = re.compile(r"(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})")


def version_parts(value):
    match = VERSION.fullmatch(value) if isinstance(value, str) else None
    if not match:
        raise ValueError("Expected a stable desktop version.")
    return tuple(map(int, match.groups()))


class ReleaseRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urllib.parse.urlsplit(newurl)
        if (target.scheme != "https" or target.netloc != "release-assets.githubusercontent.com"
                or req.host != "github.com"):
            raise RuntimeError("GitHub returned an unexpected update redirect.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def open_release_url(url):
    # The privileged helper uses the system trust store and ignores caller proxy/CA overrides.
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    if os.geteuid() == 0 and os.uname().sysname == "Linux":
        context.load_verify_locations(cafile="/etc/ssl/certs/ca-certificates.crt")
    else:
        context.load_default_certs()
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({}), ReleaseRedirect(),
        urllib.request.HTTPSHandler(context=context),
    )
    return opener.open(urllib.request.Request(url, headers={"User-Agent": "Compute-Relay"}), timeout=20)


def select_update(release, current, target):
    tag = release.get("tag_name", "")
    if (release.get("draft") is not False or release.get("prerelease") is not False
            or not isinstance(tag, str) or not tag.startswith("v") or not VERSION.fullmatch(tag[1:])):
        return None
    version = tag[1:]
    if version_parts(version) <= version_parts(current):
        return None
    if target == "linux":
        names = {f"{PACKAGE}_{version}_amd64.deb"}
    elif target == "mac":
        names = {f"Compute.Relay-{version}-arm64-mac.zip", f"Compute Relay-{version}-arm64-mac.zip"}
    else:
        raise ValueError("Unsupported desktop update platform.")
    assets = release.get("assets")
    if not isinstance(assets, list) or not all(isinstance(item, dict) for item in assets):
        raise RuntimeError("Invalid release asset list.")
    if sum(asset.get("name") in names for asset in assets if isinstance(asset.get("name"), str)) != 1:
        raise RuntimeError(f"Release {version} has no verified package for this computer.")
    for asset in assets:
        if asset.get("state") != "uploaded" or not isinstance(asset.get("name"), str) or asset["name"] not in names:
            continue
        digest = asset.get("digest")
        size = asset.get("size")
        if (not isinstance(digest, str) or not re.fullmatch(r"sha256:[a-f0-9]{64}", digest)
                or type(size) is not int or not 0 < size <= MAX_PACKAGE):
            continue
        name = urllib.parse.quote(asset["name"], safe="")
        return {
            "version": version, "name": version, "size": size, "sha256": digest[7:],
            "url": f"https://github.com/{REPOSITORY}/releases/download/v{version}/{name}",
        }
    raise RuntimeError(f"Release {version} has no verified package for this computer.")


def latest_update(current, target):
    try:
        with open_release_url(RELEASE_API) as response:
            data = response.read(MAX_METADATA + 1)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise
    if len(data) > MAX_METADATA:
        raise RuntimeError("GitHub release metadata exceeded its size limit.")
    release = json.loads(data)
    if not isinstance(release, dict):
        raise RuntimeError("GitHub returned invalid release metadata.")
    update = select_update(release, current, target)
    if update and target == "linux":
        verify_linux_publisher(update)
    return update


def release_for_version(version, target):
    version_parts(version)
    url = f"https://api.github.com/repos/{REPOSITORY}/releases/tags/v{version}"
    with open_release_url(url) as response:
        data = response.read(MAX_METADATA + 1)
    if len(data) > MAX_METADATA:
        raise RuntimeError("GitHub release metadata exceeded its size limit.")
    release = json.loads(data)
    if not isinstance(release, dict) or release.get("tag_name") != f"v{version}":
        raise RuntimeError("The requested release identity changed.")
    # select_update also enforces stable, uploaded, digest and size checks.
    update = select_update(release, "0.0.0", target)
    if update and target == "linux":
        verify_linux_publisher(update)
    return update


LINUX_KEYRING = Path("/opt/Compute Relay/resources/relay/release-keyring.gpg")


def verify_linux_publisher(update):
    """Verify the signed release metadata before an APT transaction or repair."""
    if not LINUX_KEYRING.is_file() or LINUX_KEYRING.is_symlink():
        raise RuntimeError("No trusted release key is installed. Use a verified signed installer for recovery.")
    version = update["version"]
    version_parts(version)
    base = f"https://github.com/{REPOSITORY}/releases/download/v{version}/"
    with tempfile.TemporaryDirectory(prefix="relay-verify-") as directory:
        root = Path(directory)
        for name in ("manifest.json", "manifest.json.sig"):
            with open_release_url(base + name) as response:
                raw = response.read(65537)
            if not 0 < len(raw) <= 65536:
                raise RuntimeError("Invalid release signature or manifest size.")
            (root / name).write_bytes(raw)
        check = subprocess.run(
            ["/usr/bin/gpgv", "--homedir", directory, "--keyring", str(LINUX_KEYRING),
             str(root / "manifest.json.sig"), str(root / "manifest.json")],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            timeout=15, check=False, env={"PATH": "/usr/bin:/bin"},
        )
        if check.returncode:
            raise RuntimeError("The publisher signature could not be verified.")
        data = json.loads((root / "manifest.json").read_bytes())
        expected = {"name": f"{PACKAGE}_{version}_amd64.deb", "sha256": update["sha256"], "size": update["size"]}
        if (not isinstance(data, dict) or data.get("version") != version
                or not isinstance(data.get("commit"), str) or not re.fullmatch("[0-9a-f]{40}", data["commit"])
                or not isinstance(data.get("files"), list) or len(data["files"]) != 3
                or not all(isinstance(item, dict) and type(item.get("size")) is int for item in data["files"])
                or [item for item in data["files"] if item.get("name") == expected["name"]] != [expected]):
            raise RuntimeError("The package does not match its signed release manifest.")


def linux_package_state():
    result = subprocess.run(
        ["/usr/bin/dpkg-query", "-W", "-f=${Status}\n${Version}\n${Architecture}", PACKAGE],
        capture_output=True, text=True, timeout=10, check=False,
    )
    fields = result.stdout.splitlines()
    if result.returncode or len(fields) != 3 or fields[2] != "amd64":
        raise RuntimeError("Compute Relay package is missing or unrecognized. Keep any running Worker active and recover with the verified amd64 installer.")
    if fields[0].endswith(" config-files"):
        raise RuntimeError("Only configuration remains. Recover with the verified installer before restarting the Worker.")
    if fields[0] not in {"install ok installed", "install ok unpacked", "install ok half-configured"}:
        raise RuntimeError("The Compute Relay package needs repair before updating.")
    version_parts(fields[1])
    return fields[1], fields[0] == "install ok installed"


def download_package(update, destination):
    digest = hashlib.sha256()
    received = 0
    deadline = time.monotonic() + 900
    with open_release_url(update["url"]) as response, destination.open("xb") as stream:
        while chunk := response.read1(1024 * 1024):
            received += len(chunk)
            if received > update["size"] or time.monotonic() > deadline:
                raise RuntimeError("The package download exceeded its size or time limit.")
            digest.update(chunk)
            stream.write(chunk)
    if received != update["size"] or digest.hexdigest() != update["sha256"]:
        raise RuntimeError("The downloaded package failed verification.")


def install_linux_update(expected_version, *, repair=False):
    """Run only as root via the fixed package-owned helper."""
    version_parts(expected_version)
    installed, configured = linux_package_state()
    if repair:
        if installed != expected_version:
            raise RuntimeError("Repair requires the installed version. Check package state first.")
        update = release_for_version(expected_version, "linux")
    else:
        if version_parts(installed) > version_parts(expected_version) or (configured and installed == expected_version):
            return False
        update = latest_update("0.0.0", "linux")
    if not update or update["version"] != expected_version:
        raise RuntimeError("The release changed. Check for updates and try again.")
    with tempfile.TemporaryDirectory(prefix="compute-relay-update-", dir="/var/tmp") as directory:
        package = Path(directory) / f"{PACKAGE}_{expected_version}_amd64.deb"
        download_package(update, package)
        for field, value in (("Package", PACKAGE), ("Version", expected_version), ("Architecture", "amd64")):
            actual = subprocess.check_output(
                ["/usr/bin/dpkg-deb", "--field", str(package), field], text=True, timeout=15,
            ).strip()
            if actual != value:
                raise RuntimeError("The verified package has unexpected Debian metadata.")
        if linux_package_state() != (installed, configured):
            raise RuntimeError("Package state changed during download. Check setup and try again.")
        subprocess.run(
            ["/usr/bin/apt-get", "-o", "DPkg::Lock::Timeout=60", "install", "--yes",
             "--no-remove", "--reinstall" if repair else "--only-upgrade", str(package)],
            env={"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "DEBIAN_FRONTEND": "noninteractive"}, stdin=subprocess.DEVNULL,
            check=True,
        )
    if linux_package_state() != (expected_version, True):
        raise RuntimeError("APT did not install the expected Compute Relay version.")
    return True
