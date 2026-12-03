"""Disposable CI probe for the VM foundation, not app isolation acceptance."""

from pathlib import Path
import subprocess
import tempfile

from app.worker_vm import INSTANCE, WorkerVM


def main():
    # Short paths avoid Lima's SSH UNIX socket length limit.
    temporary = tempfile.mkdtemp(prefix="cr-vm-", dir="/tmp")
    root = Path(temporary).resolve()
    sentinel = root / "owner-secret"
    sentinel.write_text("host-only-sentinel", encoding="utf-8")
    vm = WorkerVM(root / "lima")
    vm.create()
    started = False
    try:
        vm._run(["start", INSTANCE], timeout=900)
        started = True
        assert vm.status() == "Running"
        guest_probe = (
            "import pathlib,sys; p=pathlib.Path(sys.argv[1]); "
            "assert not p.exists(), 'Host sentinel is visible'; "
            "m=pathlib.Path('/proc/self/mountinfo').read_text(); "
            "assert not any(t in m for t in (' - virtiofs ', ' - 9p ', 'sshfs')), 'Host file sharing is mounted'; "
            "p.parent.mkdir(parents=True,exist_ok=True); p.write_text('guest-only-change'); "
            "print('Guest filesystem probe passed')"
        )
        print(vm._run(["shell", "--workdir", "/", INSTANCE, "python3", "-c", guest_probe, str(sentinel)], timeout=60))
        assert sentinel.read_text() == "host-only-sentinel", "Guest changed the Host sentinel"
        print("VM foundation probe passed; app transport and inference are not covered.")
    finally:
        # CI disposes of its runner; retain fixture files for diagnosis, never delete VM disks here.
        try:
            vm._run(["stop", "--force", INSTANCE], timeout=120)
        except (RuntimeError, subprocess.TimeoutExpired):
            if started:
                raise


if __name__ == "__main__":
    main()
