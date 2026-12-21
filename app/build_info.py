"""Read-only consistency checks for installed Relay resources."""

import hashlib
import json
import os
import re
import stat
from contextlib import ExitStack, contextmanager

_MANIFEST = "build-info.json"
_MAX_MANIFEST = 64 * 1024
_MAX_FILE = 8 * 1024 * 1024
_MAX_TOTAL = 32 * 1024 * 1024
_DIRECTORY = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
_TOP_LEVEL = {"compute_handoff.py", "doctor.py", "setup.sh", "linux_worker_helper.py", "release-keyring.gpg"}


def _unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate key")
    return result


def _validate(data):
    fields = {"version", "commit", "platform", "arch", "protocol", "files"}
    if not isinstance(data, dict) or set(data) not in (fields, fields | {"desktop_asar_sha256"}):
        raise ValueError("invalid fields")
    if "desktop_asar_sha256" in data and not re.fullmatch(r"[0-9a-f]{64}", data["desktop_asar_sha256"]):
        raise ValueError("invalid desktop archive digest")
    if not (
        re.fullmatch(r"[0-9]{1,9}(?:\.[0-9]{1,9}){2}", data["version"])
        and re.fullmatch(r"[0-9a-f]{40}", data["commit"])
        and data["platform"] in ("linux", "darwin", "win32")
        and data["arch"] in ("x64", "arm64")
        and type(data["protocol"]) is int
        and 1 <= data["protocol"] <= 65535
    ):
        raise ValueError("invalid identity")
    files = data["files"]
    if not isinstance(files, dict) or not 1 <= len(files) <= 128:
        raise ValueError("invalid file count")
    for name, digest in files.items():
        if name not in _TOP_LEVEL and not re.fullmatch(r"app/[a-z_][a-z0-9_]{0,99}\.py", name):
            raise ValueError("unexpected resource path")
        if not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError("invalid digest")


@contextmanager
def _open_file(directory, name, limit):
    fd = os.open(name, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | os.O_NONBLOCK, dir_fd=directory)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
            raise ValueError("unsafe or oversized resource")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            yield stream
    finally:
        os.close(fd)


def inspect_build(root):
    """Inspect the trusted resources/relay directory without modifying it.

    Proposed build-info.json format (UTF-8 JSON, at most 64 KiB, unique keys)::

        {"version":"0.2.14","commit":"0123456789abcdef0123456789abcdef01234567",
         "platform":"linux","arch":"x64","protocol":1,
         "files":{"app/relay_app.py":"<64 lowercase hex SHA-256 digits>"}}

    Use Electron platform (linux/darwin/win32) and arch (x64/arm64), a positive
    protocol number and 1–128 relative paths to app Python modules or the
    top-level scripts in _TOP_LEVEL. Limits are 8 MiB per file, 32 MiB total.

    Only 'verified' returns identity metadata. It means listed bytes match
    the local manifest, without establishing provenance, completeness or
    which copy is running. Other statuses are missing (no manifest), invalid
    (bad manifest), unreadable (root/manifest access), and mismatch (listed
    file missing, unsafe, over budget, unreadable or changed).
    """
    if os.name == "nt":
        return _inspect_build_windows(root)
    with ExitStack() as stack:
        try:
            directory = os.open(root, _DIRECTORY)
            stack.callback(os.close, directory)
        except OSError:
            return {"status": "unreadable", "verified": False}
        try:
            with _open_file(directory, _MANIFEST, _MAX_MANIFEST) as stream:
                raw = stream.read(_MAX_MANIFEST + 1)
            if len(raw) > _MAX_MANIFEST:
                raise ValueError("manifest grew")
            data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
            _validate(data)
        except FileNotFoundError:
            return {"status": "missing", "verified": False}
        except OSError:
            return {"status": "unreadable", "verified": False}
        except (ValueError, TypeError, RecursionError):
            return {"status": "invalid", "verified": False}

        remaining = _MAX_TOTAL
        app = None
        for name, expected in data.pop("files").items():
            try:
                if name.startswith("app/") and app is None:
                    app = os.open("app", _DIRECTORY, dir_fd=directory)
                    stack.callback(os.close, app)
                parent = app if name.startswith("app/") else directory
                limit = min(remaining, _MAX_FILE)
                digest = hashlib.sha256()
                with _open_file(parent, name.split("/")[-1], limit) as stream:
                    while chunk := stream.read(min(65536, limit + 1)):
                        limit -= len(chunk)
                        if limit < 0:
                            raise ValueError("resource grew")
                        remaining -= len(chunk)
                        digest.update(chunk)
                if digest.hexdigest() != expected:
                    raise ValueError("digest mismatch")
            except (OSError, ValueError):
                return {"status": "mismatch", "verified": False, "file": name}
        return {"status": "verified", "verified": True, **data}


def _inspect_build_windows(root):
    """Verify the manifest with Windows path APIs (no POSIX dir-fd support)."""
    root = os.fspath(root)
    try:
        base = os.path.abspath(root)
        root_info = os.lstat(base)
        reparse = getattr(root_info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
        if not stat.S_ISDIR(root_info.st_mode) or reparse:
            return {"status": "unreadable", "verified": False}
        manifest = os.path.join(base, _MANIFEST)
        info = os.lstat(manifest)
        if getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400):
            return {"status": "unreadable", "verified": False}
        if not stat.S_ISREG(info.st_mode) or info.st_size > _MAX_MANIFEST:
            raise ValueError("unsafe or oversized manifest")
        with open(manifest, "rb") as stream:
            raw = stream.read(_MAX_MANIFEST + 1)
        if len(raw) > _MAX_MANIFEST:
            raise ValueError("manifest grew")
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
        _validate(data)
    except FileNotFoundError:
        return {"status": "missing", "verified": False}
    except OSError:
        return {"status": "unreadable", "verified": False}
    except (ValueError, TypeError, RecursionError):
        return {"status": "invalid", "verified": False}

    remaining = _MAX_TOTAL
    for name, expected in data.pop("files").items():
        path = os.path.join(base, *name.split("/"))
        try:
            if name.startswith("app/"):
                app_dir = os.path.join(base, "app")
                parent_info = os.lstat(app_dir)
                if (not stat.S_ISDIR(parent_info.st_mode) or
                        getattr(parent_info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)):
                    raise ValueError("unsafe resource directory")
            info = os.lstat(path)
            if (not stat.S_ISREG(info.st_mode) or info.st_size > min(remaining, _MAX_FILE) or
                    getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)):
                raise ValueError("unsafe or oversized resource")
            digest = hashlib.sha256()
            with open(path, "rb") as stream:
                while chunk := stream.read(min(65536, remaining + 1)):
                    remaining -= len(chunk)
                    if remaining < 0:
                        raise ValueError("resource grew")
                    digest.update(chunk)
            if digest.hexdigest() != expected:
                raise ValueError("digest mismatch")
        except (OSError, ValueError):
            return {"status": "mismatch", "verified": False, "file": name}
    return {"status": "verified", "verified": True, **data}
