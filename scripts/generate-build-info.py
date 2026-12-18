"""Write the Relay manifest after Electron Builder copies extraResources."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import NamedTemporaryFile

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE))
from app.build_info import _MAX_FILE, _TOP_LEVEL, _validate, inspect_build


def git(source, *args):
    return subprocess.check_output(
        ["git", "-C", str(source), *args], stderr=subprocess.PIPE
    )


def generate(source, root, version, platform, arch, commit, required, desktop_asar=None):
    manifest = root / "build-info.json"
    try:
        if root.is_symlink() or not root.is_dir():
            raise ValueError("missing or unsafe packaged Relay directory")
        manifest.unlink(missing_ok=True)
        if not re.fullmatch(r"[0-9a-f]{40}", commit):
            raise ValueError("a full CI commit SHA is required")
        if git(source, "rev-parse", "HEAD").decode().strip() != commit:
            raise ValueError("CI commit does not match checkout HEAD")
        if git(source, "status", "--porcelain", "--untracked-files=no", "--ignore-submodules=none"):
            raise ValueError("checkout has modified tracked source")

        if git(source, "ls-files", "--others", "--exclude-standard", "--", ".",
               ":(exclude)desktop-app/node_modules", ":(exclude)desktop-app/build",
               ":(exclude)desktop-app/dist"):
            raise ValueError("checkout has untracked source")

        app_root = root / "app"
        if app_root.is_symlink() or not app_root.is_dir():
            raise ValueError("missing or unsafe packaged app directory")
        tracked = git(source, "ls-tree", "-rz", "--name-only", commit, "--", "app")
        expected = {os.fsdecode(name) for name in tracked.split(b"\0") if name.endswith(b".py")}
        packaged = {file.relative_to(root).as_posix() for file in app_root.rglob("*.py")}
        if not expected or packaged != expected or any(name.count("/") != 1 for name in expected):
            raise ValueError("packaged app script inventory differs from the CI commit")

        scripts = {name: name for name in expected | (_TOP_LEVEL - {"linux_worker_helper.py", "release-keyring.gpg"})}
        if platform == "linux":
            scripts["linux_worker_helper.py"] = "packaging/linux/worker_helper.py"
        files = {}
        for name, original in sorted(scripts.items()):
            file = root / name
            if file.is_symlink() or not file.is_file() or file.stat().st_size > _MAX_FILE:
                raise ValueError(f"missing, unsafe or oversized packaged script: {name}")
            payload = file.read_bytes()
            if payload != git(source, "cat-file", "blob", f"{commit}:{original}"):
                raise ValueError(f"packaged bytes differ from the CI commit: {name}")
            files[name] = hashlib.sha256(payload).hexdigest()

        keyring = root / "release-keyring.gpg"
        if platform == "linux" and keyring.exists():
            if keyring.is_symlink() or not keyring.is_file() or keyring.stat().st_size > _MAX_FILE:
                raise ValueError("missing, unsafe or oversized release keyring")
            files["release-keyring.gpg"] = hashlib.sha256(keyring.read_bytes()).hexdigest()

        data = dict(version=version, commit=commit, platform=platform, arch=arch,
                    protocol=1, files=files)
        if desktop_asar is not None:
            if desktop_asar.is_symlink() or not desktop_asar.is_file() or desktop_asar.stat().st_size > 32 * 1024 * 1024:
                raise ValueError("missing, unsafe or oversized desktop archive")
            data["desktop_asar_sha256"] = hashlib.sha256(desktop_asar.read_bytes()).hexdigest()
        _validate(data)
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=root, delete=False) as stream:
            temporary = Path(stream.name)
            try:
                json.dump(data, stream, indent=2)
                stream.write("\n")
                stream.close()
                temporary.chmod(0o644)
                temporary.replace(manifest)
            finally:
                temporary.unlink(missing_ok=True)
        if not inspect_build(root)["verified"]:
            manifest.unlink()
            raise ValueError("generated manifest failed resource verification")
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        if required:
            raise
        print(f"Relay resources are unverified: {error}", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("version")
    parser.add_argument("platform")
    parser.add_argument("arch")
    parser.add_argument("--commit", default=os.environ.get("GITHUB_SHA", ""))
    parser.add_argument("--required", action="store_true")
    parser.add_argument("--desktop-asar", type=Path)
    args = parser.parse_args()
    try:
        generate(SOURCE, args.root, args.version, args.platform, args.arch, args.commit, args.required, args.desktop_asar)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Cannot verify Relay build resources: {error}\n")


if __name__ == "__main__":
    main()
