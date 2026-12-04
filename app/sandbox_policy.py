"""Build the fixed Linux task syscall filter and synthetic identity files."""

import ctypes
import errno
import os
import socket
from tempfile import TemporaryFile


_ALLOW = 0x7FFF0000
_ERRNO = 0x00050000
_EQ = 4
_MASKED_EQ = 7
_NAMESPACE_FLAGS = (0x00000080, 0x00020000, 0x02000000, 0x04000000,
                    0x08000000, 0x10000000, 0x20000000, 0x40000000)
_DENIED_SYSCALLS = (
    "bpf", "perf_event_open", "userfaultfd", "ptrace", "process_vm_readv", "process_vm_writev",
    "add_key", "request_key", "keyctl", "io_uring_setup", "io_uring_enter", "io_uring_register",
    "mount", "umount2", "pivot_root", "chroot", "open_by_handle_at", "fsopen", "fsconfig",
    "fsmount", "fspick", "open_tree", "move_mount", "mount_setattr", "setns", "unshare",
)


class _Argument(ctypes.Structure):
    _fields_ = [("index", ctypes.c_uint), ("operation", ctypes.c_int),
                ("value_a", ctypes.c_uint64), ("value_b", ctypes.c_uint64)]


def _export_filter(fd: int) -> None:
    lib = ctypes.CDLL("libseccomp.so.2")
    lib.seccomp_init.argtypes = [ctypes.c_uint32]
    lib.seccomp_init.restype = ctypes.c_void_p
    lib.seccomp_release.argtypes = [ctypes.c_void_p]
    lib.seccomp_release.restype = None
    lib.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    lib.seccomp_rule_add_array.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int,
                                           ctypes.c_uint, ctypes.POINTER(_Argument)]
    lib.seccomp_export_bpf.argtypes = [ctypes.c_void_p, ctypes.c_int]
    context = lib.seccomp_init(_ALLOW)
    if not context:
        raise RuntimeError("Could not initialize the task syscall filter.")

    def deny(name: str, error: int, argument: _Argument | None = None) -> None:
        number = lib.seccomp_syscall_resolve_name(name.encode("ascii"))
        result = lib.seccomp_rule_add_array(context, _ERRNO | error, number, argument is not None, argument)
        if result:
            raise RuntimeError(f"Could not apply the task syscall rule for {name}: {result}.")

    try:
        for name in _DENIED_SYSCALLS:
            deny(name, errno.EPERM)
        for flag in _NAMESPACE_FLAGS:
            deny("clone", errno.EPERM, _Argument(0, _MASKED_EQ, flag, flag))
        # glibc falls back to clone for normal subprocesses and threads on ENOSYS.
        deny("clone3", errno.ENOSYS)
        for family in (socket.AF_NETLINK, socket.AF_PACKET, socket.AF_VSOCK):
            deny("socket", errno.EAFNOSUPPORT, _Argument(0, _EQ, family, 0))
        if lib.seccomp_export_bpf(context, fd):
            raise RuntimeError("Could not export the task syscall filter.")
    finally:
        lib.seccomp_release(context)


def task_policy(resources):
    """Return Bubblewrap options and descriptors kept open until it starts."""
    policy = resources.enter_context(TemporaryFile())
    _export_filter(policy.fileno())
    policy.seek(0)
    arguments = ["--seccomp", str(policy.fileno())]
    descriptors = [policy.fileno()]
    uid, gid = os.geteuid(), os.getegid()
    for name, data in (
        ("passwd", f"relay:x:{uid}:{gid}:Relay task:/home/relay:/bin/sh\n"),
        ("group", f"relay:x:{gid}:\n"),
    ):
        identity = resources.enter_context(TemporaryFile())
        identity.write(data.encode("ascii"))
        identity.seek(0)
        arguments += ["--perms", "0444", "--ro-bind-data", str(identity.fileno()), f"/etc/{name}"]
        descriptors.append(identity.fileno())
    return arguments, tuple(descriptors)
