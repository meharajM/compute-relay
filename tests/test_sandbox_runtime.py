from __future__ import annotations

import io
import json
from concurrent.futures import CancelledError
import os
import signal
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from app import sandbox_runtime
from app.sandbox_runtime import CgroupRoot, Sandbox, TASK_LIMITS, TaskCgroup


class TaskWorkspaceStorageTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="relay-storage-test-", dir=str(Path.home()))
        self.state_directory = Path(self.temporary.name) / "state"
        self.state_directory.mkdir(mode=0o700)
        (self.state_directory / "tasks").mkdir(mode=0o700)
        self.storage_patcher = patch.object(sandbox_runtime, "TASK_STORAGE_ROOT", self.state_directory)
        self.storage_patcher.start()
        tmpfs = patch.object(sandbox_runtime, "_verify_task_tmpfs")
        self.addCleanup(tmpfs.stop)
        self.verify_tmpfs = tmpfs.start()

    def tearDown(self):
        self.storage_patcher.stop()
        self.temporary.cleanup()

    def test_workspace_is_created_under_private_root_and_fd_pins_directory(self):
        task_id, workspace, descriptors = sandbox_runtime._create_task_workspace()
        try:
            self.assertRegex(task_id, r"\A[0-9a-f]{32}\Z")
            self.assertEqual(workspace, self.state_directory / "tasks" / task_id / "workspace")
            self.assertTrue(workspace.is_dir())
            for name, descriptor in descriptors.items():
                path = workspace.parent / name
                self.assertEqual(os.fstat(descriptor).st_ino, path.stat().st_ino)
                self.assertEqual(path.stat().st_mode & 0o777, 0o700)
        finally:
            for descriptor in descriptors.values():
                os.close(descriptor)

    def test_invalid_or_missing_task_mount_does_not_create_workspace(self):
        tasks = self.state_directory / "tasks"
        self.verify_tmpfs.side_effect = RuntimeError("invalid tmpfs")
        with self.assertRaisesRegex(RuntimeError, "invalid tmpfs"):
            sandbox_runtime._create_task_workspace()
        self.assertEqual(list(tasks.iterdir()), [])
        tasks.rmdir()
        with self.assertRaises(FileNotFoundError):
            sandbox_runtime._create_task_workspace()
        self.assertFalse(tasks.exists())

    def test_bubblewrap_binds_storage_and_gpu_before_read_only_remounts(self):
        task_id, workspace, descriptors = sandbox_runtime._create_task_workspace()
        box = self._sandbox_for_workspace(task_id, workspace, descriptors)
        task_cgroup = self._removed_cgroup(task_id)
        box._cgroups = SimpleNamespace(create_task=lambda _task_id: task_cgroup)
        render_node = Path("/dev/dri/renderD128")
        render_stat = SimpleNamespace(st_mode=stat.S_IFCHR | 0o600, st_rdev=0)
        original_is_symlink = Path.is_symlink
        original_lstat = Path.lstat
        captured = {}

        def is_symlink(path):
            return False if path == render_node else original_is_symlink(path)

        def lstat(path):
            return render_stat if path == render_node else original_lstat(path)

        def capture_command(argv, _task, *, pass_fds, **_kwargs):
            captured["argv"] = argv
            captured["pass_fds"] = pass_fds
            raise RuntimeError("stop after command capture")

        with patch.object(sandbox_runtime, "_bubblewrap_path", return_value="/usr/bin/bwrap"), \
             patch.object(sandbox_runtime, "task_policy", return_value=([], ())), \
             patch.object(Path, "glob", return_value=[render_node]), \
             patch.object(Path, "is_symlink", new=is_symlink), \
             patch.object(Path, "lstat", new=lstat), \
             patch.object(sandbox_runtime.os, "major", return_value=226), \
             patch.object(sandbox_runtime, "_launch_in_cgroup", side_effect=capture_command), \
             patch.object(sandbox_runtime, "_cleanup_task_cgroup"):
            with self.assertRaisesRegex(RuntimeError, "stop after command capture"):
                box.run(["true"], gpu=True)

        argv = captured["argv"]
        bind_targets = [argv[index + 2] for index, item in enumerate(argv[:-2]) if item == "--bind-fd"]
        self.assertEqual(bind_targets, ["/tmp", "/home/relay", "/workspace", "/dev/shm"])
        self.assertEqual(len(captured["pass_fds"]), 4)
        gpu_bind_index = argv.index(str(render_node)) - 1
        proc_readonly_index = argv.index("--remount-ro")
        root_readonly_index = argv.index("--remount-ro", proc_readonly_index + 1)
        self.assertEqual(argv[gpu_bind_index + 1:gpu_bind_index + 3], [str(render_node), str(render_node)])
        self.assertEqual(argv[proc_readonly_index + 1], "/proc")
        self.assertEqual(argv[root_readonly_index + 1], "/")
        self.assertLess(gpu_bind_index, proc_readonly_index)
        self.assertLess(proc_readonly_index, root_readonly_index)
        box.delete_workspace()

    def test_only_one_workspace_can_exist_until_explicit_deletion(self):
        start = threading.Barrier(3)
        results, errors = [], []

        def create_workspace():
            start.wait(3)
            try:
                results.append(sandbox_runtime._create_task_workspace())
            except Exception as error:
                errors.append(error)

        creators = [threading.Thread(target=create_workspace) for _ in range(2)]
        for creator in creators:
            creator.start()
        start.wait(3)
        for creator in creators:
            creator.join(5)
        self.assertTrue(all(not creator.is_alive() for creator in creators))
        self.assertEqual(len(results), 1)
        self.assertEqual(len(errors), 1)
        self.assertRegex(str(errors[0]), "undeleted Relay task workspace")

        task_id, workspace, descriptors = results[0]
        box = self._sandbox_for_workspace(task_id, workspace, descriptors)
        box.close()  # Closing preserves the result and still occupies the task root.
        with self.assertRaisesRegex(RuntimeError, "undeleted Relay task workspace"):
            sandbox_runtime._create_task_workspace()
        box.delete_workspace()

        next_id, next_workspace, next_descriptor = sandbox_runtime._create_task_workspace()
        next_box = self._sandbox_for_workspace(next_id, next_workspace, next_descriptor)
        next_box.delete_workspace()

    def test_task_directory_rejects_device_changes(self):
        task_id, _workspace, descriptors = sandbox_runtime._create_task_workspace()
        for descriptor in descriptors.values():
            os.close(descriptor)
        owner_uid, owner_gid = os.geteuid(), os.getegid()
        state_fd = sandbox_runtime._open_storage_root(owner_uid, owner_gid)
        try:
            tasks_fd = sandbox_runtime._open_task_directory(
                state_fd, "tasks", owner_uid=owner_uid, owner_gid=owner_gid, device=None,
            )
            try:
                tasks_device = os.fstat(tasks_fd).st_dev
                with self.assertRaises(RuntimeError):
                    sandbox_runtime._open_task_directory(
                        tasks_fd, task_id, owner_uid=owner_uid, owner_gid=owner_gid,
                        device=tasks_device + 1,
                    )
            finally:
                os.close(tasks_fd)
        finally:
            os.close(state_fd)

    def test_state_and_tasks_symlinks_are_rejected(self):
        outside = Path(self.temporary.name) / "outside"
        outside.mkdir(mode=0o700)
        sentinel = outside / "sentinel"
        sentinel.write_text("unchanged", encoding="utf-8")

        state_target = Path(self.temporary.name) / "state-target"
        self.state_directory.rename(state_target)
        self.state_directory.symlink_to(state_target, target_is_directory=True)
        with self.assertRaises(OSError):
            sandbox_runtime._create_task_workspace()
        self.assertEqual(sentinel.read_text(encoding="utf-8"), "unchanged")

        self.state_directory.unlink()
        state_target.rename(self.state_directory)
        (self.state_directory / "tasks").rmdir()
        (self.state_directory / "tasks").symlink_to(outside, target_is_directory=True)
        with self.assertRaises(OSError):
            sandbox_runtime._create_task_workspace()
        self.assertEqual(sentinel.read_text(encoding="utf-8"), "unchanged")

    def test_replacement_between_mkdir_and_open_does_not_follow_symlink(self):
        outside = Path(self.temporary.name) / "outside"
        outside.mkdir(mode=0o700)
        sentinel = outside / "sentinel"
        sentinel.write_text("unchanged", encoding="utf-8")
        original_mkdir = os.mkdir

        def replace_workspace(name, mode=0o777, *, dir_fd=None):
            original_mkdir(name, mode, dir_fd=dir_fd)
            if name == "workspace":
                os.rmdir(name, dir_fd=dir_fd)
                os.symlink(str(outside), name, dir_fd=dir_fd)

        with patch.object(sandbox_runtime.os, "mkdir", side_effect=replace_workspace):
            with self.assertRaises(OSError):
                sandbox_runtime._create_task_workspace()
        self.assertEqual(sentinel.read_text(encoding="utf-8"), "unchanged")
        self.assertEqual(list((self.state_directory / "tasks").iterdir()), [])

    def _sandbox_for_workspace(self, task_id, workspace, descriptors):
        box = Sandbox.__new__(Sandbox)
        box.task_id = task_id
        box.workspace = workspace
        box._task_fds = descriptors
        box._workspace_fd = descriptors["workspace"]
        box._task_started = False
        box._latest_task_cgroup = None
        box._workspace_deleted = False
        return box

    def _removed_cgroup(self, task_id):
        cgroup_path = Path(self.temporary.name) / f"cgroup-{task_id}"
        cgroup_path.mkdir(mode=0o700)
        (cgroup_path / "cgroup.events").write_text("populated 0\n", encoding="ascii")
        task_cgroup = TaskCgroup(cgroup_path, task_id)
        task_cgroup.wait_empty()
        (cgroup_path / "cgroup.events").unlink()
        task_cgroup.remove()
        return task_cgroup

    def test_read_result_requires_latest_removed_cgroup_and_open_workspace(self):
        task_id, workspace, descriptors = sandbox_runtime._create_task_workspace()
        with self._sandbox_for_workspace(task_id, workspace, descriptors) as box:
            result = workspace / sandbox_runtime.TASK_RESULT_NAME
            data = b"\x00\xffopaque result"
            result.write_bytes(data)
            with self.assertRaisesRegex(RuntimeError, "requires the latest removed task cgroup"):
                box.read_result_artifact()
            box._task_started = True
            box._latest_task_cgroup = self._removed_cgroup("0" * 32)
            with self.assertRaisesRegex(RuntimeError, "requires the latest removed task cgroup"):
                box.read_result_artifact()
            box._latest_task_cgroup = self._removed_cgroup(task_id)
            with sandbox_runtime._TASK_RUN_LOCK:
                with self.assertRaisesRegex(RuntimeError, "while a Worker task is running"):
                    box.read_result_artifact()
            self.assertEqual(box.read_result_artifact(), data)
            box.delete_workspace()
            self.assertFalse(workspace.parent.exists())
            with self.assertRaisesRegex(RuntimeError, "workspace is closed"):
                box.read_result_artifact()

    def test_read_result_rejects_oversize_links_and_nonregular_files(self):
        task_id, workspace, descriptors = sandbox_runtime._create_task_workspace()
        with self._sandbox_for_workspace(task_id, workspace, descriptors) as box:
            box._task_started = True
            box._latest_task_cgroup = self._removed_cgroup(task_id)
            result = workspace / sandbox_runtime.TASK_RESULT_NAME
            with self.assertRaises(FileNotFoundError):
                box.read_result_artifact()
            limit = sandbox_runtime.TASK_RESULT_MAX_BYTES
            with result.open("wb") as stream:
                stream.truncate(limit)
            self.assertEqual(len(box.read_result_artifact()), limit)
            with result.open("r+b") as stream:
                stream.truncate(limit + 1)
            with self.assertRaisesRegex(RuntimeError, "exceeds its size limit"):
                box.read_result_artifact()
            result.unlink()
            fixture = workspace / "sample"
            fixture.write_bytes(b"sample data")
            for create in (lambda: result.symlink_to(fixture.name),
                           lambda: os.link(fixture, result), lambda: os.mkfifo(result)):
                create()
                with self.assertRaisesRegex(RuntimeError, "must be a regular file"):
                    box.read_result_artifact()
                result.unlink()

    def test_delete_requires_latest_removed_cgroup_and_rejects_traversal(self):
        task_id, workspace, descriptors = sandbox_runtime._create_task_workspace()
        box = self._sandbox_for_workspace(task_id, workspace, descriptors)
        outside = Path(self.temporary.name) / "outside"
        outside.mkdir(mode=0o700)
        sentinel = outside / "sentinel"
        sentinel.write_text("unchanged", encoding="utf-8")
        (workspace / "escape").symlink_to(sentinel)
        restricted = workspace / "restricted"
        restricted.mkdir()
        (restricted / "file").write_text("remove", encoding="utf-8")
        restricted.chmod(0)

        with self.assertRaises(ValueError):
            sandbox_runtime._delete_task_workspace("../outside")
        cgroup_path = Path(self.temporary.name) / "cgroup"
        cgroup_path.mkdir(mode=0o700)
        cgroup_events = cgroup_path / "cgroup.events"
        cgroup_events.write_text("populated 1\n", encoding="ascii")
        task_cgroup = TaskCgroup(cgroup_path, task_id)
        box._task_started = True
        box._latest_task_cgroup = task_cgroup
        with self.assertRaises(RuntimeError):
            box.delete_workspace()
        cgroup_events.write_text("populated 0\n", encoding="ascii")
        task_cgroup.wait_empty()
        with self.assertRaises(RuntimeError):
            task_cgroup.add_process(1234)
        other_task_cgroup = self._removed_cgroup("0" * 32)
        box._latest_task_cgroup = other_task_cgroup
        with self.assertRaises(RuntimeError):
            box.delete_workspace()
        self.assertTrue(workspace.is_dir())

        cgroup_events.unlink()
        task_cgroup.remove()
        self.assertTrue(task_cgroup.removed)
        with self.assertRaises(RuntimeError):
            task_cgroup.add_process(1234)
        box._latest_task_cgroup = task_cgroup
        box.delete_workspace()
        self.assertFalse(workspace.parent.exists())
        self.assertEqual(sentinel.read_text(encoding="utf-8"), "unchanged")
        self.assertTrue(box._workspace_deleted)
        self.assertIsNone(box._workspace_fd)

    def test_delete_is_rejected_while_a_run_holds_the_lifecycle_lock(self):
        task_id, workspace, descriptors = sandbox_runtime._create_task_workspace()
        box = self._sandbox_for_workspace(task_id, workspace, descriptors)
        entered, release = threading.Event(), threading.Event()
        errors = []

        def active_run(_argv, **_kwargs):
            entered.set()
            if not release.wait(5):
                raise RuntimeError("test did not release active run")

        with patch.object(box, "_run_task", side_effect=active_run):
            runner = threading.Thread(target=lambda: self._capture_error(lambda: box.run(["true"]), errors))
            runner.start()
            self.assertTrue(entered.wait(3), "run did not enter its task body")
            try:
                with self.assertRaisesRegex(RuntimeError, "while a Worker task is running"):
                    box.delete_workspace()
                self.assertTrue(workspace.is_dir())
                self.assertIsNotNone(box._workspace_fd)
            finally:
                release.set()
                runner.join(5)
        self.assertFalse(runner.is_alive(), "active run did not finish")
        self.assertFalse(errors, errors)
        box.close()

    def test_close_is_rejected_while_a_run_holds_the_lifecycle_lock(self):
        task_id, workspace, descriptors = sandbox_runtime._create_task_workspace()
        box = self._sandbox_for_workspace(task_id, workspace, descriptors)
        entered, release = threading.Event(), threading.Event()
        errors = []

        def active_run(_argv, **_kwargs):
            entered.set()
            if not release.wait(5):
                raise RuntimeError("test did not release active run")

        with patch.object(box, "_run_task", side_effect=active_run):
            runner = threading.Thread(target=lambda: self._capture_error(lambda: box.run(["true"]), errors))
            runner.start()
            self.assertTrue(entered.wait(3), "run did not enter its task body")
            try:
                with self.assertRaisesRegex(RuntimeError, "while a Worker task is running"):
                    box.close()
                self.assertIsNotNone(os.fstat(box._workspace_fd))
            finally:
                release.set()
                runner.join(5)
        self.assertFalse(runner.is_alive(), "active run did not finish")
        self.assertFalse(errors, errors)
        box.close()
        self.assertIsNone(box._workspace_fd)
        self.assertTrue(workspace.is_dir())

    def test_new_run_invalidates_a_stale_removed_cgroup(self):
        task_id, workspace, descriptors = sandbox_runtime._create_task_workspace()
        box = self._sandbox_for_workspace(task_id, workspace, descriptors)
        box._task_started = True
        old_task_cgroup = self._removed_cgroup(task_id)
        box._latest_task_cgroup = old_task_cgroup
        cgroup_path = Path(self.temporary.name) / "new-task-cgroup"
        cgroup_root = SimpleNamespace(
            create_task=lambda workspace_id: self._create_test_cgroup(cgroup_path, workspace_id),
        )
        box._cgroups = cgroup_root
        entered, release = threading.Event(), threading.Event()
        errors = []

        def stop_after_cgroup_creation(*_args, **_kwargs):
            entered.set()
            if not release.wait(5):
                raise RuntimeError("test did not release active run")
            raise RuntimeError("synthetic stop after task cgroup creation")

        def clean_test_cgroup(task, _process):
            task._empty = True
            task.path.rmdir()
            task._removed = True
            raise RuntimeError("synthetic cleanup error after cgroup removal")

        with patch.object(sandbox_runtime, "_bubblewrap_path", return_value="/usr/bin/bwrap"), \
             patch.object(sandbox_runtime, "task_policy", return_value=([], ())), \
             patch.object(sandbox_runtime, "_launch_in_cgroup", side_effect=stop_after_cgroup_creation), \
             patch.object(sandbox_runtime, "_cleanup_task_cgroup", side_effect=clean_test_cgroup):
            runner = threading.Thread(target=lambda: self._capture_error(lambda: box.run(["true"]), errors))
            runner.start()
            self.assertTrue(entered.wait(3), "new run did not reach the launcher")
            self.assertIsNone(box._latest_task_cgroup)
            try:
                with self.assertRaisesRegex(RuntimeError, "while a Worker task is running"):
                    box.delete_workspace()
            finally:
                release.set()
                runner.join(5)
        self.assertFalse(runner.is_alive(), "new run did not finish")
        self.assertEqual(len(errors), 1)
        self.assertRegex(str(errors[0]), "synthetic cleanup error after cgroup removal")
        self.assertIsNot(box._latest_task_cgroup, old_task_cgroup)
        self.assertEqual(box._latest_task_cgroup.workspace_id, task_id)
        box.delete_workspace()
        self.assertFalse(workspace.parent.exists())

    def test_invalid_arguments_and_failed_cgroup_creation_keep_existing_proof(self):
        for fail_during in ("validation", "cgroup creation"):
            with self.subTest(fail_during=fail_during):
                task_id, workspace, descriptors = sandbox_runtime._create_task_workspace()
                box = self._sandbox_for_workspace(task_id, workspace, descriptors)
                old_task_cgroup = self._removed_cgroup(task_id)
                box._task_started = True
                box._latest_task_cgroup = old_task_cgroup
                if fail_during == "validation":
                    with self.assertRaises(ValueError):
                        box.run([])
                else:
                    box._cgroups = SimpleNamespace(
                        create_task=Mock(side_effect=RuntimeError("synthetic cgroup creation failure")),
                    )
                    with patch.object(sandbox_runtime, "_bubblewrap_path", return_value="/usr/bin/bwrap"):
                        with self.assertRaisesRegex(RuntimeError, "synthetic cgroup creation failure"):
                            box.run(["true"])
                self.assertIs(box._latest_task_cgroup, old_task_cgroup)
                box.delete_workspace()
                self.assertFalse(workspace.parent.exists())

    def test_failed_workspace_deletion_can_be_retried(self):
        task_id, workspace, descriptors = sandbox_runtime._create_task_workspace()
        box = self._sandbox_for_workspace(task_id, workspace, descriptors)
        actual_delete = sandbox_runtime._delete_task_workspace
        with patch.object(sandbox_runtime, "_delete_task_workspace", side_effect=OSError("synthetic cleanup failure")):
            with self.assertRaisesRegex(OSError, "synthetic cleanup failure"):
                box.delete_workspace()
        self.assertFalse(box._workspace_deleted)
        self.assertIsNone(box._workspace_fd)
        self.assertTrue(workspace.is_dir())
        with patch.object(sandbox_runtime, "_delete_task_workspace", wraps=actual_delete) as retry:
            box.delete_workspace()
        retry.assert_called_once_with(task_id)
        self.assertTrue(box._workspace_deleted)
        self.assertFalse(workspace.parent.exists())

    def _create_test_cgroup(self, path, workspace_id):
        path.mkdir(mode=0o700)
        return TaskCgroup(path, workspace_id)

    def test_run_is_rejected_after_workspace_deletion(self):
        task_id, workspace, descriptors = sandbox_runtime._create_task_workspace()
        box = self._sandbox_for_workspace(task_id, workspace, descriptors)
        box.delete_workspace()
        self.assertFalse(workspace.parent.exists())
        with self.assertRaisesRegex(RuntimeError, "deleted"):
            box.run(["true"])

    def test_closed_workspace_rejects_future_runs_with_closed_message(self):
        task_id, workspace, descriptors = sandbox_runtime._create_task_workspace()
        box = self._sandbox_for_workspace(task_id, workspace, descriptors)
        box.close()
        with self.assertRaisesRegex(RuntimeError, "closed"):
            box.run(["true"])
        self.assertTrue(workspace.is_dir())

    @staticmethod
    def _capture_error(function, errors):
        try:
            function()
        except Exception as error:
            errors.append(error)

    def test_cleanup_uses_available_descriptor_relative_apis(self):
        self.assertIn(os.open, os.supports_dir_fd)
        self.assertIn(os.stat, os.supports_dir_fd)
        self.assertIn(os.chmod, os.supports_dir_fd)
        self.assertIn(os.rmdir, os.supports_dir_fd)
        self.assertIn(os.unlink, os.supports_dir_fd)


class TaskTmpfsMountTests(unittest.TestCase):
    def test_mount_matches_open_fd_and_enforces_options_and_limits(self):
        target = str(sandbox_runtime.TASK_STORAGE_ROOT / "tasks")
        valid = f"42 1 0:9 / {target} rw,nosuid,nodev - tmpfs tmpfs rw,noswap\n"
        cases = (
            ("valid", valid, 524288, 65536),
            ("different mount ID", valid.replace("42 ", "43 ", 1), 524288, 65536),
            ("wrong target", valid.replace(target, "/elsewhere"), 524288, 65536),
            ("subdirectory bind", valid.replace("0:9 / ", "0:9 /subdir "), 524288, 65536),
            ("disk filesystem", valid.replace("- tmpfs", "- ext4"), 524288, 65536),
            ("swap allowed", valid.replace(",noswap", ""), 524288, 65536),
            ("devices allowed", valid.replace(",nodev", ""), 524288, 65536),
            ("setuid allowed", valid.replace(",nosuid", ""), 524288, 65536),
            ("noexec", valid.replace(",nodev", ",nodev,noexec"), 524288, 65536),
            ("read-only", valid.replace("rw,nosuid", "ro,nosuid"), 524288, 65536),
            ("unlimited size", valid, 0, 65536),
            ("unlimited inodes", valid, 524288, 0),
            ("oversized", valid, 524289, 65536),
            ("too many inodes", valid, 524288, 65537),
        )
        for label, mountinfo, blocks, inodes in cases:
            with self.subTest(label=label), \
                 patch.object(Path, "read_text", return_value="pos:\t0\nmnt_id:\t42\n"), \
                 patch.object(Path, "open", return_value=io.StringIO(mountinfo)), \
                 patch.object(os, "fstatvfs", return_value=SimpleNamespace(
                     f_blocks=blocks, f_frsize=4096, f_files=inodes,
                 )) as fstatvfs:
                if label == "valid":
                    sandbox_runtime._verify_task_tmpfs(17)
                    fstatvfs.assert_called_once_with(17)
                else:
                    with self.assertRaisesRegex(RuntimeError, "task storage must be"):
                        sandbox_runtime._verify_task_tmpfs(17)


class FakeTaskCgroup(TaskCgroup):
    """Models call order only; ordinary files cannot enforce cgroup semantics."""

    def __init__(self, root, workspace_id=None):
        super().__init__(Path("/unused-fake-cgroup"), workspace_id)
        self.root = root
        self.pid = None

    def add_process(self, pid):
        self.pid = pid
        self.root.events.append("move")
        if self.root.block_move:
            self.root.moved.set()
            if not self.root.release.wait(5):
                raise RuntimeError("test did not release launcher")

    def kill(self):
        self.root.events.append("kill")
        if self.pid is not None:
            try:
                os.killpg(self.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

    def wait_empty(self):
        self.root.events.append("empty")
        self._empty = True

    def remove(self):
        self.root.events.append("remove")
        self._removed = True


class FakeCgroupRoot:
    def __init__(self):
        self.events = []
        self.block_move = False
        self.moved = threading.Event()
        self.release = threading.Event()
        self.task = None

    def create_task(self, workspace_id=None):
        self.task = FakeTaskCgroup(self, workspace_id)
        return self.task


class CgroupV2Tests(unittest.TestCase):
    def _current_service(self, proc_cgroup, cgroup_mount, *, euid=None, service_uid=None):
        actual_uid = os.geteuid()
        euid = actual_uid if euid is None else euid
        service_uid = euid if service_uid is None else service_uid
        with patch.object(sandbox_runtime.os, "geteuid", return_value=euid), \
             patch.object(sandbox_runtime.pwd, "getpwnam", return_value=SimpleNamespace(pw_uid=service_uid)):
            return CgroupRoot.for_current_service(proc_cgroup, cgroup_mount)

    def _tree(self, temporary):
        base = Path(temporary)
        mount = base / "sys/fs/cgroup"
        root = mount / "system.slice/compute-relay-worker.service"
        manager = root / "manager"
        manager.mkdir(parents=True)
        (base / "proc-cgroup").write_text(
            "0::/system.slice/compute-relay-worker.service/manager\n", encoding="ascii",
        )
        (root / "cgroup.controllers").write_text("cpu memory pids\n", encoding="ascii")
        (root / "cgroup.subtree_control").write_text("cpu memory pids\n", encoding="ascii")
        (root / "cgroup.procs").write_text("", encoding="ascii")
        (manager / "cgroup.procs").write_text(f"{os.getpid()}\n", encoding="ascii")
        (manager / "cgroup.kill").write_text("", encoding="ascii")
        (manager / "cgroup.events").write_text("populated 1\nfrozen 0\n", encoding="ascii")
        for name in TASK_LIMITS:
            (manager / name).write_text("", encoding="ascii")
        return base / "proc-cgroup", mount, root

    def test_service_cgroup_requires_unified_delegation_and_empty_parent(self):
        with tempfile.TemporaryDirectory() as temporary:
            proc_cgroup, mount, root = self._tree(temporary)
            self._current_service(proc_cgroup, mount)
            proc_cgroup.write_text("5:cpu,cpuacct:/legacy\n", encoding="ascii")
            with self.assertRaisesRegex(RuntimeError, "Unified cgroup v2"):
                self._current_service(proc_cgroup, mount)
            proc_cgroup.write_text(
                "0::/system.slice/compute-relay-worker.service/manager\n", encoding="ascii",
            )
            (root / "cgroup.subtree_control").write_text("cpu pids\n", encoding="ascii")
            self._current_service(proc_cgroup, mount)
            self.assertEqual((root / "cgroup.subtree_control").read_text(encoding="ascii"), "+memory")
            (root / "cgroup.controllers").write_text("cpu pids\n", encoding="ascii")
            with self.assertRaisesRegex(RuntimeError, "controllers unavailable: memory"):
                self._current_service(proc_cgroup, mount)
            (root / "cgroup.controllers").write_text("cpu memory pids\n", encoding="ascii")
            (root / "cgroup.subtree_control").write_text("cpu memory pids\n", encoding="ascii")
            (root / "cgroup.procs").write_text("123\n", encoding="ascii")
            with self.assertRaisesRegex(RuntimeError, "must be empty"):
                self._current_service(proc_cgroup, mount)

    def test_service_cgroup_requires_exact_membership_and_service_uid(self):
        with tempfile.TemporaryDirectory() as temporary:
            proc_cgroup, mount, _root = self._tree(temporary)
            proc_cgroup.write_text(
                "0::/user.slice/compute-relay-worker.service/manager\n", encoding="ascii",
            )
            with self.assertRaisesRegex(RuntimeError, "fixed delegated manager subgroup"):
                self._current_service(proc_cgroup, mount)
            proc_cgroup.write_text(
                "0::/system.slice/compute-relay-worker.service/manager\n", encoding="ascii",
            )
            with self.assertRaisesRegex(RuntimeError, "dedicated compute-relay account"):
                self._current_service(proc_cgroup, mount, euid=1001, service_uid=1002)

    def test_service_cgroup_requires_cgroup_kill(self):
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(RuntimeError, "cgroup.kill support"):
                TaskCgroup(Path(temporary)).configure()

    def test_task_cgroup_writes_fixed_cpu_memory_and_pid_limits(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "task"
            path.mkdir()
            (path / "cgroup.kill").touch()
            for name in TASK_LIMITS:
                (path / name).write_text("", encoding="ascii")
            TaskCgroup(path).configure()
            self.assertEqual({name: (path / name).read_text().strip() for name in TASK_LIMITS}, TASK_LIMITS)

    def test_launcher_gate_precedes_payload_and_cleanup_waits_for_empty(self):
        with tempfile.TemporaryDirectory() as temporary:
            marker = Path(temporary) / "payload-ran"
            root = FakeCgroupRoot()
            root.block_move = True
            task = root.create_task()
            process, errors = [], []
            code = f"import pathlib,time; pathlib.Path({str(marker)!r}).write_text('ran'); time.sleep(30)"

            def launch():
                try:
                    process.append(sandbox_runtime._launch_in_cgroup(
                        [sys.executable, "-c", code], task, pass_fds=(), env={"PATH": os.environ["PATH"]},
                    ))
                except Exception as error:
                    errors.append(error)

            runner = threading.Thread(target=launch)
            runner.start()
            self.assertTrue(root.moved.wait(3), "launcher was not moved to task cgroup")
            self.assertFalse(marker.exists(), "payload ran before cgroup migration completed")
            root.release.set()
            runner.join(5)
            self.assertFalse(runner.is_alive(), "gated launcher did not start")
            self.assertFalse(errors, errors)
            deadline = time.monotonic() + 3
            while not marker.exists() and time.monotonic() < deadline:
                time.sleep(0.01)
            self.assertTrue(marker.exists(), "payload did not start after gate release")
            sandbox_runtime._cleanup_task_cgroup(task, process[0])
            self.assertIsNotNone(process[0].returncode)
            self.assertEqual(root.events, ["move", "kill", "empty", "remove"])
            for stream in (process[0].stdin, process[0].stdout, process[0].stderr):
                if stream and not stream.closed:
                    stream.close()

    def test_cgroup_kill_does_not_repeat_process_group_signal(self):
        task = Mock()
        process = Mock(pid=12345)
        with patch.object(sandbox_runtime.os, "killpg", side_effect=PermissionError("already gone")) as killpg:
            sandbox_runtime._cleanup_task_cgroup(task, process)
        killpg.assert_not_called()
        task.kill.assert_called_once_with()
        process.wait.assert_called_once_with(timeout=sandbox_runtime.CGROUP_EMPTY_TIMEOUT)
        task.wait_empty.assert_called_once_with()
        task.remove.assert_called_once_with()

    def test_cgroup_kill_failure_kills_launcher_and_still_checks_empty(self):
        task = Mock()
        task.kill.side_effect = OSError("synthetic cgroup.kill failure")
        process = Mock(pid=12345)

        with self.assertRaisesRegex(OSError, "synthetic cgroup.kill failure"):
            sandbox_runtime._cleanup_task_cgroup(task, process)

        process.kill.assert_called_once_with()
        process.wait.assert_called_once_with(timeout=sandbox_runtime.CGROUP_EMPTY_TIMEOUT)
        task.wait_empty.assert_called_once_with()
        task.remove.assert_called_once_with()

    def test_wait_timeout_kills_launcher_retries_wait_and_reports_timeout(self):
        task = Mock()
        process = Mock(pid=12345)
        process.wait.side_effect = [
            subprocess.TimeoutExpired(["trusted-launcher"], sandbox_runtime.CGROUP_EMPTY_TIMEOUT),
            0,
        ]

        with self.assertRaises(subprocess.TimeoutExpired):
            sandbox_runtime._cleanup_task_cgroup(task, process)

        task.kill.assert_called_once_with()
        process.kill.assert_called_once_with()
        self.assertEqual(process.wait.call_count, 2)
        task.wait_empty.assert_called_once_with()
        task.remove.assert_called_once_with()

    def test_unconfirmed_task_exit_stops_service_without_removing_cgroup(self):
        task = Mock()
        task.wait_empty.side_effect = RuntimeError("task remains populated")
        process = Mock(pid=12345)

        with patch.object(sandbox_runtime.os, "_exit") as fail_stop, \
             patch.object(sandbox_runtime.os, "write", return_value=64):
            with self.assertRaisesRegex(RuntimeError, "task cleanup could not be verified"):
                sandbox_runtime._cleanup_task_cgroup(task, process)

        fail_stop.assert_called_once_with(1)
        task.wait_empty.assert_called_once_with()
        task.remove.assert_not_called()

    def test_failed_attach_kills_only_blocked_trusted_launcher(self):
        class FailedAttach:
            def add_process(self, _pid):
                raise RuntimeError("synthetic cgroup migration failure")

        with tempfile.TemporaryDirectory() as temporary:
            marker = Path(temporary) / "payload-ran"
            command = [
                sys.executable, "-c",
                f"import pathlib; pathlib.Path({str(marker)!r}).write_text('ran')",
            ]
            launched, original_popen = [], subprocess.Popen

            def capture_process(*args, **kwargs):
                process = original_popen(*args, **kwargs)
                launched.append(process)
                return process

            with patch.object(sandbox_runtime.subprocess, "Popen", side_effect=capture_process), \
                 patch.object(sandbox_runtime.os, "killpg", side_effect=AssertionError("unexpected group signal")):
                with self.assertRaisesRegex(RuntimeError, "synthetic cgroup migration failure"):
                    sandbox_runtime._launch_in_cgroup(command, FailedAttach(), pass_fds=(), env={"PATH": os.environ["PATH"]})

            self.assertEqual(len(launched), 1)
            self.assertIsNotNone(launched[0].returncode)
            self.assertFalse(marker.exists(), "payload ran before its cgroup attach")

    def test_trusted_launcher_disables_site_imports(self):
        task = FakeTaskCgroup(FakeCgroupRoot())
        process = Mock(pid=12345, poll=Mock(return_value=None))
        with patch.object(sandbox_runtime.subprocess, "Popen", return_value=process) as popen, \
             patch.object(sandbox_runtime.os, "write", return_value=1):
            sandbox_runtime._launch_in_cgroup(
                ["/usr/bin/bwrap", "--", "true"], task, pass_fds=(), env={"PATH": "/usr/bin"},
            )
        self.assertEqual(popen.call_args.args[0][1:5], ["-B", "-I", "-S", "-c"])


@unittest.skipUnless(sys.platform == "linux" and shutil.which("bwrap"), "Linux Bubblewrap required")
class SandboxRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.storage = tempfile.TemporaryDirectory(prefix="relay-sandbox-test-", dir=str(Path.home()))
        self.state_directory = Path(self.storage.name) / "state"
        self.state_directory.mkdir(mode=0o700)
        (self.state_directory / "tasks").mkdir(mode=0o700)
        self.storage_patcher = patch.object(sandbox_runtime, "TASK_STORAGE_ROOT", self.state_directory)
        self.storage_patcher.start()
        tmpfs = patch.object(sandbox_runtime, "_verify_task_tmpfs")
        tmpfs.start()
        self.addCleanup(tmpfs.stop)
        self.cgroups = FakeCgroupRoot()
        self.cgroup_patcher = patch.object(CgroupRoot, "for_current_service", return_value=self.cgroups)
        self.cgroup_patcher.start()

    def tearDown(self):
        self.cgroup_patcher.stop()
        self.storage_patcher.stop()
        self.storage.cleanup()

    def test_close_retains_workspace_for_result_inspection(self):
        box = Sandbox()
        workspace = box.workspace
        box.close()
        self.assertTrue(workspace.is_dir())

    def test_sandbox_can_return_an_opaque_result_after_cleanup(self):
        with Sandbox() as box:
            result = box.run([
                "python3", "-c", "import pathlib, sys; pathlib.Path(sys.argv[1]).write_bytes(bytes([0, 255, 10]))",
                sandbox_runtime.TASK_RESULT_NAME,
            ])
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(box.read_result_artifact(), b"\x00\xff\n")
            box.delete_workspace()

    def test_workspace_is_writable_but_owner_files_and_symlinks_are_hidden(self):
        with tempfile.TemporaryDirectory(prefix="relay-owner-probe-") as temporary, Sandbox() as box:
            sentinel = Path(temporary) / "sentinel"
            sentinel.write_text("unchanged")
            (box.workspace / "escape").symlink_to(sentinel)
            code = """import os,pathlib,sys
for p in (pathlib.Path(sys.argv[1]), pathlib.Path('/workspace/escape'), pathlib.Path('/proc/1/root') / sys.argv[1].lstrip('/')):
    assert not p.exists(), str(p)
paths = [pathlib.Path('/workspace/result'), pathlib.Path('/tmp/result'), pathlib.Path.home() / 'result', pathlib.Path('/dev/shm/result')]
for p in paths:
    p.write_text('bounded')
assert len({p.parent.stat().st_dev for p in paths}) == 1, 'writable paths do not share task tmpfs'
for p in (pathlib.Path('/relay-root-write'), pathlib.Path('/etc/relay-write'), pathlib.Path('/dev/relay-write')):
    try:
        p.write_text('must fail')
    except OSError:
        pass
    else:
        raise AssertionError(f'{p} is unexpectedly writable')
assert not pathlib.Path('/home/meharaj').exists()
"""
            result = box.run(["python3", "-c", code, str(sentinel)])
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(sentinel.read_text(), "unchanged")
            self.assertEqual((box.workspace / "result").read_text(), "bounded")

    def test_environment_file_descriptors_and_network_do_not_cross_boundary(self):
        with tempfile.TemporaryFile() as secret, socket.socket() as listener, Sandbox() as box:
            secret.write(b"synthetic-secret")
            secret.seek(0)
            os.set_inheritable(secret.fileno(), True)
            listener.bind(("127.0.0.1", 0))
            listener.listen(1)
            port = listener.getsockname()[1]
            code = """import os,socket,sys
assert 'RELAY_TEST_SECRET' not in os.environ
assert 'SSH_AUTH_SOCK' not in os.environ
for item in os.listdir('/proc/self/fd'):
    try:
        target=os.readlink('/proc/self/fd/'+item)
    except FileNotFoundError:
        continue
    assert 'relay-owner-probe' not in target
    assert sys.argv[3] not in target, 'host workspace descriptor leaked'
try:
    os.fstat(int(sys.argv[1]))
except OSError:
    pass
else:
    raise AssertionError('inherited descriptor leaked')
s=socket.socket()
s.settimeout(0.2)
try:
    s.connect(('127.0.0.1',int(sys.argv[2])))
except OSError:
    pass
else:
    raise AssertionError('host network is visible')
"""
            with patch.dict(os.environ, {"RELAY_TEST_SECRET": "synthetic-secret", "SSH_AUTH_SOCK": "/tmp/synthetic-agent"}):
                result = box.run([
                    "python3", "-c", code, str(secret.fileno()), str(port), str(box.workspace),
                ])
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_gpu_requires_explicit_grant(self):
        with Sandbox() as box:
            result = box.run(["python3", "-c", "import pathlib; assert not pathlib.Path('/dev/dri').exists()"])
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_missing_sandbox_never_executes_on_host(self):
        with Sandbox() as box, patch.object(sandbox_runtime, "BUBBLEWRAP", Path("/missing-bwrap")), \
             patch("app.sandbox_runtime.subprocess.Popen") as popen:
            with self.assertRaisesRegex(RuntimeError, "refusing host execution"):
                box.run(["true"])
            popen.assert_not_called()

    def test_readiness_runs_inside_the_sandbox_and_removes_its_workspace(self):
        with patch.object(sandbox_runtime, "validate_bubblewrap_version") as version_check:
            sandbox_runtime.validate_worker_sandbox()
        version_check.assert_called_once_with()
        self.assertEqual(list((self.state_directory / "tasks").iterdir()), [])

    def test_task_filter_allows_normal_threads_and_blocks_namespace_changes(self):
        code = """import ctypes, errno, pathlib, threading
libc = ctypes.CDLL(None, use_errno=True)
assert libc.unshare(0) == -1 and ctypes.get_errno() == errno.EPERM
assert not pathlib.Path('/dev/pts').exists()
assert not pathlib.Path('/dev/tty').exists()
assert not pathlib.Path('/usr/local').exists()
ran = threading.Event()
worker = threading.Thread(target=ran.set)
worker.start()
worker.join()
assert ran.is_set()
"""
        with Sandbox() as box:
            result = box.run(["python3", "-c", code])
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_cancel_after_launch_uses_cgroup_cleanup(self):
        cancel = threading.Event()
        with Sandbox() as box:
            code = "import pathlib,time; pathlib.Path('started').touch(); time.sleep(30)"
            started = box.workspace / "started"

            def request_cancel():
                end = time.monotonic() + 5
                while not started.exists() and time.monotonic() < end:
                    time.sleep(0.01)
                cancel.set()

            caller = threading.Thread(target=request_cancel)
            caller.start()
            try:
                with self.assertRaisesRegex(CancelledError, "was cancelled"):
                    box.run(["python3", "-c", code], timeout=10, cancel=cancel)
                self.assertTrue(started.is_file())
                self.assertTrue(box._latest_task_cgroup.removed)
            finally:
                caller.join()

    def test_closed_sandbox_cannot_run(self):
        box = Sandbox()
        box.close()
        with self.assertRaisesRegex(RuntimeError, "closed"):
            box.run(["true"])

    def test_input_is_bounded_before_spawning(self):
        with Sandbox() as box, patch("app.sandbox_runtime.subprocess.Popen") as popen:
            with self.assertRaisesRegex(ValueError, "1 MiB"):
                box.run(["true"], input="x" * (1024 * 1024 + 1))
            with self.assertRaisesRegex(ValueError, "UTF-8 text"):
                box.run(["true"], input=b"not text")
            popen.assert_not_called()

    def test_stdout_and_stderr_are_bounded_and_report_truncation(self):
        output = 1024 * 1024 + 100
        code = (
            "import os; data=b'x'*" + str(output) + "; "
            "os.write(1,data); os.write(2,data)"
        )
        with Sandbox() as box:
            result = box.run(["python3", "-c", code])
        self.assertEqual(result.returncode, 0)
        self.assertEqual(len(result.stdout.encode("utf-8")), 1024 * 1024)
        self.assertEqual(len(result.stderr.encode("utf-8")), 1024 * 1024)
        self.assertTrue(result.stdout_truncated)
        self.assertTrue(result.stderr_truncated)
        self.assertTrue(result.output_truncated)

    def test_malformed_utf8_is_decoded_with_replacement(self):
        with Sandbox() as box:
            result = box.run(["python3", "-c", "import os; os.write(1,b'\\xff')"])
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "\ufffd")
        self.assertFalse(result.output_truncated)

    def test_closed_stdio_wait_does_not_busy_spin(self):
        launched = threading.Event()
        original_popen = subprocess.Popen

        def capture_process(*args, **kwargs):
            process = original_popen(*args, **kwargs)
            launched.set()
            return process

        result, errors = [], []
        code = "import os,time; [os.close(fd) for fd in (0,1,2)]; time.sleep(2)"
        with Sandbox() as box, patch("app.sandbox_runtime.subprocess.Popen", side_effect=capture_process):
            def run():
                try:
                    result.append(box.run(["python3", "-c", code], timeout=3))
                except Exception as error:
                    errors.append(error)

            runner = threading.Thread(target=run)
            runner.start()
            self.assertTrue(launched.wait(3), "Bubblewrap did not start")
            time.sleep(0.4)
            cpu_start = time.process_time()
            runner.join(0.6)
            self.assertTrue(runner.is_alive(), "sandbox process exited before CPU sampling")
            cpu_used = time.process_time() - cpu_start
            runner.join(3)
        self.assertFalse(runner.is_alive(), "sandbox process did not finish")
        self.assertFalse(errors, errors)
        self.assertEqual(result[0].returncode, 0)
        self.assertLess(cpu_used, 0.3, f"empty-pipe wait used {cpu_used:.3f}s CPU")

    def test_selector_setup_failure_kills_and_reaps_sandbox(self):
        original_popen = subprocess.Popen
        launched = []

        def capture_process(*args, **kwargs):
            process = original_popen(*args, **kwargs)
            launched.append(process)
            return process

        with Sandbox() as box, patch("app.sandbox_runtime.subprocess.Popen", side_effect=capture_process):
            with patch("app.sandbox_runtime.selectors.DefaultSelector", side_effect=OSError("synthetic selector failure")):
                with self.assertRaisesRegex(OSError, "synthetic selector failure"):
                    box.run(["python3", "-c", "import time; time.sleep(30)"])
        self.assertEqual(len(launched), 1)
        self.assertIsNotNone(launched[0].returncode)
        self.assertEqual(self.cgroups.events, ["move", "kill", "empty", "remove"])

    def test_only_one_fixed_limit_task_runs_at_a_time(self):
        with Sandbox() as box, patch("app.sandbox_runtime.subprocess.Popen") as popen:
            sandbox_runtime._TASK_RUN_LOCK.acquire()
            try:
                with self.assertRaisesRegex(RuntimeError, "already running"):
                    box.run(["true"])
            finally:
                sandbox_runtime._TASK_RUN_LOCK.release()
            popen.assert_not_called()

    def test_timeout_kills_bubblewrap_process_group_and_descendants(self):
        original_popen = subprocess.Popen
        launched = []

        def capture_process(*args, **kwargs):
            process = original_popen(*args, **kwargs)
            launched.append(process)
            return process

        code = (
            "import subprocess,time; "
            "subprocess.Popen(['python3','-c',\"import pathlib,time; time.sleep(1.5); pathlib.Path('/workspace/late').write_text('late')\"]); "
            "time.sleep(30)"
        )
        with Sandbox() as box:
            workspace = box.workspace
            with patch("app.sandbox_runtime.subprocess.Popen", side_effect=capture_process):
                with self.assertRaises(subprocess.TimeoutExpired):
                    box.run(["python3", "-c", code], timeout=1)
            time.sleep(1.7)
            self.assertFalse((workspace / "late").exists(), "timed-out descendant wrote into the workspace")
        self.assertEqual(len(launched), 1)
        self.assertIsNotNone(launched[0].returncode)
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            group_alive = False
            for entry in Path("/proc").iterdir():
                if not entry.name.isdigit():
                    continue
                try:
                    stat_fields = (entry / "stat").read_text().rsplit(")", 1)[1].split()
                    if int(stat_fields[2]) == launched[0].pid and stat_fields[0] != "Z":
                        group_alive = True
                        break
                except (OSError, ValueError, IndexError):
                    continue
            if not group_alive:
                break
            time.sleep(0.05)
        else:
            self.fail("Bubblewrap task descendants remained alive after timeout")

    def test_launcher_is_moved_before_payload_gate_opens(self):
        self.cgroups.block_move = True
        result, errors = [], []
        with Sandbox() as box:
            marker = box.workspace / "launched"

            def run():
                try:
                    result.append(box.run([
                        "python3", "-c",
                        "import pathlib; pathlib.Path('/workspace/launched').write_text('ran')",
                    ]))
                except Exception as error:
                    errors.append(error)

            runner = threading.Thread(target=run)
            runner.start()
            self.assertTrue(self.cgroups.moved.wait(3), "launcher was not moved to its task cgroup")
            self.assertFalse(marker.exists(), "payload ran before cgroup migration completed")
            self.cgroups.release.set()
            runner.join(10)
            self.assertFalse(runner.is_alive(), "task runner did not finish")
            self.assertFalse(errors, errors)
            self.assertEqual(result[0].returncode, 0, result[0].stderr)
            self.assertEqual(marker.read_text(), "ran")
        self.assertLess(self.cgroups.events.index("move"), self.cgroups.events.index("kill"))
        self.assertLess(self.cgroups.events.index("kill"), self.cgroups.events.index("empty"))
        self.assertLess(self.cgroups.events.index("empty"), self.cgroups.events.index("remove"))


if __name__ == "__main__":
    unittest.main()
