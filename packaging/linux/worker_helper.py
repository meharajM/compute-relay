#!/usr/bin/python3
"""Fixed, root-owned operations used by the Linux desktop's worker controls."""

import os
import pathlib
import grp
import pwd
import errno
import re
import fnmatch
import glob
import shlex
import stat
import subprocess
import selectors
import socket
import sys
import tempfile
import json
import hashlib
import shutil
import time
import types
import fcntl

UNIT = pathlib.Path("/etc/systemd/system/compute-relay-worker.service")
MARKER = "# Compute Relay managed worker service"
RELAY_USER = "compute-relay"
RELAY_HOME = "/var/lib/compute-relay"
RELAY_STATE_DIR = "/var/lib/compute-relay-worker"
RELAY_TASKS_DIR = f"{RELAY_STATE_DIR}/tasks"
TASK_SOCKET = pathlib.Path("/run/compute-relay-worker/tasks.sock")
WORKER_UPDATE_PENDING = pathlib.Path("/var/lib/compute-relay-worker-update-pending")
_UPDATE_PREPARE = b"COMPUTE_RELAY_UPDATE_PREPARE 1\n"
_UPDATE_ABORT = b"COMPUTE_RELAY_UPDATE_ABORT 1\n"
TASK_TMPFS_SIZE = 2 * 1024 * 1024 * 1024
TASK_TMPFS_INODES = 65536
_DIRECTORY_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
SSHD = "/usr/sbin/sshd"
SSHD_CONFIG = pathlib.Path("/etc/ssh/sshd_config")
SSHD_CONFIG_TRUST_ROOT = pathlib.Path("/etc")
SSHD_POLICY_BEGIN = b"# BEGIN COMPUTE RELAY RESTRICTED SSH ACCOUNT"
SSHD_POLICY_END = b"# END COMPUTE RELAY RESTRICTED SSH ACCOUNT"
SSHD_POLICY = b"\n".join((
    SSHD_POLICY_BEGIN,
    b"Match User compute-relay",
    b"    AuthorizedKeysFile /var/lib/compute-relay/.ssh/authorized_keys",
    b"    AuthorizedKeysCommand /bin/false",
    b"    AuthorizedKeysCommandUser root",
    b"    AuthorizedPrincipalsCommand /bin/false",
    b"    AuthorizedPrincipalsCommandUser root",
    b"    AuthorizedPrincipalsFile /dev/null",
    b"    TrustedUserCAKeys /dev/null",
    b"    AcceptEnv LANG LC_*",
    b"    AuthenticationMethods publickey",
    b"    PubkeyAuthentication yes",
    b"    PasswordAuthentication no",
    b"    KbdInteractiveAuthentication no",
    b"    GSSAPIAuthentication no",
    b"    HostbasedAuthentication no",
    b"    KerberosAuthentication no",
    b"    PermitEmptyPasswords no",
    b"    ForceCommand none",
    b"    PermitTTY no",
    b"    PermitUserRC no",
    b"    DisableForwarding yes",
    b"    AllowAgentForwarding no",
    b"    AllowTcpForwarding no",
    b"    AllowStreamLocalForwarding no",
    b"    X11Forwarding no",
    b"    PermitTunnel no",
    b"    PermitOpen none",
    b"    PermitListen none",
    b"    GatewayPorts no",
    SSHD_POLICY_END,
    b"",
))
SSHD_EFFECTIVE_POLICY = {
    "authorizedkeysfile": "/var/lib/compute-relay/.ssh/authorized_keys",
    "authorizedkeyscommand": "/bin/false",
    "authorizedkeyscommanduser": "root",
    "authorizedprincipalscommand": "/bin/false",
    "authorizedprincipalscommanduser": "root",
    "authorizedprincipalsfile": "/dev/null",
    "trustedusercakeys": "/dev/null",
    "acceptenv": "lang lc_*",
    "authenticationmethods": "publickey",
    "pubkeyauthentication": "yes",
    "passwordauthentication": "no",
    "kbdinteractiveauthentication": "no",
    "gssapiauthentication": "no",
    "hostbasedauthentication": "no",
    "kerberosauthentication": "no",
    "permitemptypasswords": "no",
    "forcecommand": "none",
    "permittty": "no",
    "permituserrc": "no",
    "disableforwarding": "yes",
    "allowagentforwarding": "no",
    "allowtcpforwarding": "no",
    "allowstreamlocalforwarding": "no",
    "x11forwarding": "no",
    "permittunnel": "no",
    "permitopen": "none",
    "permitlisten": "none",
    "gatewayports": "no",
}
SSHD_CONFIG_MAX_BYTES = 1024 * 1024
SYSTEMD_MANAGER_ENV_MAX_BYTES = 64 * 1024


def run(argv):
    result = subprocess.run(argv, capture_output=True, text=True, check=False)
    if result.stdout:
        print(result.stdout.rstrip())
    if result.stderr:
        print(result.stderr.rstrip(), file=sys.stderr)
    return result.returncode == 0


def unit_user():
    try:
        uid = int(os.environ["PKEXEC_UID"])
        user = pwd.getpwuid(uid).pw_name
    except (KeyError, ValueError) as error:
        raise RuntimeError("Could not identify the account that approved worker setup.") from error
    if not USERNAME_RE.fullmatch(user):
        raise RuntimeError("This Linux account name cannot be represented safely in a service name.")
    return user


def trusted_install():
    source = pathlib.Path(__file__)
    if source.is_symlink():
        raise RuntimeError("The worker setup helper must not be a symlink.")
    path = source.resolve()
    info = path.lstat()
    if info.st_uid != 0 or not stat.S_ISREG(info.st_mode) or info.st_mode & 0o022:
        raise RuntimeError("The worker setup helper must come from the root-owned Compute Relay package.")
    for parent in path.parents:
        parent_info = parent.lstat()
        if stat.S_ISLNK(parent_info.st_mode) or not stat.S_ISDIR(parent_info.st_mode) or parent_info.st_uid != 0 or parent_info.st_mode & 0o022:
            raise RuntimeError("The installed worker setup path is writable by an unprivileged account.")
    root = path.parent
    runtime = packaged_runtime(root)
    app = _validate_install_resource(root, root / "app" / "relay_app.py")
    return runtime, app


def packaged_runtime(root, *, owner_uid=0):
    binary_dir = _validate_install_resource(root, root / "runtime" / "bin", directory=True, owner_uid=owner_uid)
    runtime = binary_dir / "python3"
    if runtime.is_symlink():
        target = os.readlink(runtime)
        if not re.fullmatch(r"python3\.[0-9]+", target):
            raise RuntimeError("The packaged Python alias must name its adjacent versioned executable.")
        runtime = binary_dir / target
    return _validate_install_resource(root, runtime, owner_uid=owner_uid)


def _validate_install_resource(root, resource, *, directory=False, owner_uid=0):
    root = pathlib.Path(root)
    resource = pathlib.Path(resource)
    try:
        parts = resource.relative_to(root).parts
    except ValueError as error:
        raise RuntimeError("The installed Compute Relay resource is outside its trusted root.") from error
    if any(part in (".", "..") for part in parts):
        raise RuntimeError("The installed Compute Relay resource escapes its trusted root.")
    current = root
    for index, part in enumerate(("",) + parts):
        if part:
            current /= part
        info = current.lstat()
        final = index == len(parts)
        expected_directory = not final or directory
        if (stat.S_ISLNK(info.st_mode) or info.st_uid != owner_uid or info.st_mode & 0o022 or
                (expected_directory and not stat.S_ISDIR(info.st_mode)) or
                (final and not directory and not stat.S_ISREG(info.st_mode))):
            raise RuntimeError("The installed Compute Relay resource is not root-owned trusted state.")
    return resource


def validate_worker_credentials_import(install_root, *, owner_uid=0):
    root = pathlib.Path(install_root)
    app_dir = _validate_install_resource(root, root / "app", directory=True, owner_uid=owner_uid)
    for name in ("relay_app.py", "worker_protocol.py", "worker_credentials.py"):
        _validate_install_resource(root, app_dir / name, owner_uid=owner_uid)
    initializer = app_dir / "__init__.py"
    try:
        initializer.lstat()
    except FileNotFoundError:
        pass
    else:
        _validate_install_resource(root, initializer, owner_uid=owner_uid)
    return root


def load_worker_credentials(install_root, *, owner_uid=0):
    app_root = validate_worker_credentials_import(install_root, owner_uid=owner_uid)
    path = app_root / "app" / "worker_credentials.py"
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != owner_uid or info.st_mode & 0o022):
            raise RuntimeError("The installed Worker credential module is not trusted.")
        chunks = []
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            chunks.append(chunk)
    finally:
        os.close(fd)
    module = types.ModuleType("_compute_relay_worker_credentials")
    module.__file__ = str(path)
    module.__package__ = ""
    sys.dont_write_bytecode = True
    exec(compile(b"".join(chunks), str(path), "exec"), module.__dict__)
    return module


def supported_linux():
    try:
        values = {}
        for line in pathlib.Path("/etc/os-release").read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition("=")
            values[key] = value.strip('"')
    except OSError as error:
        raise RuntimeError("Could not identify this Linux distribution.") from error
    if values.get("ID") not in {"debian", "ubuntu", "linuxmint"}:
        raise RuntimeError("Worker setup supports Debian, Ubuntu, and Linux Mint only.")


def missing_packages():
    supported_linux()
    env = {"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C",
           "DEBIAN_FRONTEND": "noninteractive"}
    missing = []
    reinstall = False
    for package, executable in (("openssh-server", SSHD), ("avahi-daemon", "/usr/sbin/avahi-daemon"),
                                ("avahi-utils", "/usr/bin/avahi-browse")):
        state = subprocess.run(
            ["/usr/bin/dpkg-query", "-W", "-f=${db:Status-Status}", package],
            capture_output=True, text=True, check=False, env=env,
        )
        if state.returncode != 0 and not (
            state.returncode == 1 and not state.stdout
            and state.stderr.strip() == f"dpkg-query: no packages found matching {package}"
        ):
            raise RuntimeError(f"Could not determine package state for {package}.")
        installed = state.returncode == 0 and state.stdout == "installed"
        if not installed or not (pathlib.Path(executable).is_file() and os.access(executable, os.X_OK)):
            missing.append(package)
            reinstall |= installed
    return missing, reinstall


def package_transaction(missing, reinstall):
    env = {"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C",
           "DEBIAN_FRONTEND": "noninteractive"}
    install = [
        "/usr/bin/apt-get", "-o", "DPkg::Lock::Timeout=30", "--no-remove",
        "-o", "APT::Get::allow-downgrades=false",
        "-o", "APT::Get::allow-change-held-packages=false",
        "-o", "APT::Ignore-Hold=false", "-o", "APT::Get::force-yes=false", "install",
    ]
    if reinstall:
        install.append("--reinstall")
    install.extend(missing)
    plan = subprocess.run(
        [*install, "--simulate"], capture_output=True, text=True, check=False,
        env=env, stdin=subprocess.DEVNULL,
    )
    if plan.returncode:
        raise RuntimeError("Package installation simulation failed. Check the package repositories.")
    if re.search(
        r"^\s*(?:Remv |Purg )|\b[1-9][0-9]* to remove\b|"
        r"will be (?:REMOVED|DOWNGRADED)|held packages will be changed",
        plan.stdout + "\n" + plan.stderr, re.MULTILINE | re.IGNORECASE,
    ):
        raise RuntimeError("Package installation would remove or downgrade packages or change held packages.")
    actions = sorted(line for line in plan.stdout.splitlines() if line.startswith(("Inst ", "Conf ")))
    if len(actions) > 256:
        raise RuntimeError("Package transaction exceeds the supported review size.")
    return install, env, actions


def install_packages(expected_transaction=None):
    missing, reinstall = missing_packages()
    if not missing:
        if expected_transaction:
            raise RuntimeError("Package state changed. Review setup again.")
        return
    env = {"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C",
           "DEBIAN_FRONTEND": "noninteractive"}
    print("Installing required worker packages: " + ", ".join(missing), flush=True)
    update = subprocess.run(["/usr/bin/apt-get", "-o", "DPkg::Lock::Timeout=30", "update"],
                            check=False, env=env, stdin=subprocess.DEVNULL)
    if update.returncode:
        raise RuntimeError("Package index refresh failed. Check the network and retry.")
    install, env, actions = package_transaction(missing, reinstall)
    if expected_transaction is not None and actions != expected_transaction:
        raise RuntimeError("Package changes differ from the approved plan. Review setup again.")
    result = subprocess.run([*install, "-y"], check=False, env=env, stdin=subprocess.DEVNULL)
    if result.returncode:
        raise RuntimeError("Package installation failed. Check the package manager output and retry.")


def _read_sshd_config_xattrs(fd):
    listxattr = getattr(os, "listxattr", None)
    getxattr = getattr(os, "getxattr", None)
    if not callable(listxattr) or not callable(getxattr):
        raise RuntimeError("Could not preserve OpenSSH configuration metadata: xattr APIs are unavailable.")
    try:
        names = listxattr(fd)
    except OSError as error:
        unsupported = {getattr(errno, "ENOTSUP", -1), getattr(errno, "EOPNOTSUPP", -1)}
        if error.errno in unsupported:
            return {}
        raise RuntimeError(f"Could not preserve OpenSSH configuration metadata: {error}") from error
    try:
        return {name: getxattr(fd, name) for name in names}
    except OSError as error:
        raise RuntimeError(f"Could not preserve OpenSSH configuration metadata: {error}") from error


def _sshd_config_bytes(path, *, trusted_root, owner_uid):
    path = pathlib.Path(path)
    root = pathlib.Path(trusted_root)
    try:
        parts = path.relative_to(root).parts
    except ValueError as error:
        raise RuntimeError("OpenSSH configuration is outside its trusted directory.") from error
    if any(part in (".", "..") for part in parts):
        raise RuntimeError("OpenSSH configuration path contains an unsafe component.")
    current = path
    while current != root:
        info = current.lstat()
        if current == path:
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != owner_uid or info.st_mode & 0o022):
                raise RuntimeError("OpenSSH configuration must be a root-owned, non-writable regular file.")
        elif (not stat.S_ISDIR(info.st_mode) or info.st_uid != owner_uid or info.st_mode & 0o022):
            raise RuntimeError("OpenSSH configuration directory is not trusted root-owned state.")
        if stat.S_ISLNK(info.st_mode):
            raise RuntimeError("OpenSSH configuration path contains a symlink.")
        current = current.parent
    root_info = root.lstat()
    if (stat.S_ISLNK(root_info.st_mode) or not stat.S_ISDIR(root_info.st_mode) or
            root_info.st_uid != owner_uid or root_info.st_mode & 0o022):
        raise RuntimeError("OpenSSH configuration trust root is not a protected directory.")
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError as error:
        raise RuntimeError(f"Could not safely open OpenSSH configuration: {error}") from error
    try:
        opened = os.fstat(fd)
        if (not stat.S_ISREG(opened.st_mode) or opened.st_uid != owner_uid or opened.st_mode & 0o022):
            raise RuntimeError("OpenSSH configuration changed to an untrusted file.")
        xattrs = _read_sshd_config_xattrs(fd)
        data = bytearray()
        while len(data) <= SSHD_CONFIG_MAX_BYTES:
            chunk = os.read(fd, min(65536, SSHD_CONFIG_MAX_BYTES + 1 - len(data)))
            if not chunk:
                break
            data.extend(chunk)
        if len(data) > SSHD_CONFIG_MAX_BYTES:
            raise RuntimeError("OpenSSH configuration exceeds its size limit.")
        return bytes(data), stat.S_IMODE(opened.st_mode), opened.st_gid, xattrs
    finally:
        os.close(fd)


def _with_relay_sshd_policy(source):
    original = source
    lines = source.splitlines(keepends=True)
    begin = [index for index, line in enumerate(lines) if line.rstrip(b"\r\n") == SSHD_POLICY_BEGIN]
    end = [index for index, line in enumerate(lines) if line.rstrip(b"\r\n") == SSHD_POLICY_END]
    if len(begin) != len(end) or len(begin) > 1 or (begin and begin[0] >= end[0]):
        raise RuntimeError("Relay OpenSSH policy markers are malformed; configuration was left unchanged.")
    if begin:
        trailing = lines[end[0] + 1:]
        if any(line.strip() and not line.lstrip().startswith(b"#") for line in trailing):
            raise RuntimeError("Relay OpenSSH policy is not at the end of the configuration; it was left unchanged.")
        source = b"".join(lines[:begin[0]] + lines[end[0] + 1:])
    separator = b"" if not source or source.endswith(b"\n") else b"\n"
    updated = source + separator + SSHD_POLICY
    return updated, updated != original


def _pattern_may_match(patterns, target):
    entries = [part for part in patterns.split(",") if part]
    positive = [part for part in entries if not part.startswith("!")]
    negative = [part[1:] for part in entries if part.startswith("!")]
    positive_match = not positive or any(fnmatch.fnmatchcase(target, item) for item in positive)
    negative_match = any(fnmatch.fnmatchcase(target, item) for item in negative)
    return positive_match and not negative_match


def _relay_group_names():
    user = _optional_lookup(pwd.getpwnam, RELAY_USER)
    if user is None:
        return {RELAY_USER}
    try:
        gids = os.getgrouplist(RELAY_USER, user.pw_gid)
        return {grp.getgrgid(gid).gr_name for gid in gids}
    except (KeyError, OSError):
        return None


def _match_may_apply_to_relay(arguments):
    if not arguments or (len(arguments) == 1 and arguments[0].lower() in ("all", "invalid-user")):
        return True
    index = 0
    while index < len(arguments):
        criterion = arguments[index].lower()
        if criterion in ("all", "invalid-user"):
            return True
        if index + 1 >= len(arguments):
            return True
        patterns = arguments[index + 1]
        if criterion == "user" and not _pattern_may_match(patterns, RELAY_USER):
            return False
        if criterion == "group":
            group_names = _relay_group_names()
            if group_names is not None and not any(
                    _pattern_may_match(patterns, group) for group in group_names):
                return False
        # Host, address, port, version, and rdomain can match some valid
        # incoming connection. Treat those conditions conservatively.
        index += 2
    return True


def _expanded_sshd_config_lines(path, *, trusted_root, owner_uid, content=None,
                                include_root=None, stack=(), depth=0):
    if depth > 16:
        raise RuntimeError("OpenSSH configuration includes are nested too deeply.")
    path = pathlib.Path(path)
    if path in stack:
        raise RuntimeError("OpenSSH configuration contains a recursive Include.")
    if include_root is None:
        include_root = pathlib.Path(trusted_root) / "ssh"
    if depth == 0 and content is not None:
        data = content
    else:
        data, _, _, _ = _sshd_config_bytes(path, trusted_root=trusted_root, owner_uid=owner_uid)
    try:
        source_lines = data.decode("utf-8", errors="strict").splitlines()
    except UnicodeDecodeError as error:
        raise RuntimeError("OpenSSH configuration is not valid UTF-8 text.") from error
    for line in source_lines:
        try:
            words = shlex.split(line, comments=True, posix=True)
        except ValueError as error:
            raise RuntimeError("OpenSSH configuration contains malformed quoting.") from error
        if not words or words[0].lower() != "include":
            yield line
            continue
        if len(words) < 2 or any("%" in value or "~" in value for value in words[1:]):
            raise RuntimeError("OpenSSH Include uses an unsupported dynamic path.")
        for pattern in words[1:]:
            include_pattern = pathlib.Path(pattern)
            if not include_pattern.is_absolute():
                include_pattern = include_root / include_pattern
            matches = sorted(glob.glob(str(include_pattern)))
            for included in matches:
                included_path = pathlib.Path(included)
                yield from _expanded_sshd_config_lines(
                    included_path, trusted_root=trusted_root, owner_uid=owner_uid,
                    include_root=include_root, stack=(*stack, path), depth=depth + 1,
                )


def _reject_prior_relay_match(config_path, content, *, trusted_root, owner_uid):
    """Reject earlier applicable Match blocks that could win OpenSSH's first-match rule."""
    lines = _expanded_sshd_config_lines(
        config_path, trusted_root=trusted_root, owner_uid=owner_uid, content=content,
    )
    managed_policy = False
    for line in lines:
        stripped = line.strip()
        if stripped.encode("utf-8") == SSHD_POLICY_BEGIN:
            managed_policy = True
            continue
        if managed_policy:
            if stripped.encode("utf-8") == SSHD_POLICY_END:
                managed_policy = False
            continue
        try:
            words = shlex.split(line, comments=True, posix=True)
        except ValueError as error:
            raise RuntimeError("OpenSSH configuration contains malformed quoting.") from error
        if words and words[0].lower() == "match" and _match_may_apply_to_relay(words[1:]):
            raise RuntimeError(
                "An earlier OpenSSH Match block may apply to compute-relay and take precedence; "
                "configuration was left unchanged."
            )


def _replace_sshd_config(path, content, *, mode, group, owner_uid, xattrs):
    path = pathlib.Path(path)
    fd, temporary = tempfile.mkstemp(prefix=".sshd_config.compute-relay.", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
            os.fchown(stream.fileno(), owner_uid, group)
            os.fchmod(stream.fileno(), mode)
            setxattr = getattr(os, "setxattr", None)
            removexattr = getattr(os, "removexattr", None)
            if "system.posix_acl_access" not in xattrs and not callable(removexattr):
                raise RuntimeError("Could not preserve OpenSSH configuration metadata: ACL xattr API is unavailable.")
            if xattrs and not callable(setxattr):
                raise RuntimeError("Could not preserve OpenSSH configuration metadata: xattr API is unavailable.")
            # A default ACL on /etc/ssh can be inherited by the new inode.
            # fchmod does not reliably remove named ACL entries, so explicitly
            # clear that inherited ACL when the source had none.
            if "system.posix_acl_access" not in xattrs:
                try:
                    removexattr(stream.fileno(), "system.posix_acl_access")
                except OSError as error:
                    no_attribute = {
                        getattr(errno, "ENODATA", -1),
                        getattr(errno, "ENOATTR", -1),
                        getattr(errno, "ENOTSUP", -1),
                        getattr(errno, "EOPNOTSUPP", -1),
                    }
                    if error.errno not in no_attribute:
                        raise RuntimeError(
                            f"Could not remove inherited OpenSSH configuration ACL: {error}"
                        ) from error
            for name, value in xattrs.items():
                setxattr(stream.fileno(), name, value)
        temp_info = pathlib.Path(temporary).lstat()
        if (not stat.S_ISREG(temp_info.st_mode) or temp_info.st_uid != owner_uid or temp_info.st_mode & 0o022):
            raise RuntimeError("Temporary OpenSSH configuration is not trusted root-owned state.")
        os.replace(temporary, path)
        directory_fd = os.open(path.parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def _run_sshd_test(argv, *, timeout=5):
    try:
        result = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, check=False)
    except (OSError, subprocess.SubprocessError) as error:
        raise RuntimeError(f"Could not validate the Relay OpenSSH policy: {error}") from error
    if result.returncode:
        detail = (result.stderr or result.stdout or "sshd returned an error").strip()[-1000:]
        raise RuntimeError(f"OpenSSH rejected the Relay account policy: {detail}")
    return result.stdout


def _validate_relay_sshd_policy(config_path, sshd):
    config_path = str(config_path)
    sshd = str(sshd)
    _run_sshd_test([sshd, "-t", "-f", config_path])
    global_config = _run_sshd_test([sshd, "-T", "-f", config_path])
    ports = sorted({
        int(parts[1]) for line in global_config.splitlines()
        if (parts := line.split()) and len(parts) == 2 and parts[0].lower() == "port" and parts[1].isdigit()
        and 1 <= int(parts[1]) <= 65535
    })
    if not ports:
        raise RuntimeError("OpenSSH did not report a valid listener port for policy verification.")
    if len(ports) > 16:
        raise RuntimeError("OpenSSH reported too many listener ports for policy verification.")
    for port in ports:
        connection = f"user=compute-relay,host=localhost,addr=127.0.0.1,laddr=127.0.0.1,lport={port}"
        effective_text = _run_sshd_test([sshd, "-T", "-f", config_path, "-C", connection])
        effective = {}
        for line in effective_text.splitlines():
            key, separator, value = line.partition(" ")
            if separator:
                key = key.lower()
                if key == "acceptenv":
                    effective.setdefault(key, []).extend(value.strip().lower().split())
                else:
                    effective[key] = value.strip().lower()
        principals_command_disabled = (
            effective.get("authorizedprincipalscommand") == "none" and
            effective.get("trustedusercakeys") == "/dev/null"
        )
        mismatches = [
            f"{key}={effective.get(key, '<missing>')} (expected {value})"
            for key, value in SSHD_EFFECTIVE_POLICY.items()
            if not (key == "authorizedprincipalscommand" and principals_command_disabled) and
            (sorted(set(effective.get(key, []))) != sorted(value.split()) if key == "acceptenv"
             else effective.get(key) != value)
        ]
        if mismatches:
            raise RuntimeError("OpenSSH could not enforce Relay-only account policy: " + ", ".join(mismatches))


def ensure_relay_sshd_policy(*, config_path=SSHD_CONFIG, trusted_root=SSHD_CONFIG_TRUST_ROOT,
                             sshd=SSHD, owner_uid=0):
    """Install and validate restrictions before the dedicated account can use SSH."""
    path = pathlib.Path(config_path)
    _ssh_systemd_state()
    original, mode, group, xattrs = _sshd_config_bytes(
        path, trusted_root=trusted_root, owner_uid=owner_uid,
    )
    updated, changed = _with_relay_sshd_policy(original)
    _reject_prior_relay_match(path, updated, trusted_root=trusted_root, owner_uid=owner_uid)
    reload_attempted = False
    try:
        if changed:
            _replace_sshd_config(
                path, updated, mode=mode, group=group, owner_uid=owner_uid, xattrs=xattrs,
            )
        # Reload even when the managed block is already present: a prior
        # process may have crashed after replacing the file but before its
        # daemon reload completed.
        state = _ssh_systemd_state()
        for service in state["services"]:
            reload_attempted = True
            if not run(["/usr/bin/systemctl", "reload", service]):
                raise RuntimeError(f"OpenSSH could not reload the Relay-only account policy ({service}).")
        _validate_relay_sshd_policy(path, sshd)
    except (OSError, RuntimeError) as error:
        if changed:
            try:
                current, current_mode, current_group, current_xattrs = _sshd_config_bytes(
                    path, trusted_root=trusted_root, owner_uid=owner_uid,
                )
                if (current != original or current_mode != mode or current_group != group or
                        current_xattrs != xattrs):
                    _replace_sshd_config(
                        path, original, mode=mode, group=group, owner_uid=owner_uid, xattrs=xattrs,
                    )
                if reload_attempted:
                    restored_state = _ssh_systemd_state()
                    for service in restored_state["services"]:
                        if not run(["/usr/bin/systemctl", "reload", service]):
                            raise RuntimeError(f"OpenSSH could not reload restored configuration ({service}).")
            except (OSError, RuntimeError) as rollback_error:
                raise RuntimeError(
                    f"Relay SSH policy failed and the original configuration could not be restored: {rollback_error}"
                ) from error
        raise
    return changed


def _sshd_processes():
    processes = []
    try:
        entries = pathlib.Path("/proc").iterdir()
    except OSError as error:
        raise RuntimeError(f"Could not inspect running OpenSSH processes: {error}") from error
    for entry in entries:
        if not entry.name.isdigit():
            continue
        try:
            name = (entry / "comm").read_text(encoding="utf-8").strip()
        except FileNotFoundError:
            continue
        except OSError as error:
            raise RuntimeError(f"Could not inspect running OpenSSH process {entry.name}: {error}") from error
        if not name.startswith("sshd"):
            continue
        try:
            cgroups = (entry / "cgroup").read_text(encoding="utf-8").splitlines()
        except FileNotFoundError:
            continue
        except OSError as error:
            raise RuntimeError(f"Could not verify OpenSSH process {entry.name} ownership: {error}") from error
        paths = [line.rpartition(":")[2] for line in cgroups if ":" in line]
        if not paths:
            raise RuntimeError(f"Could not verify OpenSSH process {entry.name} ownership.")
        processes.append((entry.name, paths))
    return processes


def _managed_sshd_session(pid, listeners, *, proc_root=pathlib.Path("/proc")):
    """PAM can move authenticated sshd children out of the service cgroup."""
    original = proc_root / pid
    visited = set()
    while pid not in listeners:
        if pid in visited or pid in ("0", "1"):
            return False
        visited.add(pid)
        process = proc_root / pid
        try:
            executable = os.readlink(process / "exe")
            title = (process / "cmdline").read_bytes().split(b"\0", 1)[0]
            status = (process / "status").read_text(encoding="utf-8")
        except FileNotFoundError:
            return not original.exists()
        except OSError:
            return False
        if (executable != SSHD or
                re.fullmatch(rb"sshd: [^\s]+(?: \[priv\]|@[^\s]+)", title) is None):
            return False
        match = re.search(r"^PPid:\s+([0-9]+)$", status, re.MULTILINE)
        if not match:
            return False
        pid = match[1]

    try:
        descriptors = set()
        for fd in (original / "fd").iterdir():
            try:
                target = os.readlink(fd)
            except FileNotFoundError:
                continue
            if target.startswith("socket:[") and target.endswith("]"):
                descriptors.add(target[8:-1])
        if descriptors:
            for name in ("tcp", "tcp6"):
                try:
                    with (original / "net" / name).open(encoding="ascii") as sockets:
                        for line in sockets:
                            fields = line.split()
                            if len(fields) > 9 and fields[3] == "0A" and fields[9] in descriptors:
                                return False
                except FileNotFoundError:
                    if name == "tcp":
                        return not original.exists()
        return True
    except OSError:
        return not original.exists()


def _run_bounded_systemd_environment(*, timeout=3, max_bytes=SYSTEMD_MANAGER_ENV_MAX_BYTES):
    argv = ["/usr/bin/systemctl", "show-environment"]
    try:
        selector = selectors.DefaultSelector()
    except (OSError, RuntimeError) as error:
        raise RuntimeError(f"Could not prepare systemd environment inspection: {error}") from error
    try:
        process = subprocess.Popen(
            argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True,
        )
    except OSError as error:
        selector.close()
        raise RuntimeError(f"Could not inspect the systemd manager environment: {error}") from error
    streams = {process.stdout: bytearray(), process.stderr: bytearray()}
    total = 0
    deadline = time.monotonic() + timeout

    def stop_process():
        try:
            os.killpg(process.pid, 9)
        except ProcessLookupError:
            pass
        except OSError:
            try:
                process.kill()
            except OSError:
                pass

    try:
        for stream in streams:
            os.set_blocking(stream.fileno(), False)
            selector.register(stream, selectors.EVENT_READ)
        while selector.get_map():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                stop_process()
                process.wait()
                raise RuntimeError("Timed out inspecting the systemd manager environment.")
            for key, _ in selector.select(remaining):
                try:
                    chunk = os.read(key.fileobj.fileno(), min(4096, max_bytes + 1 - total))
                except BlockingIOError:
                    continue
                if not chunk:
                    selector.unregister(key.fileobj)
                    key.fileobj.close()
                    continue
                total += len(chunk)
                if total > max_bytes:
                    stop_process()
                    process.wait()
                    raise RuntimeError("Systemd manager environment exceeded its output limit.")
                streams[key.fileobj].extend(chunk)
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            stop_process()
            process.wait()
            raise RuntimeError("Timed out inspecting the systemd manager environment.")
        return_code = process.wait(timeout=remaining)
    except subprocess.TimeoutExpired as error:
        stop_process()
        process.wait()
        raise RuntimeError("Timed out inspecting the systemd manager environment.") from error
    except BaseException:
        if process.poll() is None:
            stop_process()
            process.wait()
        raise
    finally:
        selector.close()
        for stream in streams:
            if not stream.closed:
                stream.close()
    if return_code != 0:
        detail = bytes(streams[process.stderr])[-1000:].decode("utf-8", errors="replace").strip()
        raise RuntimeError(detail or "Could not inspect the systemd manager environment.")
    return bytes(streams[process.stdout])


def _validate_systemd_manager_environment():
    raw = _run_bounded_systemd_environment()
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as error:
        raise RuntimeError("Systemd manager environment is not valid UTF-8.") from error
    seen = set()
    for line in text.splitlines():
        if not line or "\x00" in line or "\r" in line:
            raise RuntimeError("Systemd manager environment is malformed.")
        name, separator, value = line.partition("=")
        if (not separator or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name) or
                name in seen):
            raise RuntimeError("Systemd manager environment is malformed.")
        seen.add(name)
        if name == "SSHD_OPTS" and value != "":
            raise RuntimeError("Systemd manager SSHD_OPTS contains command-line overrides; Relay refused sshd.")
    return True


def _environment_options_are_empty(environment, environment_files, *, trusted_root, owner_uid):
    assignments = []
    try:
        direct = shlex.split(environment, comments=False, posix=True)
    except ValueError as error:
        raise RuntimeError("OpenSSH systemd environment is malformed.") from error
    for assignment in direct:
        key, separator, value = assignment.partition("=")
        if key == "SSHD_OPTS":
            if not separator:
                raise RuntimeError("OpenSSH systemd SSHD_OPTS is malformed.")
            assignments.append(value)

    remaining = environment_files.strip()
    if remaining:
        pattern = re.compile(r"(?P<optional>-)?(?P<path>/[^\s()]+)\s+\(ignore_errors=(?:yes|no)\)")
        matches = list(pattern.finditer(remaining))
        for match in reversed(matches):
            remaining = remaining[:match.start()] + " " + remaining[match.end():]
        if remaining.strip(" []\t"):
            raise RuntimeError("OpenSSH systemd EnvironmentFiles format is unsupported.")
        for match in matches:
            optional = bool(match.group("optional"))
            path = pathlib.Path(match.group("path"))
            try:
                path.relative_to(pathlib.Path(trusted_root))
            except ValueError as error:
                raise RuntimeError("OpenSSH systemd EnvironmentFile is outside /etc.") from error
            try:
                data, _, _, _ = _sshd_config_bytes(
                    path, trusted_root=trusted_root, owner_uid=owner_uid,
                )
            except (FileNotFoundError, RuntimeError) as error:
                if optional and isinstance(error, FileNotFoundError):
                    continue
                raise RuntimeError(f"Could not validate OpenSSH EnvironmentFile {path}: {error}") from error
            try:
                lines = data.decode("utf-8", errors="strict").splitlines()
            except UnicodeDecodeError as error:
                raise RuntimeError(f"OpenSSH EnvironmentFile {path} is not UTF-8 text.") from error
            for line in lines:
                stripped = line.strip()
                if not stripped or stripped.startswith("#"):
                    continue
                if not stripped.startswith("SSHD_OPTS"):
                    continue
                key, separator, value = stripped.partition("=")
                if key != "SSHD_OPTS" or not separator:
                    raise RuntimeError(f"OpenSSH EnvironmentFile {path} has an unsupported SSHD_OPTS assignment.")
                try:
                    values = shlex.split(value, comments=True, posix=True)
                except ValueError as error:
                    raise RuntimeError(f"OpenSSH EnvironmentFile {path} has malformed SSHD_OPTS.") from error
                assignments.append(" ".join(values))
    if any(value.strip() for value in assignments):
        raise RuntimeError("OpenSSH SSHD_OPTS contains command-line overrides; Relay refused the service.")
    return True


def _validate_sshd_service_command(values, *, trusted_root, owner_uid):
    serialized = values.get("ExecStart", "")
    match = re.search(
        r"(?:^|[ {])path=([^;]+?)\s*;\s*argv\[\]=(.*?)\s*;\s*ignore_errors=",
        serialized,
    )
    if not match:
        raise RuntimeError("OpenSSH systemd ExecStart could not be verified.")
    try:
        path_parts = shlex.split(match.group(1).strip())
        argv = shlex.split(match.group(2).strip())
    except ValueError as error:
        raise RuntimeError("OpenSSH systemd ExecStart is malformed.") from error
    if len(path_parts) != 1 or path_parts[0] != SSHD or not argv or argv[0] != SSHD:
        raise RuntimeError("OpenSSH systemd service does not launch the validated sshd binary.")
    service_args = argv[1:]
    option_variable = "$SSHD_OPTS"
    if "${SSHD_OPTS}" in service_args:
        option_variable = "${SSHD_OPTS}"
    if service_args.count(option_variable) > 1 or any(
            arg not in ("-D", "-R", option_variable) for arg in service_args):
        raise RuntimeError("OpenSSH systemd ExecStart has unapproved daemon options.")
    if service_args.count("-D") != 1 or service_args.count("-R") > 1:
        raise RuntimeError("OpenSSH systemd ExecStart must use the managed foreground daemon mode.")
    _environment_options_are_empty(
        values.get("Environment", ""), values.get("EnvironmentFiles", ""),
        trusted_root=trusted_root, owner_uid=owner_uid,
    )


def _validate_live_sshd_process(pid, expected_cgroup, *, proc_root="/proc"):
    process = pathlib.Path(proc_root) / str(pid)
    try:
        executable = os.readlink(process / "exe")
        raw_cmdline = (process / "cmdline").read_bytes()
        cgroups = (process / "cgroup").read_text(encoding="utf-8").splitlines()
    except OSError as error:
        raise RuntimeError(f"Could not inspect active OpenSSH daemon process {pid}: {error}") from error
    if executable.endswith(" (deleted)") or os.path.realpath(executable) != os.path.realpath(SSHD):
        raise RuntimeError("Active OpenSSH daemon is not running the validated sshd executable.")
    process_paths = [line.rpartition(":")[2] for line in cgroups if ":" in line]
    if not expected_cgroup or expected_cgroup not in process_paths:
        raise RuntimeError("Active OpenSSH daemon is outside its reported systemd service cgroup.")
    raw_args = [part.decode("utf-8", errors="surrogateescape") for part in raw_cmdline.split(b"\0") if part]
    if not raw_args:
        raise RuntimeError("Active OpenSSH daemon has no inspectable command line.")
    if raw_args[0].startswith("sshd: "):
        title = raw_args[0][len("sshd: "):]
        if " [listener]" not in title:
            raise RuntimeError("Active OpenSSH process is not a recognizable listener.")
        command = title.split(" [listener]", 1)[0]
        try:
            argv = shlex.split(command)
        except ValueError as error:
            raise RuntimeError("Active OpenSSH listener command line is malformed.") from error
    else:
        argv = raw_args
    if not argv or argv[0] != SSHD:
        raise RuntimeError("Active OpenSSH listener command line does not identify the validated sshd binary.")
    options = argv[1:]
    if any(option not in ("-D", "-R") for option in options) or options.count("-D") != 1 or options.count("-R") > 1:
        raise RuntimeError("Active OpenSSH daemon has unapproved config or command-line overrides.")


def _ssh_systemd_state():
    _validate_systemd_manager_environment()
    services = {}
    sockets = {}
    configured_services = set()
    active_socket_triggers = {}
    listeners = set()
    units = ("ssh.service", "sshd.service", "ssh.socket", "sshd.socket")
    for unit in units:
        try:
            result = subprocess.run(
                [
                    "/usr/bin/systemctl", "show", "--property=Id", "--property=LoadState",
                    "--property=ActiveState", "--property=ControlGroup", "--property=MainPID",
                    "--property=ExecStart", "--property=Environment", "--property=EnvironmentFiles",
                    "--property=Triggers", unit,
                ],
                capture_output=True, text=True, timeout=3, check=False,
            )
        except (OSError, subprocess.SubprocessError) as error:
            raise RuntimeError(f"Could not inspect OpenSSH systemd state: {error}") from error
        if result.returncode != 0:
            raise RuntimeError(f"Could not inspect OpenSSH systemd unit {unit}.")
        if len(result.stdout) > 65536:
            raise RuntimeError(f"OpenSSH systemd unit {unit} returned excessive state data.")
        values = {}
        for line in result.stdout.splitlines():
            key, separator, value = line.partition("=")
            if separator:
                values[key] = value
        load_state = values.get("LoadState")
        active_state = values.get("ActiveState")
        if load_state == "not-found":
            continue
        if load_state == "masked":
            # A masked daemon is a known stopped state. A later Start attempt
            # will fail clearly if the owner has deliberately disabled sshd.
            continue
        if load_state != "loaded" or active_state not in ("active", "inactive", "failed"):
            raise RuntimeError(f"OpenSSH systemd unit {unit} has an unknown state.")
        if unit.endswith(".service"):
            _validate_sshd_service_command(
                values, trusted_root=pathlib.Path("/etc"), owner_uid=0,
            )
            configured_services.update((unit, values.get("Id") or unit))
        if active_state != "active":
            continue
        unit_id = values.get("Id") or unit
        control_group = values.get("ControlGroup", "")
        target = services if unit.endswith(".service") else sockets
        target[unit_id] = control_group
        if unit.endswith(".service"):
            main_pid = values.get("MainPID", "")
            if not main_pid.isdigit() or int(main_pid) <= 0:
                raise RuntimeError(f"Active OpenSSH service {unit} has no verifiable MainPID.")
            _validate_live_sshd_process(int(main_pid), control_group)
            listeners.add(main_pid)
        else:
            active_socket_triggers[unit_id] = values.get("Triggers", "").split()

    managed_groups = [path for path in services.values() if path]
    for pid, cgroups in _sshd_processes():
        if not any(
                process_path == service_path or process_path.startswith(service_path.rstrip("/") + "/")
                for process_path in cgroups for service_path in managed_groups) and not _managed_sshd_session(pid, listeners):
            raise RuntimeError(
                f"An unmanaged OpenSSH process ({pid}) is running; Relay left sshd_config unchanged."
            )
    for socket, triggers in active_socket_triggers.items():
        if len(triggers) != 1 or triggers[0] not in configured_services:
            raise RuntimeError(
                f"Active OpenSSH socket {socket} does not trigger exactly one validated sshd service."
            )
    return {"services": sorted(services), "sockets": sorted(sockets)}


def ssh_active():
    state = _ssh_systemd_state()
    return bool(state["services"] or state["sockets"])


def prepare_ssh():
    ensure_relay_sshd_policy()
    if ssh_active():
        return
    if not run(["/usr/bin/systemctl", "enable", "--now", "ssh.service"]):
        raise RuntimeError("OpenSSH could not be enabled. Existing SSH configuration was left unchanged.")
    ensure_relay_sshd_policy()


def systemd_quote(value):
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%") + '"'


def _verify_task_mountpoint(directory_fd, path, *, owner_uid, owner_gid):
    info = os.fstat(directory_fd)
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != owner_uid or info.st_gid != owner_gid or
            stat.S_IMODE(info.st_mode) != 0o700):
        raise RuntimeError("Relay task tmpfs mountpoint must be an empty, private directory.")
    if os.path.ismount(path):
        raise RuntimeError("Relay task tmpfs mountpoint is already mounted.")
    if os.listdir(directory_fd):
        raise RuntimeError("Relay task tmpfs mountpoint contains data that would be hidden.")


def ensure_task_tmpfs_mountpoint(service_uid, service_gid):
    state_dir = pathlib.Path(RELAY_STATE_DIR)
    tasks_dir = pathlib.Path(RELAY_TASKS_DIR)
    if not state_dir.is_absolute() or state_dir.parent != pathlib.Path("/var/lib") or tasks_dir != state_dir / "tasks":
        raise RuntimeError("Relay task tmpfs paths are not the fixed state paths.")
    _validate_install_resource(pathlib.Path("/"), state_dir.parent, directory=True, owner_uid=0)
    parent_fd = os.open(state_dir.parent, _DIRECTORY_FLAGS)
    state_fd = tasks_fd = -1
    try:
        parent_info = os.fstat(parent_fd)
        if parent_info.st_gid != 0:
            raise RuntimeError("Relay task state parent must be root-owned.")
        try:
            os.mkdir(state_dir.name, 0o700, dir_fd=parent_fd)
            state_created = True
        except FileExistsError:
            state_created = False
        state_fd = os.open(state_dir.name, _DIRECTORY_FLAGS, dir_fd=parent_fd)
        state_info = os.fstat(state_fd)
        if state_created:
            os.fchown(state_fd, service_uid, service_gid)
            os.fchmod(state_fd, 0o700)
            state_info = os.fstat(state_fd)
        if (not stat.S_ISDIR(state_info.st_mode) or state_info.st_uid != service_uid or
                state_info.st_gid != service_gid or stat.S_IMODE(state_info.st_mode) != 0o700):
            raise RuntimeError("Relay Worker state directory has an unexpected owner or mode.")
        try:
            os.mkdir(tasks_dir.name, 0o700, dir_fd=state_fd)
            tasks_created = True
        except FileExistsError:
            tasks_created = False
        tasks_fd = os.open(tasks_dir.name, _DIRECTORY_FLAGS, dir_fd=state_fd)
        if tasks_created:
            os.fchown(tasks_fd, 0, 0)
            os.fchmod(tasks_fd, 0o700)
        _verify_task_mountpoint(tasks_fd, tasks_dir, owner_uid=0, owner_gid=0)
    except OSError as error:
        raise RuntimeError(f"Could not safely prepare Relay task tmpfs mountpoint: {error}") from error
    finally:
        if tasks_fd >= 0:
            os.close(tasks_fd)
        if state_fd >= 0:
            os.close(state_fd)
        os.close(parent_fd)


def service_unit(runtime, app, relay_uid, relay_gid):
    return "\n".join((
        MARKER,
        "[Unit]",
        "Description=Compute Relay status worker",
        "After=network-online.target ssh.service",
        "Wants=network-online.target",
        "[Service]",
        "Type=notify",
        "NotifyAccess=main",
        f"User={RELAY_USER}",
        "Delegate=cpu memory pids",
        "DelegateSubgroup=manager",
        f"WorkingDirectory={RELAY_STATE_DIR}",
        f"Environment=HOME={RELAY_STATE_DIR}",
        "StateDirectory=compute-relay-worker",
        "StateDirectoryMode=0700",
        f"TemporaryFileSystem={RELAY_TASKS_DIR}:size={TASK_TMPFS_SIZE},nr_inodes={TASK_TMPFS_INODES},noswap,nodev,nosuid,mode=0700,uid={relay_uid},gid={relay_gid}",
        "RuntimeDirectory=compute-relay-worker",
        "RuntimeDirectoryMode=0700",
        "Environment=PYTHONDONTWRITEBYTECODE=1",
        f"ExecStart={systemd_quote(str(runtime))} {systemd_quote(str(app))} --worker-service",
        "Restart=on-failure",
        "RestartSec=5s",
        "KillMode=control-group",
        "TimeoutStopSec=15s",
        "NoNewPrivileges=yes",
        "CapabilityBoundingSet=",
        "PrivateTmp=yes",
        "ProtectHome=yes",
        "ProtectSystem=strict",
        "LimitCORE=0",
        "RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX AF_NETLINK",
        "[Install]",
        "WantedBy=multi-user.target",
        "",
    ))


def install_unit(runtime, app):
    if UNIT.is_symlink():
        raise RuntimeError("Relay's service definition path is a symlink; it was left unchanged.")
    if UNIT.exists():
        current = UNIT.read_text(encoding="utf-8")
        if MARKER not in current:
            raise RuntimeError("A service with Relay's reserved name already exists; it was left unchanged.")
    group = _relay_group(create=False)
    user = _relay_user(group, create=False)
    ensure_task_tmpfs_mountpoint(user.pw_uid, group.gr_gid)
    content = service_unit(runtime, app, user.pw_uid, group.gr_gid)
    if UNIT.exists() and UNIT.read_text(encoding="utf-8") == content:
        return False
    UNIT.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=UNIT.name + ".", dir=UNIT.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temporary, 0o644)
        os.replace(temporary, UNIT)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    if not run(["/usr/bin/systemctl", "daemon-reload"]):
        raise RuntimeError("systemd could not reload the Relay service definition.")
    return True


def _optional_lookup(lookup, name):
    try:
        return lookup(name)
    except KeyError:
        return None


def _relay_group(*, create=True):
    group = _optional_lookup(grp.getgrnam, RELAY_USER)
    if group is None:
        if not create:
            raise RuntimeError("Dedicated Relay identity is not initialized.")
        if not run(["/usr/sbin/groupadd", "--system", RELAY_USER]):
            raise RuntimeError("Could not create the dedicated Relay system group.")
        group = grp.getgrnam(RELAY_USER)
    if group.gr_gid <= 0 or group.gr_gid >= 1000 or group.gr_mem:
        raise RuntimeError("An unrelated or mismatched compute-relay group already exists.")
    return group


def _relay_user(group, *, create=True):
    user = _optional_lookup(pwd.getpwnam, RELAY_USER)
    if user is None:
        if not create:
            raise RuntimeError("Dedicated Relay identity is not initialized.")
        if not run([
            "/usr/sbin/useradd", "--system", "--gid", RELAY_USER,
            "--home-dir", RELAY_HOME, "--no-create-home", "--shell", "/bin/sh",
            "--password", "!", RELAY_USER,
        ]):
            raise RuntimeError("Could not create the dedicated Relay service account.")
        user = pwd.getpwnam(RELAY_USER)
        if not run(["/usr/bin/passwd", "-l", RELAY_USER]):
            raise RuntimeError("Could not lock the Relay service account password.")
    if (user.pw_uid < 100 or user.pw_uid >= 1000 or user.pw_gid != group.gr_gid or
            user.pw_dir != RELAY_HOME or user.pw_shell != "/bin/sh"):
        raise RuntimeError("An unrelated or mismatched compute-relay account already exists.")
    try:
        groups = os.getgrouplist(RELAY_USER, group.gr_gid)
    except OSError as error:
        raise RuntimeError("Could not verify Relay supplementary groups.") from error
    if set(groups) != {group.gr_gid}:
        raise RuntimeError("The Relay service account has unexpected supplementary groups.")
    result = subprocess.run(["/usr/bin/passwd", "-S", RELAY_USER], capture_output=True,
                            text=True, check=False)
    fields = (result.stdout or "").split()
    if result.returncode != 0 or len(fields) < 2 or fields[1] != "L":
        raise RuntimeError("The Relay service account password is not locked.")
    return user


def relay_store(service_gid, dispatcher, *, credentials_module=None, owner_uid=0):
    if credentials_module is None:
        credentials_module = load_worker_credentials(pathlib.Path(dispatcher).parents[1], owner_uid=owner_uid)
    return credentials_module.CredentialStore(root="/", root_uid=0, root_gid=0, service_gid=service_gid)


def ensure_relay_identity(runtime, dispatcher):
    """Create or strictly validate the dedicated Linux identity and root-owned state."""
    existing_group = _optional_lookup(grp.getgrnam, RELAY_USER)
    existing_user = _optional_lookup(pwd.getpwnam, RELAY_USER)
    if (existing_group is None) != (existing_user is None):
        raise RuntimeError("An incomplete or unrelated compute-relay identity already exists.")
    creating = existing_group is None
    if creating:
        relay_store(0, dispatcher).assert_clean()
    group = _relay_group(create=creating)
    user = _relay_user(group, create=creating)
    store = relay_store(group.gr_gid, dispatcher)
    if creating:
        store.initialize_layout()
        store.create_identity_marker(user.pw_uid, group.gr_gid)
    else:
        store.validate_identity_marker(user.pw_uid, group.gr_gid)
        store.validate_layout()
    store.validate_key_bindings(runtime=str(runtime), dispatcher=str(dispatcher))
    return user, group


def validate_protocol_script(app):
    script = pathlib.Path(app).with_name("worker_protocol.py")
    return _validate_install_resource(script.parents[1], script)


def validate_runtime(runtime):
    path = pathlib.Path(runtime)
    return _validate_install_resource(path.parents[2], path)


def _worker_refresh_pending(*, path=WORKER_UPDATE_PENDING, owner_uid=0):
    path = pathlib.Path(path)
    parent = path.parent.lstat()
    if (not stat.S_ISDIR(parent.st_mode) or parent.st_uid != owner_uid or parent.st_mode & 0o022):
        raise RuntimeError("The Worker update marker directory is not trusted.")
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != owner_uid or info.st_mode & 0o022):
        raise RuntimeError("The Worker update marker is not trusted.")
    return True


def _set_worker_refresh_pending(pending, *, path=WORKER_UPDATE_PENDING, owner_uid=0):
    path = pathlib.Path(path)
    _worker_refresh_pending(path=path, owner_uid=owner_uid)
    try:
        info = path.lstat()
    except FileNotFoundError:
        info = None
    if not pending:
        if info is not None:
            path.unlink()
        return
    flags = os.O_WRONLY | os.O_NOFOLLOW | os.O_CLOEXEC
    flags |= os.O_TRUNC if info is not None else os.O_CREAT | os.O_EXCL
    descriptor = os.open(path, flags, 0o644)
    try:
        current = os.fstat(descriptor)
        if not stat.S_ISREG(current.st_mode) or current.st_uid != owner_uid:
            raise RuntimeError("The Worker update marker changed during the write.")
        os.fchmod(descriptor, 0o644)
        os.write(descriptor, b"Worker refresh pending\n")
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _prepare_worker_refresh():
    """Return ready, busy, or unknown; only the new task service speaks this protocol."""
    try:
        service_uid = pwd.getpwnam(RELAY_USER).pw_uid
        directory = TASK_SOCKET.parent.lstat()
    except FileNotFoundError:
        return "ready"  # Older status-only services have no task socket.
    except KeyError:
        return "unknown"
    if (not stat.S_ISDIR(directory.st_mode) or directory.st_uid != service_uid or
            stat.S_IMODE(directory.st_mode) != 0o700):
        return "unknown"
    try:
        info = TASK_SOCKET.lstat()
    except FileNotFoundError:
        return "ready"  # A status-only service has no inference task broker.
    if (not stat.S_ISSOCK(info.st_mode) or info.st_uid != service_uid or
            stat.S_IMODE(info.st_mode) != 0o600):
        return "unknown"
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
            client.settimeout(2)
            client.connect(str(TASK_SOCKET))
            client.sendall(_UPDATE_PREPARE)
            client.shutdown(socket.SHUT_WR)
            response = client.recv(32)
    except OSError:
        return "unknown"
    if response == b"ready\n":
        return "ready"
    if response == b"busy\n":
        return "busy"
    return "unknown"


def _cancel_worker_refresh():
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
            client.settimeout(1)
            client.connect(str(TASK_SOCKET))
            client.sendall(_UPDATE_ABORT)
            client.shutdown(socket.SHUT_WR)
            return client.recv(32) == b"aborted\n"
    except OSError:
        return False


def credential_action(action):
    runtime, app = trusted_install()
    runtime = validate_runtime(runtime)
    dispatcher = validate_protocol_script(app)
    credentials_module = load_worker_credentials(pathlib.Path(dispatcher).parents[1])
    if action == "credential-add":
        ensure_relay_sshd_policy()

    raw = sys.stdin.buffer.read(credentials_module.MAX_HELPER_FRAME + 1)
    if len(raw) > credentials_module.MAX_HELPER_FRAME:
        raise RuntimeError("Credential request exceeds its size limit.")
    request = credentials_module.parse_helper_frame(raw)
    if request["action"] != action:
        raise RuntimeError("Credential request action does not match the fixed helper action.")
    if action == "credential-inference" and request["enabled"]:
        ensure_relay_sshd_policy()
    group = _relay_group(create=False)
    user = _relay_user(group, create=False)
    store = relay_store(group.gr_gid, dispatcher, credentials_module=credentials_module)
    store.validate_identity_marker(user.pw_uid, group.gr_gid)
    store.validate_layout()
    if action == "credential-add":
        result = store.add_credential(request["public_key"], runtime=str(runtime), dispatcher=str(dispatcher))
    elif action == "credential-inference":
        result = store.set_inference(request["credential_id"], request["fingerprint"], request["enabled"],
                                     runtime=str(runtime), dispatcher=str(dispatcher))
    else:
        result = store.revoke_credential(request["credential_id"], runtime=str(runtime), dispatcher=str(dispatcher))
    print(json.dumps({"ok": True, **result}, separators=(",", ":")))


def refresh_active_worker(runtime, app):
    if UNIT.is_symlink():
        return
    if not UNIT.exists():
        _set_worker_refresh_pending(False)
        return
    if not UNIT.is_file() or MARKER not in UNIT.read_text(encoding="utf-8"):
        return
    systemctl = ["/usr/bin/systemctl"]
    active = subprocess.run([*systemctl, "is-active", "--quiet", UNIT.name], check=False)
    if active.returncode != 0:
        _set_worker_refresh_pending(False)
        return
    update_state = _prepare_worker_refresh()
    if update_state != "ready":
        _set_worker_refresh_pending(True)
        print("Compute Relay: Worker refresh deferred because a task is active or its state could not be confirmed. Finish active work, then Stop and Start Worker in the app.")
        return
    try:
        install_unit(runtime, app)
        if not run([*systemctl, "try-restart", UNIT.name]):
            raise RuntimeError("The update installed, but the Worker service could not restart.")
        _set_worker_refresh_pending(False)
    except Exception:
        _cancel_worker_refresh()
        _set_worker_refresh_pending(True)
        raise


def update_desktop(*, repair=False):
    _, app = trusted_install()
    source = _validate_install_resource(app.parents[1], app.with_name("release_update.py"))
    # Serialize across app sessions and keep the lock through the Worker refresh.
    with open("/run/compute-relay-update.lock", "a", encoding="utf-8") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise RuntimeError("Another Compute Relay update is in progress.") from error
        namespace = {"__name__": "_compute_relay_release_update"}
        exec(compile(source.read_bytes(), str(source), "exec"), namespace)
        try:
            version = sys.stdin.buffer.read(32).decode("ascii").strip()
            installed = namespace["install_linux_update"](version, repair=True) if repair else namespace["install_linux_update"](version)
        except ValueError as error:
            raise RuntimeError(str(error)) from error
        if not installed:
            return
        # Debian's after-install hook already refreshed an active managed
        # Worker. A second restart here could interrupt newly submitted work.
        if _worker_refresh_pending():
            print("Compute Relay: the desktop update installed; Worker refresh is waiting for you to finish current work and Stop/Start Worker.")


def setup_plan(*, internal=False):
    """Read-only inventory for the graphical setup approval."""
    missing, reinstall = missing_packages()
    result = subprocess.run(
        ["/usr/bin/systemctl", "is-active", UNIT.name],
        capture_output=True, text=True, timeout=5, check=False,
    )
    state = result.stdout.strip()
    if state not in ("active", "inactive", "failed", "activating", "deactivating", "reloading"):
        raise RuntimeError("Could not determine the Worker service state.")
    if state in ("activating", "deactivating", "reloading"):
        raise RuntimeError("The Worker service is changing state. Check setup again shortly.")
    runtime, app = trusted_install()
    unit_matches = False
    group = _optional_lookup(grp.getgrnam, RELAY_USER)
    user = _optional_lookup(pwd.getpwnam, RELAY_USER)
    if group and user and not UNIT.is_symlink() and UNIT.is_file():
        info = UNIT.lstat()
        unit_matches = (info.st_uid == 0 and not info.st_mode & 0o022 and
                        UNIT.read_text(encoding="utf-8") == service_unit(runtime, app, user.pw_uid, group.gr_gid))
    enabled = subprocess.run(["/usr/bin/systemctl", "is-enabled", UNIT.name],
                             capture_output=True, text=True, timeout=5, check=False)
    ready = state == "active" and unit_matches and enabled.returncode == 0 and enabled.stdout.strip() == "enabled"
    changes = [{"id": name, "description": ("Repair " if reinstall else "Install ") + name,
                "privileged": True, "bytes": None} for name in missing]
    if not ready or missing:
        changes.append({"id": "worker-service", "description": "Configure and start the Relay Worker service",
                        "privileged": True, "bytes": None})
    actions = package_transaction(missing, reinstall)[2] if missing else []
    for action in actions:
        if action.startswith("Inst "):
            changes.append({"id": "apt:" + action, "description": action,
                            "privileged": True, "bytes": None})
    plan = {"changes": changes, "state": "changes" if changes else "ready", "reason": ""}
    identity = {"plan": plan, "service_state": state, "reinstall": reinstall,
                "helper": hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest(), "actions": actions}
    plan["revision"] = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
    return (plan, actions) if internal else plan


def start_worker_service(expected_transaction=None):
    runtime, app = trusted_install()
    if _optional_lookup(pwd.getpwnam, RELAY_USER) is not None:
        ensure_relay_sshd_policy()
    if expected_transaction is None:
        install_packages()
    else:
        install_packages(expected_transaction)
    prepare_ssh()
    runtime = validate_runtime(runtime)
    dispatcher = validate_protocol_script(app)
    ensure_relay_identity(runtime, dispatcher)
    unit_changed = install_unit(runtime, app)
    if not run(["/usr/bin/systemctl", "enable", UNIT.name]):
        raise RuntimeError("The Relay worker could not be enabled at boot.")
    active = subprocess.run(["/usr/bin/systemctl", "is-active", "--quiet", UNIT.name], check=False)
    refresh_pending = _worker_refresh_pending()
    if active.returncode == 0 and (unit_changed or refresh_pending):
        if _prepare_worker_refresh() != "ready":
            _set_worker_refresh_pending(True)
            raise RuntimeError(
                "The Worker is active and its tasks could not be confirmed idle. "
                "Finish current work, then Stop and Start Worker to load the installed build."
            )
        if not run(["/usr/bin/systemctl", "restart", UNIT.name]):
            raise RuntimeError("The updated Relay service could not restart. Check the service log.")
    elif active.returncode != 0:
        if not run(["/usr/bin/systemctl", "start", UNIT.name]):
            raise RuntimeError("The Relay worker service could not start. Check the service log and retry.")
    _set_worker_refresh_pending(False)
    print("Worker started. OpenSSH remains available when Relay is stopped.")


def install_ai_runtime(approval):
    """Install only the independently verified, approved upstream Debian package."""
    if (not isinstance(approval, dict) or set(approval) != {"version", "bytes", "sha256"} or
            not isinstance(approval["version"], str) or
            not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", approval["version"]) or
            type(approval["bytes"]) is not int or not 0 < approval["bytes"] <= 2147483648 or
            not isinstance(approval["sha256"], str) or not re.fullmatch(r"[a-f0-9]{64}", approval["sha256"])):
        raise RuntimeError("Invalid runtime approval.")
    _, app = trusted_install()
    root = app.parents[1]
    source = _validate_install_resource(root, root / "app" / "magnitude_release.py")
    namespace = {"__name__": "_compute_relay_magnitude_release"}
    exec(compile(source.read_bytes(), str(source), "exec"), namespace)
    try:
        offer = namespace["fetch_deb_offer"]()
        if {key: offer[key] for key in approval} != approval:
            raise RuntimeError("The runtime release changed. Review the new offer before installing.")
        arch = subprocess.run(["/usr/bin/dpkg", "--print-architecture"], capture_output=True,
                              text=True, timeout=10, check=True).stdout.strip()
        if arch != "amd64":
            raise RuntimeError("The approved runtime requires amd64 Linux.")
        staging = pathlib.Path("/var/lib")
        _validate_install_resource(pathlib.Path("/"), staging, directory=True)
        size = offer["bytes"]
        if shutil.disk_usage(staging).free < size * 3 + 256 * 1024 * 1024:
            raise RuntimeError("Insufficient space to stage and install the runtime.")
        with tempfile.TemporaryDirectory(prefix="compute-relay-runtime-", dir=staging) as directory:
            package = pathlib.Path(directory) / "runtime.deb"
            namespace["download_deb"](offer, package)
            digest = hashlib.sha256()
            with package.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
            if package.stat().st_size != size or digest.hexdigest() != offer["sha256"]:
                raise RuntimeError("The staged runtime differs from the approved release.")
            def field(name):
                return subprocess.run(["/usr/bin/dpkg-deb", "-f", str(package), name],
                                      capture_output=True, text=True, timeout=15, check=True).stdout.strip()
            version = field("Version")
            if (field("Package") != "magnitude-desktop" or field("Architecture") != "amd64" or
                    not re.fullmatch(re.escape(offer["version"]) + r"(?:-[0-9]+)?", version)):
                raise RuntimeError("The runtime package identity does not match the approved release.")
            installed = subprocess.run(
                ["/usr/bin/dpkg-query", "-W", "-f=${db:Status-Status} ${Version}", "magnitude-desktop"],
                capture_output=True, text=True, timeout=10, check=False,
            )
            fields = installed.stdout.strip().split()
            if installed.returncode == 0 and len(fields) == 2 and fields[0] == "installed":
                comparison = subprocess.run(["/usr/bin/dpkg", "--compare-versions", fields[1], "gt", version],
                                            check=False)
                if comparison.returncode == 0:
                    raise RuntimeError("Refusing to downgrade the installed runtime.")
            env = {"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C",
                   "DEBIAN_FRONTEND": "noninteractive"}
            command = ["/usr/bin/apt-get", "-o", "DPkg::Lock::Timeout=30", "--no-remove",
                       "-o", "APT::Get::allow-downgrades=false",
                       "-o", "APT::Get::allow-change-held-packages=false",
                       "-o", "APT::Ignore-Hold=false", "install", str(package)]
            simulation = subprocess.run([*command, "--simulate"], capture_output=True, text=True,
                                        env=env, stdin=subprocess.DEVNULL, timeout=60, check=False)
            output = simulation.stdout + "\n" + simulation.stderr
            if simulation.returncode or re.search(
                r"^\s*(?:Remv |Purg )|\b[1-9][0-9]* to remove\b|will be (?:REMOVED|DOWNGRADED)|held packages will be changed",
                output, re.MULTILINE | re.IGNORECASE,
            ):
                raise RuntimeError("Runtime installation would change protected packages or could not be resolved.")
            result = subprocess.run([*command, "-y"], env=env, stdin=subprocess.DEVNULL,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
            if result.returncode:
                raise RuntimeError("Runtime package installation failed. Check the package manager and retry.")
        print("Verified Magnitude runtime installed. Finish local owner setup before using models.")
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        raise RuntimeError("Could not verify or install the approved runtime.") from error


def runtime_binding(*, bind=False, previous_uid=None):
    """Bind the desktop user's broker to the restricted Worker identity."""
    try:
        caller = int(os.environ["PKEXEC_UID"])
        account = pwd.getpwuid(caller)
    except (KeyError, ValueError) as error:
        raise RuntimeError("Could not identify the approving desktop account.") from error
    if not 1000 <= caller < 60000 or account.pw_uid != caller:
        raise RuntimeError("Runtime binding requires a regular local desktop account.")
    group = _relay_group(create=False)
    directory = pathlib.Path("/etc/compute-relay")
    _validate_install_resource(pathlib.Path("/"), directory, directory=True)
    info = directory.lstat()
    if info.st_gid != group.gr_gid or stat.S_IMODE(info.st_mode) != 0o750:
        raise RuntimeError("The Relay configuration directory has unexpected permissions.")
    target = directory / "runtime-owner.json"
    with open("/run/compute-relay-runtime-binding.lock", "a", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        uid = None
        try:
            fd = os.open(target, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        except FileNotFoundError:
            pass
        else:
            with os.fdopen(fd, "rb") as stream:
                info = os.fstat(stream.fileno())
                if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_gid != group.gr_gid
                        or stat.S_IMODE(info.st_mode) != 0o640 or info.st_nlink != 1):
                    raise RuntimeError("The runtime binding has unexpected ownership or permissions.")
                raw = stream.read(1025)
                try:
                    value = json.loads(raw)
                except ValueError as error:
                    raise RuntimeError("The runtime binding is invalid.") from error
                if (len(raw) > 1024 or not isinstance(value, dict) or set(value) != {"uid"} or
                        type(value["uid"]) is not int or not 1000 <= value["uid"] < 60000):
                    raise RuntimeError("The runtime binding is invalid.")
                uid = value["uid"]
        if not bind:
            return {"uid": uid, "caller_uid": caller}
        if previous_uid is not None and type(previous_uid) is not int:
            raise RuntimeError("Invalid prior runtime owner.")
        if uid != previous_uid:
            raise RuntimeError("The runtime owner changed. Review the binding again.")
        if uid != caller:
            fd, name = tempfile.mkstemp(prefix=".runtime-owner-", dir=directory)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as stream:
                    os.fchown(stream.fileno(), 0, group.gr_gid)
                    os.fchmod(stream.fileno(), 0o640)
                    json.dump({"uid": caller}, stream, separators=(",", ":"))
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(name, target)
                dir_fd = os.open(directory, _DIRECTORY_FLAGS)
                try:
                    os.fsync(dir_fd)
                finally:
                    os.close(dir_fd)
            finally:
                if os.path.exists(name):
                    os.unlink(name)
        return {"uid": caller, "caller_uid": caller}


def main():
    if sys.argv[1:] == ["setup-plan"]:
        print(json.dumps(setup_plan(), separators=(",", ":")))
        return
    if os.geteuid() != 0:
        raise RuntimeError("This helper must be opened through the Linux graphical authorization prompt.")
    action = sys.argv[1] if len(sys.argv) == 2 else ""
    if action in ("runtime-binding", "runtime-bind"):
        if action == "runtime-bind":
            raw = sys.stdin.buffer.read(1025)
            if len(raw) > 1024:
                raise RuntimeError("Runtime binding approval exceeds its size limit.")
            try:
                request = json.loads(raw)
            except ValueError as error:
                raise RuntimeError("Invalid runtime binding approval.") from error
            if not isinstance(request, dict) or set(request) != {"previous_uid"}:
                raise RuntimeError("Invalid runtime binding approval.")
            result = runtime_binding(bind=True, previous_uid=request["previous_uid"])
        else:
            result = runtime_binding()
        print(json.dumps(result, separators=(",", ":")))
        return
    if action == "ai-install":
        raw = sys.stdin.buffer.read(1025)
        if len(raw) > 1024:
            raise RuntimeError("Runtime approval exceeds its size limit.")
        try:
            approval = json.loads(raw)
        except ValueError as error:
            raise RuntimeError("Invalid runtime approval.") from error
        install_ai_runtime(approval)
        return
    if action in ("update", "repair"):
        update_desktop(repair=action == "repair")
        return
    if action == "refresh-active-worker":
        refresh_active_worker(*trusted_install())
        return
    if action == "identity-ensure":
        runtime, app = trusted_install()
        validate_runtime(runtime)
        dispatcher = validate_protocol_script(app)
        ensure_relay_sshd_policy()
        ensure_relay_identity(runtime, dispatcher)
        print(json.dumps({"ok": True, "identity_ready": True}, separators=(",", ":")))
        return
    if action in ("credential-add", "credential-inference", "credential-revoke"):
        credential_action(action)
        return
    if action == "setup":
        approved = sys.stdin.buffer.read(66).decode("ascii").strip()
        if not re.fullmatch(r"[a-f0-9]{64}", approved):
            raise RuntimeError("Invalid setup approval.")
        with open("/run/compute-relay-setup.lock", "a", encoding="utf-8") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as error:
                raise RuntimeError("Another Worker setup is in progress.") from error
            plan, actions = setup_plan(internal=True)
            if plan["revision"] != approved:
                raise RuntimeError("Setup changes have changed. Check setup and approve again.")
            if plan["state"] == "ready":
                print("Worker service is already active.")
                return
            start_worker_service(actions if any(item["id"] == "openssh-server" or
                                               item["id"] in ("avahi-daemon", "avahi-utils")
                                               for item in plan["changes"]) else None)
        return
    if action not in ("start", "stop"):
        raise RuntimeError("Unsupported worker setup action.")
    unit = UNIT.name
    if action == "start":
        start_worker_service()
    else:
        if not run(["/usr/bin/systemctl", "disable", "--now", unit]):
            raise RuntimeError("The Relay worker could not be stopped and disabled.")
        print("Relay worker service stopped. OpenSSH and unrelated sessions were left running.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"Compute Relay worker setup: {error}", file=sys.stderr)
        raise SystemExit(1)
