"""Create and verify the exact set of release files bound to a source revision."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil


def names(version):
    return [f"Compute.Relay-{version}-arm64.dmg", f"Compute.Relay-{version}-arm64-mac.zip",
            f"compute-relay-desktop_{version}_amd64.deb"]


def digest(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected a regular release file")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def create(root, commit, version):
    if not re.fullmatch(r"[0-9a-f]{40}", commit) or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("Invalid release identity")
    output = root / "publish"
    output.mkdir()
    patterns = [("mac", "*.dmg"), ("mac", "*-mac.zip"), ("linux", "*.deb")]
    files = []
    for (platform, pattern), name in zip(patterns, names(version)):
        matches = list((root / platform).glob(pattern))
        if len(matches) != 1:
            raise ValueError("Missing or ambiguous candidate")
        digest(matches[0])
        shutil.copyfile(matches[0], output / name)
        files.append({"name": name, "sha256": digest(output / name), "size": (output / name).stat().st_size})
    (output / "manifest.json").write_text(json.dumps(
        {"commit": commit, "version": version, "files": files}, sort_keys=True, indent=2) + "\n")


def verify(root, commit, version):
    if not re.fullmatch(r"[0-9a-f]{40}", commit) or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("Invalid release identity")
    manifest = json.loads((root / "manifest.json").read_text())
    expected = [{"name": name, "sha256": digest(root / name), "size": (root / name).stat().st_size}
                for name in names(version)]
    if manifest != {"commit": commit, "version": version, "files": expected}:
        raise ValueError("Candidate manifest does not match the requested release")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["create", "verify"])
    parser.add_argument("root", type=Path)
    parser.add_argument("commit")
    parser.add_argument("version")
    args = parser.parse_args()
    (create if args.action == "create" else verify)(args.root, args.commit, args.version)
