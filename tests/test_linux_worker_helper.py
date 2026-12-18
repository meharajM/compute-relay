from __future__ import annotations

import sys
import os
import errno
from pathlib import Path
import socket
import subprocess
import tempfile
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import call, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "packaging" / "linux"))
import worker_helper

_read_sshd_config_xattrs = worker_helper._read_sshd_config_xattrs
_validate_systemd_manager_environment = worker_helper._validate_systemd_manager_environment


class LinuxWorkerHelperTests(unittest.TestCase):
    def setUp(self):
        self.systemd_env_patch = patch.object(
            worker_helper, "_validate_systemd_manager_environment", return_value=True,
        )
        self.systemd_env_patch.start()
        self.addCleanup(self.systemd_env_patch.stop)
        if not (hasattr(worker_helper.os, "listxattr") and hasattr(worker_helper.os, "getxattr")):
            self.xattr_compat = patch.object(
                worker_helper, "_read_sshd_config_xattrs", return_value={},
            )
            self.xattr_compat.start()
            self.addCleanup(self.xattr_compat.stop)
        if not hasattr(worker_helper.os, "removexattr"):
            self.removexattr_compat = patch.object(
                worker_helper.os, "removexattr",
                side_effect=OSError(errno.ENOTSUP, "unsupported"), create=True,
            )
            self.removexattr_compat.start()
            self.addCleanup(self.removexattr_compat.stop)

    @staticmethod
    def _state(services=(), sockets=()):
        return {"services": list(services), "sockets": list(sockets)}

    @staticmethod
    def _systemd_output(unit, value):
        if unit.endswith(".service") and "LoadState=loaded" in value:
            if "ActiveState=active" in value:
                value += "MainPID=123\n"
            else:
                value += "MainPID=0\n"
            value += (
                "ExecStart={ path=/usr/sbin/sshd ; argv[]=/usr/sbin/sshd -D $SSHD_OPTS ; "
                "ignore_errors=no ; start_time=[n/a] ; stop_time=[n/a] ; pid=0 ; code=(null) ; status=0/0 }\n"
                "Environment=\nEnvironmentFiles=\n"
            )
        if unit.endswith(".socket") and "ActiveState=active" in value and "Triggers=" not in value:
            value += "Triggers=ssh.service\n"
        return value

    def test_relay_sshd_policy_is_appended_once_and_preserves_existing_bytes(self):
        original = b"# keep this comment\nPort 22\n"
        updated, changed = worker_helper._with_relay_sshd_policy(original)
        self.assertTrue(changed)
        self.assertTrue(updated.startswith(original))
        self.assertEqual(updated.count(worker_helper.SSHD_POLICY_BEGIN), 1)
        again, changed_again = worker_helper._with_relay_sshd_policy(updated)
        self.assertFalse(changed_again)
        self.assertEqual(again, updated)

    def test_packaged_python_alias_resolves_only_to_a_trusted_adjacent_binary(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            binary_dir = root / "runtime" / "bin"
            binary_dir.mkdir(parents=True)
            for parent in (root, binary_dir.parent, binary_dir):
                parent.chmod(0o755)
            executable = binary_dir / "python3.13"
            executable.touch()
            executable.chmod(0o755)
            alias = binary_dir / "python3"
            alias.symlink_to(executable.name)
            self.assertEqual(worker_helper.packaged_runtime(root, owner_uid=os.getuid()), executable)
            alias.unlink()
            alias.symlink_to("../../python3.13")
            with self.assertRaisesRegex(RuntimeError, "adjacent versioned executable"):
                worker_helper.packaged_runtime(root, owner_uid=os.getuid())
            alias.unlink()
            alias.symlink_to(executable.name)
            executable.chmod(0o775)
            with self.assertRaisesRegex(RuntimeError, "not root-owned trusted state"):
                worker_helper.packaged_runtime(root, owner_uid=os.getuid())

    def test_upgrade_refreshes_only_an_active_managed_worker(self):
        with tempfile.TemporaryDirectory() as directory:
            unit = Path(directory) / "compute-relay-worker.service"
            unit.write_text(worker_helper.MARKER, encoding="utf-8")
            with patch.object(worker_helper, "UNIT", unit), \
                 patch.object(worker_helper, "_prepare_worker_refresh", return_value="ready"), \
                 patch.object(worker_helper, "_set_worker_refresh_pending") as pending, \
                 patch.object(worker_helper.subprocess, "run") as subprocess_run, \
                 patch.object(worker_helper, "install_unit") as install_unit, \
                 patch.object(worker_helper, "run", return_value=True) as systemctl:
                subprocess_run.return_value.returncode = 3
                worker_helper.refresh_active_worker("runtime", "app")
                install_unit.assert_not_called()
                systemctl.assert_not_called()
                subprocess_run.return_value.returncode = 0
                worker_helper.refresh_active_worker("runtime", "app")
                install_unit.assert_called_once_with("runtime", "app")
                systemctl.assert_called_once_with(["/usr/bin/systemctl", "try-restart", unit.name])
                self.assertEqual(pending.call_args_list, [call(False), call(False)])

    def test_upgrade_leaves_an_unmanaged_unit_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            unit = Path(directory) / "compute-relay-worker.service"
            unit.write_text("A different service owns this name.\n", encoding="utf-8")
            with patch.object(worker_helper, "UNIT", unit), \
                    patch.object(worker_helper, "_set_worker_refresh_pending") as pending, \
                    patch.object(worker_helper.subprocess, "run") as subprocess_run, \
                    patch.object(worker_helper, "install_unit") as install_unit, \
                    patch.object(worker_helper, "run") as systemctl:
                worker_helper.refresh_active_worker("runtime", "app")
                subprocess_run.assert_not_called()
                install_unit.assert_not_called()
                systemctl.assert_not_called()
                pending.assert_not_called()

    def test_fresh_install_does_not_create_or_start_a_worker_unit(self):
        with tempfile.TemporaryDirectory() as directory:
            unit = Path(directory) / "compute-relay-worker.service"
            with patch.object(worker_helper, "UNIT", unit), \
                    patch.object(worker_helper, "_set_worker_refresh_pending") as pending, \
                    patch.object(worker_helper.subprocess, "run") as subprocess_run, \
                    patch.object(worker_helper, "install_unit") as install_unit, \
                    patch.object(worker_helper, "run") as systemctl:
                worker_helper.refresh_active_worker("runtime", "app")
                self.assertFalse(unit.exists())
                subprocess_run.assert_not_called()
                install_unit.assert_not_called()
                systemctl.assert_not_called()
                pending.assert_called_once_with(False)

    def test_upgrade_defers_when_task_state_is_busy_or_unknown(self):
        with tempfile.TemporaryDirectory() as directory:
            unit = Path(directory) / "compute-relay-worker.service"
            unit.write_text(worker_helper.MARKER, encoding="utf-8")
            for update_state in ("busy", "unknown"):
                with self.subTest(update_state=update_state), \
                        patch.object(worker_helper, "UNIT", unit), \
                        patch.object(worker_helper, "_prepare_worker_refresh", return_value=update_state), \
                        patch.object(worker_helper, "_set_worker_refresh_pending") as pending, \
                        patch.object(worker_helper.subprocess, "run", return_value=subprocess.CompletedProcess([], 0)) as subprocess_run, \
                        patch.object(worker_helper, "install_unit") as install_unit, \
                        patch.object(worker_helper, "run") as systemctl:
                    worker_helper.refresh_active_worker("runtime", "app")
                    pending.assert_called_once_with(True)
                    install_unit.assert_not_called()
                    systemctl.assert_not_called()
                    subprocess_run.assert_called_once()

    def test_worker_refresh_pending_marker_is_private_to_root_and_removable(self):
        with tempfile.TemporaryDirectory() as directory:
            marker = Path(directory) / "pending"
            owner = os.getuid()
            self.assertFalse(worker_helper._worker_refresh_pending(path=marker, owner_uid=owner))
            worker_helper._set_worker_refresh_pending(True, path=marker, owner_uid=owner)
            self.assertTrue(worker_helper._worker_refresh_pending(path=marker, owner_uid=owner))
            self.assertEqual(marker.read_text(encoding="utf-8"), "Worker refresh pending\n")
            self.assertEqual(marker.stat().st_mode & 0o777, 0o644)
            worker_helper._set_worker_refresh_pending(False, path=marker, owner_uid=owner)
            self.assertFalse(marker.exists())

    def test_worker_refresh_requires_a_live_task_socket(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "missing" / "tasks.sock"
            with patch.object(worker_helper, "TASK_SOCKET", path), \
                    patch.object(worker_helper.pwd, "getpwnam", return_value=SimpleNamespace(pw_uid=os.getuid())):
                self.assertEqual(worker_helper._prepare_worker_refresh(), "unknown")
                path.parent.mkdir(mode=0o700)
                self.assertEqual(worker_helper._prepare_worker_refresh(), "unknown")

    def test_worker_refresh_gate_uses_the_private_task_socket(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime = Path(directory) / "runtime"
            runtime.mkdir(mode=0o700)
            runtime.chmod(0o700)
            path = runtime / "tasks.sock"
            listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            listener.bind(str(path))
            path.chmod(0o600)
            listener.listen(1)
            received = []

            def respond():
                connection, _ = listener.accept()
                with connection:
                    frame = bytearray()
                    while chunk := connection.recv(32):
                        frame.extend(chunk)
                    received.append(bytes(frame))
                    connection.sendall(b"ready\n")

            thread = threading.Thread(target=respond)
            thread.start()
            with patch.object(worker_helper, "TASK_SOCKET", path), \
                    patch.object(worker_helper.pwd, "getpwnam",
                                 return_value=SimpleNamespace(pw_uid=os.getuid())):
                self.assertEqual(worker_helper._prepare_worker_refresh(), "ready")
            thread.join(2)
            listener.close()
            self.assertFalse(thread.is_alive())
            self.assertEqual(received, [worker_helper._UPDATE_PREPARE])

    def test_start_worker_refreshes_pending_service_only_when_idle(self):
        for update_state in ("ready", "busy"):
            with self.subTest(update_state=update_state), \
                    patch.object(worker_helper, "trusted_install", return_value=("runtime", "app")), \
                    patch.object(worker_helper, "_optional_lookup", return_value=None), \
                    patch.object(worker_helper, "install_packages"), \
                    patch.object(worker_helper, "prepare_ssh"), \
                    patch.object(worker_helper, "validate_runtime", return_value="runtime"), \
                    patch.object(worker_helper, "validate_protocol_script", return_value="dispatcher"), \
                    patch.object(worker_helper, "ensure_relay_identity"), \
                    patch.object(worker_helper, "install_unit", return_value=False), \
                    patch.object(worker_helper, "_worker_refresh_pending", return_value=True), \
                    patch.object(worker_helper, "_prepare_worker_refresh", return_value=update_state) as prepare, \
                    patch.object(worker_helper, "_set_worker_refresh_pending") as pending, \
                    patch.object(worker_helper.subprocess, "run", return_value=subprocess.CompletedProcess([], 0)), \
                    patch.object(worker_helper, "run", return_value=True) as systemctl:
                if update_state == "busy":
                    with self.assertRaisesRegex(RuntimeError, "could not be confirmed idle"):
                        worker_helper.start_worker_service()
                    self.assertEqual(systemctl.call_args_list, [call(["/usr/bin/systemctl", "enable",
                                                                     worker_helper.UNIT.name])])
                    pending.assert_called_once_with(True)
                else:
                    worker_helper.start_worker_service()
                    self.assertEqual(systemctl.call_args_list, [
                        call(["/usr/bin/systemctl", "enable", worker_helper.UNIT.name]),
                        call(["/usr/bin/systemctl", "restart", worker_helper.UNIT.name]),
                    ])
                    pending.assert_called_once_with(False)
                prepare.assert_called_once_with()

    def test_relay_sshd_policy_refuses_settings_after_its_managed_block(self):
        source = worker_helper.SSHD_POLICY + b"Port 2222\n"
        with self.assertRaisesRegex(RuntimeError, "not at the end"):
            worker_helper._with_relay_sshd_policy(source)

    def test_prior_applicable_match_is_rejected_but_other_user_match_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            root.chmod(0o755)
            config = root / "sshd_config"
            config.write_bytes(b"Port 22\n")
            config.chmod(0o644)
            with self.assertRaisesRegex(RuntimeError, "earlier OpenSSH Match block"):
                worker_helper._reject_prior_relay_match(
                    config, b"Match User *\n  AuthorizedKeysCommand /tmp/key-command\n",
                    trusted_root=root, owner_uid=os.getuid(),
                )
            worker_helper._reject_prior_relay_match(
                config, b"Match User other\n  AuthorizedKeysCommand /tmp/key-command\n",
                trusted_root=root, owner_uid=os.getuid(),
            )

    def test_prior_match_in_included_config_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            root.chmod(0o755)
            fragments = root / "sshd_config.d"
            fragments.mkdir(mode=0o755)
            included = fragments / "10-relay.conf"
            included.write_text("Match User compute-relay\n  TrustedUserCAKeys /tmp/ca\n", encoding="utf-8")
            included.chmod(0o644)
            config = root / "sshd_config"
            config.write_text(f"Include {fragments}/*.conf\nPort 22\n", encoding="utf-8")
            config.chmod(0o644)
            with self.assertRaisesRegex(RuntimeError, "earlier OpenSSH Match block"):
                worker_helper._reject_prior_relay_match(
                    config, config.read_bytes(), trusted_root=root, owner_uid=os.getuid(),
                )

    def test_effective_sshd_policy_is_checked_including_accepted_environment(self):
        expected = worker_helper.SSHD_EFFECTIVE_POLICY
        effective = "\n".join(
            f"{name} {value}" for name, value in expected.items() if name != "acceptenv"
        ) + "\nacceptenv LANG LC_*\n"

        def fake_run(argv, **kwargs):
            output = "port 22\n" if "-C" not in argv and "-t" not in argv else (
                effective if "-C" in argv else ""
            )
            return subprocess.CompletedProcess(argv, 0, output, "")

        with patch.object(worker_helper.subprocess, "run", side_effect=fake_run) as run:
            worker_helper._validate_relay_sshd_policy("/tmp/sshd_config", "/usr/sbin/sshd")
        self.assertEqual(run.call_count, 3)

        disabled_principals_command = effective.replace(
            "authorizedprincipalscommand /bin/false", "authorizedprincipalscommand none",
        )
        with patch.object(worker_helper, "_run_sshd_test",
                          side_effect=["", "port 22\n", disabled_principals_command]):
            worker_helper._validate_relay_sshd_policy("/tmp/sshd_config", "/usr/sbin/sshd")

        unsafe_effective = effective + "acceptenv LD_PRELOAD\n"
        with patch.object(
                worker_helper, "_run_sshd_test",
                side_effect=["", "port 22\n", unsafe_effective]):
            with self.assertRaisesRegex(RuntimeError, "acceptenv"):
                worker_helper._validate_relay_sshd_policy("/tmp/sshd_config", "/usr/sbin/sshd")

    def test_policy_is_installed_idempotently_and_rolled_back_on_validation_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            root.chmod(0o755)
            config = root / "sshd_config"
            original = b"# preserve\nPort 22\n"
            config.write_bytes(original)
            config.chmod(0o644)
            with patch.object(worker_helper, "_ssh_systemd_state", return_value=self._state()), \
                    patch.object(worker_helper, "_validate_relay_sshd_policy") as validate, \
                    patch.object(worker_helper, "run") as run:
                self.assertTrue(worker_helper.ensure_relay_sshd_policy(
                    config_path=config, trusted_root=root, owner_uid=os.getuid(),
                ))
                self.assertFalse(worker_helper.ensure_relay_sshd_policy(
                    config_path=config, trusted_root=root, owner_uid=os.getuid(),
                ))
            self.assertTrue(config.read_bytes().startswith(original))
            self.assertEqual(config.stat().st_uid, os.getuid())
            self.assertEqual(config.stat().st_gid, os.getgid())
            self.assertEqual(config.stat().st_mode & 0o777, 0o644)
            self.assertEqual(validate.call_count, 2)
            run.assert_not_called()

            config.write_bytes(original)
            with patch.object(worker_helper, "_ssh_systemd_state", return_value=self._state()), \
                    patch.object(worker_helper, "_validate_relay_sshd_policy",
                                 side_effect=RuntimeError("bad effective policy")):
                with self.assertRaisesRegex(RuntimeError, "bad effective policy"):
                    worker_helper.ensure_relay_sshd_policy(
                        config_path=config, trusted_root=root, owner_uid=os.getuid(),
                    )
            self.assertEqual(config.read_bytes(), original)

    def test_sshd_config_must_be_root_owned_nonwritable_and_not_symlinked(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            root.chmod(0o755)
            config = root / "sshd_config"
            config.write_text("Port 22\n", encoding="utf-8")
            config.chmod(0o644)
            worker_helper._sshd_config_bytes(
                config, trusted_root=root, owner_uid=os.getuid(),
            )

            config.chmod(0o664)
            with self.assertRaisesRegex(RuntimeError, "root-owned, non-writable"):
                worker_helper._sshd_config_bytes(
                    config, trusted_root=root, owner_uid=os.getuid(),
                )
            config.chmod(0o644)
            symlink = root / "sshd_link"
            symlink.symlink_to(config)
            with self.assertRaises(RuntimeError):
                worker_helper._sshd_config_bytes(
                    symlink, trusted_root=root, owner_uid=os.getuid(),
                )

    def test_sshd_config_xattrs_survive_policy_update_and_rollback(self):
        if not all(hasattr(worker_helper.os, name) for name in ("listxattr", "getxattr", "setxattr")):
            self.skipTest("Python does not expose filesystem xattr APIs")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            root.chmod(0o755)
            config = root / "sshd_config"
            original = b"Port 22\n"
            config.write_bytes(original)
            config.chmod(0o644)
            attribute = "user.compute_relay_test"
            try:
                os.setxattr(config, attribute, b"preserve-label")
            except OSError as error:
                self.skipTest(f"filesystem does not support user xattrs: {error}")

            with patch.object(worker_helper, "_ssh_systemd_state", return_value=self._state()), \
                    patch.object(worker_helper, "_validate_relay_sshd_policy") as validate:
                self.assertTrue(worker_helper.ensure_relay_sshd_policy(
                    config_path=config, trusted_root=root, owner_uid=os.getuid(),
                ))
                self.assertEqual(os.getxattr(config, attribute), b"preserve-label")

                config.write_bytes(original)
                validate.side_effect = RuntimeError("validation failed")
                with self.assertRaisesRegex(RuntimeError, "validation failed"):
                    worker_helper.ensure_relay_sshd_policy(
                        config_path=config, trusted_root=root, owner_uid=os.getuid(),
                    )
            self.assertEqual(config.read_bytes(), original)
            self.assertEqual(os.getxattr(config, attribute), b"preserve-label")

    def test_sshd_config_xattr_enumeration_only_ignores_unsupported_filesystem(self):
        with patch.object(worker_helper.os, "listxattr", side_effect=OSError(errno.ENOTSUP, "unsupported"), create=True), \
                patch.object(worker_helper.os, "getxattr", create=True):
            self.assertEqual(_read_sshd_config_xattrs(0), {})

        with patch.object(worker_helper.os, "listxattr", side_effect=OSError(errno.EIO, "I/O error"), create=True), \
                patch.object(worker_helper.os, "getxattr", create=True):
            with self.assertRaisesRegex(RuntimeError, "preserve OpenSSH configuration metadata"):
                _read_sshd_config_xattrs(0)

    def test_sshd_config_xattr_read_errors_and_missing_api_fail_closed(self):
        with patch.object(worker_helper.os, "listxattr", return_value=["security.selinux"], create=True), \
                patch.object(worker_helper.os, "getxattr", side_effect=OSError(errno.EACCES, "denied"), create=True):
            with self.assertRaisesRegex(RuntimeError, "preserve OpenSSH configuration metadata"):
                _read_sshd_config_xattrs(0)

        with patch.object(worker_helper.os, "listxattr", None, create=True), \
                patch.object(worker_helper.os, "getxattr", None, create=True):
            with self.assertRaisesRegex(RuntimeError, "xattr APIs are unavailable"):
                _read_sshd_config_xattrs(0)

    def test_sshd_tempfile_clears_inherited_acl_unless_source_has_access_acl(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = root / "sshd_config"
            config.write_text("Port 22\n", encoding="utf-8")
            config.chmod(0o644)
            info = config.stat()
            with patch.object(worker_helper.os, "removexattr",
                              side_effect=OSError(errno.ENODATA, "no access ACL"), create=True) as remove, \
                    patch.object(worker_helper.os, "setxattr", create=True) as setxattr:
                worker_helper._replace_sshd_config(
                    config, b"Port 22\n# managed\n", mode=0o644, group=info.st_gid,
                    owner_uid=info.st_uid, xattrs={},
                )
                remove.assert_called_once()
                setxattr.assert_not_called()

            info = config.stat()
            access_acl = b"synthetic-acl"
            with patch.object(worker_helper.os, "removexattr", create=True) as remove, \
                    patch.object(worker_helper.os, "setxattr", create=True) as setxattr:
                worker_helper._replace_sshd_config(
                    config, b"Port 22\n# managed again\n", mode=0o644, group=info.st_gid,
                    owner_uid=info.st_uid, xattrs={"system.posix_acl_access": access_acl},
                )
                remove.assert_not_called()
                setxattr.assert_called_once()
                self.assertEqual(setxattr.call_args.args[1:], ("system.posix_acl_access", access_acl))

    def test_policy_uses_absolute_disabled_key_sources_even_if_global_paths_exist(self):
        source = (
            b"TrustedUserCAKeys /etc/ssh/global_ca_keys\n"
            b"AuthorizedPrincipalsFile /etc/ssh/global_principals\n"
            b"AuthorizedKeysCommand /usr/local/bin/global-key-source\n"
        )
        updated, changed = worker_helper._with_relay_sshd_policy(source)
        self.assertTrue(changed)
        self.assertTrue(updated.startswith(source))
        relay_block = updated[updated.index(worker_helper.SSHD_POLICY_BEGIN):]
        self.assertIn(b"TrustedUserCAKeys /dev/null", relay_block)
        self.assertIn(b"AuthorizedPrincipalsFile /dev/null", relay_block)
        self.assertIn(b"AuthorizedKeysCommand /bin/false", relay_block)
        self.assertIn(b"AuthorizedPrincipalsCommand /bin/false", relay_block)
        self.assertNotIn(b"TrustedUserCAKeys none", relay_block)
        self.assertEqual(worker_helper.SSHD_EFFECTIVE_POLICY["trustedusercakeys"], "/dev/null")


    def test_changed_active_sshd_policy_reloads_once_before_validation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            root.chmod(0o755)
            config = root / "sshd_config"
            config.write_text("Port 22\n", encoding="utf-8")
            config.chmod(0o644)
            calls = []
            with patch.object(worker_helper, "_ssh_systemd_state", return_value=self._state(
                    services=("ssh.service",))), \
                    patch.object(worker_helper, "run", side_effect=lambda argv: calls.append(argv) or True), \
                    patch.object(worker_helper, "_validate_relay_sshd_policy") as validate:
                self.assertTrue(worker_helper.ensure_relay_sshd_policy(
                    config_path=config, trusted_root=root, owner_uid=os.getuid(),
                ))
            self.assertEqual(calls, [["/usr/bin/systemctl", "reload", "ssh.service"]])
            validate.assert_called_once_with(config, worker_helper.SSHD)

    def test_unchanged_active_policy_still_reloads_after_interrupted_prior_update(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            root.chmod(0o755)
            config = root / "sshd_config"
            config.write_bytes(b"Port 22\n" + worker_helper.SSHD_POLICY)
            config.chmod(0o644)
            calls = []
            with patch.object(worker_helper, "_ssh_systemd_state", return_value=self._state(
                    services=("ssh.service",))), \
                    patch.object(worker_helper, "run", side_effect=lambda argv: calls.append(argv) or True), \
                    patch.object(worker_helper, "_validate_relay_sshd_policy") as validate:
                self.assertFalse(worker_helper.ensure_relay_sshd_policy(
                    config_path=config, trusted_root=root, owner_uid=os.getuid(),
                ))
            self.assertEqual(calls, [["/usr/bin/systemctl", "reload", "ssh.service"]])
            validate.assert_called_once_with(config, worker_helper.SSHD)

    def test_reload_failure_restores_original_config_and_retries_reload(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            root.chmod(0o755)
            config = root / "sshd_config"
            original = b"Port 22\n"
            config.write_bytes(original)
            config.chmod(0o644)
            with patch.object(worker_helper, "_ssh_systemd_state", return_value=self._state(
                    services=("ssh.service",))), \
                    patch.object(worker_helper, "run", side_effect=[False, True]) as run, \
                    patch.object(worker_helper, "_validate_relay_sshd_policy") as validate:
                with self.assertRaisesRegex(RuntimeError, "could not reload the Relay-only"):
                    worker_helper.ensure_relay_sshd_policy(
                        config_path=config, trusted_root=root, owner_uid=os.getuid(),
                    )
            self.assertEqual(config.read_bytes(), original)
            self.assertEqual([call.args[0] for call in run.call_args_list], [
                ["/usr/bin/systemctl", "reload", "ssh.service"],
                ["/usr/bin/systemctl", "reload", "ssh.service"],
            ])
            validate.assert_not_called()

    def test_systemd_state_detects_active_non_loopback_service(self):
        values = {
            "ssh.service": "Id=ssh.service\nLoadState=loaded\nActiveState=active\nControlGroup=/system.slice/ssh.service\n",
            "sshd.service": "Id=sshd.service\nLoadState=not-found\nActiveState=inactive\nControlGroup=\n",
            "ssh.socket": "Id=ssh.socket\nLoadState=loaded\nActiveState=inactive\nControlGroup=\n",
            "sshd.socket": "Id=sshd.socket\nLoadState=not-found\nActiveState=inactive\nControlGroup=\n",
        }

        def fake_systemctl(argv, **kwargs):
            return subprocess.CompletedProcess(
                argv, 0, self._systemd_output(argv[-1], values[argv[-1]]), "",
            )

        with patch.object(worker_helper.subprocess, "run", side_effect=fake_systemctl), \
                patch.object(worker_helper, "_sshd_processes", return_value=[
                    ("123", ["/system.slice/ssh.service"]),
                ]), patch.object(worker_helper, "_validate_live_sshd_process") as validate_process:
            self.assertEqual(worker_helper._ssh_systemd_state(), {
                "services": ["ssh.service"], "sockets": [],
            })
            self.assertTrue(worker_helper.ssh_active())
        self.assertEqual(validate_process.call_args.args, (123, "/system.slice/ssh.service"))

    def test_systemd_stopped_and_socket_activated_states(self):
        def state_output(service="inactive", socket="inactive"):
            return {
                "ssh.service": f"Id=ssh.service\nLoadState=loaded\nActiveState={service}\nControlGroup=/system.slice/ssh.service\n",
                "sshd.service": "Id=sshd.service\nLoadState=not-found\nActiveState=inactive\nControlGroup=\n",
                "ssh.socket": f"Id=ssh.socket\nLoadState=loaded\nActiveState={socket}\nControlGroup=/system.slice/ssh.socket\n",
                "sshd.socket": "Id=sshd.socket\nLoadState=not-found\nActiveState=inactive\nControlGroup=\n",
            }

        for service, socket, expected in (
                ("inactive", "inactive", {"services": [], "sockets": []}),
                ("inactive", "active", {"services": [], "sockets": ["ssh.socket"]}),
        ):
            values = state_output(service, socket)

            def fake_systemctl(argv, **kwargs):
                return subprocess.CompletedProcess(
                    argv, 0, self._systemd_output(argv[-1], values[argv[-1]]), "",
                )

            with patch.object(worker_helper.subprocess, "run", side_effect=fake_systemctl), \
                    patch.object(worker_helper, "_sshd_processes", return_value=[]):
                state = worker_helper._ssh_systemd_state()
                self.assertEqual(state, expected)
                self.assertEqual(worker_helper.ssh_active(), bool(expected["services"] or expected["sockets"]))

    def test_active_ssh_socket_must_trigger_exactly_one_validated_service(self):
        for triggers in ("untrusted.service", "ssh.service sshd.service", ""):
            with self.subTest(triggers=triggers):
                values = {
                    "ssh.service": "Id=ssh.service\nLoadState=loaded\nActiveState=inactive\nControlGroup=/system.slice/ssh.service\n",
                    "sshd.service": "Id=sshd.service\nLoadState=not-found\nActiveState=inactive\nControlGroup=\n",
                    "ssh.socket": "Id=ssh.socket\nLoadState=loaded\nActiveState=active\nControlGroup=/system.slice/ssh.socket\n"
                                  f"Triggers={triggers}\n",
                    "sshd.socket": "Id=sshd.socket\nLoadState=not-found\nActiveState=inactive\nControlGroup=\n",
                }

                def fake_systemctl(argv, **kwargs):
                    return subprocess.CompletedProcess(
                        argv, 0, self._systemd_output(argv[-1], values[argv[-1]]), "",
                    )

                with patch.object(worker_helper.subprocess, "run", side_effect=fake_systemctl), \
                        patch.object(worker_helper, "_sshd_processes", return_value=[]):
                    with self.assertRaisesRegex(RuntimeError, "does not trigger exactly one validated sshd service"):
                        worker_helper._ssh_systemd_state()

    def test_unmanaged_sshd_process_fails_closed(self):
        values = {
            "ssh.service": "Id=ssh.service\nLoadState=loaded\nActiveState=inactive\nControlGroup=/system.slice/ssh.service\n",
            "sshd.service": "Id=sshd.service\nLoadState=not-found\nActiveState=inactive\nControlGroup=\n",
            "ssh.socket": "Id=ssh.socket\nLoadState=not-found\nActiveState=inactive\nControlGroup=\n",
            "sshd.socket": "Id=sshd.socket\nLoadState=not-found\nActiveState=inactive\nControlGroup=\n",
        }

        def fake_systemctl(argv, **kwargs):
            return subprocess.CompletedProcess(
                argv, 0, self._systemd_output(argv[-1], values[argv[-1]]), "",
            )

        with patch.object(worker_helper.subprocess, "run", side_effect=fake_systemctl), \
                patch.object(worker_helper, "_sshd_processes", return_value=[
                    ("999", ["/user.slice/user-1000.slice/session-2.scope"]),
                ]), patch.object(worker_helper, "_managed_sshd_session", return_value=False):
            with self.assertRaisesRegex(RuntimeError, "unmanaged OpenSSH process"):
                worker_helper._ssh_systemd_state()

    def test_only_non_listening_children_of_a_verified_sshd_are_managed_sessions(self):
        with tempfile.TemporaryDirectory() as directory:
            proc = Path(directory)

            def session(pid, parent, title):
                process = proc / pid
                process.mkdir()
                (process / "exe").symlink_to(worker_helper.SSHD)
                (process / "cmdline").write_bytes(title + b"\0")
                (process / "status").write_text(f"Name:\tsshd\nPPid:\t{parent}\n", encoding="ascii")
                (process / "fd").mkdir()
                (process / "net").mkdir()
                (process / "net" / "tcp").write_text("", encoding="ascii")
                return process

            session("222", "123", b"sshd: owner [priv]")
            child = session("333", "222", b"sshd: owner@notty")
            session("444", "1", b"sshd: owner@notty")
            session("555", "123", b"sshd: /usr/sbin/sshd -D [listener]")
            self.assertTrue(worker_helper._managed_sshd_session("222", {"123"}, proc_root=proc))
            self.assertTrue(worker_helper._managed_sshd_session("333", {"123"}, proc_root=proc))
            self.assertFalse(worker_helper._managed_sshd_session("444", {"123"}, proc_root=proc))
            self.assertFalse(worker_helper._managed_sshd_session("555", {"123"}, proc_root=proc))
            (child / "fd" / "4").symlink_to("socket:[1024]")
            (child / "net" / "tcp").write_text(
                "  0: 00000000:0016 00000000:0000 0A 0:0 0:0 0 0 0 1024\n", encoding="ascii",
            )
            self.assertFalse(worker_helper._managed_sshd_session("333", {"123"}, proc_root=proc))

    def test_sshd_systemd_command_and_environment_reject_config_overrides(self):
        base = {
            "ExecStart": "{ path=/usr/sbin/sshd ; argv[]=/usr/sbin/sshd -D $SSHD_OPTS ; ignore_errors=no }",
            "Environment": "",
            "EnvironmentFiles": "",
        }
        self.assertIsNone(worker_helper._validate_sshd_service_command(
            base, trusted_root=Path("/etc"), owner_uid=0,
        ))
        for argv in (
                "/usr/sbin/sshd -D -f /etc/ssh/other.conf",
                "/usr/sbin/sshd -D -o PermitRootLogin=yes",
                "/usr/sbin/sshd -D --unrecognized",
        ):
            with self.subTest(argv=argv), self.assertRaisesRegex(RuntimeError, "ExecStart"):
                worker_helper._validate_sshd_service_command(
                    {**base, "ExecStart": f"{{ path=/usr/sbin/sshd ; argv[]={argv} ; ignore_errors=no }}"},
                    trusted_root=Path("/etc"), owner_uid=0,
                )
        with self.assertRaisesRegex(RuntimeError, "SSHD_OPTS contains"):
            worker_helper._validate_sshd_service_command(
                {**base, "Environment": 'SSHD_OPTS="-o PermitRootLogin=yes"'},
                trusted_root=Path("/etc"), owner_uid=0,
            )

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            root.chmod(0o755)
            env_file = root / "ssh.env"
            env_file.write_text('SSHD_OPTS=""\n', encoding="utf-8")
            env_file.chmod(0o644)
            values = {**base, "EnvironmentFiles": f"{env_file} (ignore_errors=no)"}
            worker_helper._validate_sshd_service_command(
                values, trusted_root=root, owner_uid=os.getuid(),
            )
            env_file.write_text('SSHD_OPTS="-o PermitRootLogin=yes"\n', encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "SSHD_OPTS contains"):
                worker_helper._validate_sshd_service_command(
                    values, trusted_root=root, owner_uid=os.getuid(),
                )

    def test_systemd_manager_environment_is_bounded_and_rejects_sshd_opts(self):
        with patch.object(worker_helper, "_run_bounded_systemd_environment",
                          return_value=b"LANG=C.UTF-8\nSSHD_OPTS=\n"):
            self.assertTrue(_validate_systemd_manager_environment())
        for malformed in (
                b"SSHD_OPTS=-f /etc/ssh/other.conf\n",
                b"broken-line\n",
                b"SSHD_OPTS=\nSSHD_OPTS=\n",
                b"SSHD_OPTS=\xff\n",
        ):
            with self.subTest(malformed=malformed), \
                    patch.object(worker_helper, "_run_bounded_systemd_environment", return_value=malformed), \
                    self.assertRaises(RuntimeError):
                _validate_systemd_manager_environment()

        real_popen = subprocess.Popen

        def oversized_output(argv, **kwargs):
            return real_popen(
                [sys.executable, "-c", "import sys; sys.stdout.write('x' * 2048)"], **kwargs,
            )

        with patch.object(worker_helper.subprocess, "Popen", side_effect=oversized_output):
            with self.assertRaisesRegex(RuntimeError, "exceeded its output limit"):
                worker_helper._run_bounded_systemd_environment(timeout=3, max_bytes=1024)

    def test_selector_failure_does_not_spawn_systemd_environment_probe(self):
        with patch.object(worker_helper.selectors, "DefaultSelector",
                          side_effect=OSError("selector unavailable")), \
             patch.object(worker_helper.subprocess, "Popen") as popen:
            with self.assertRaisesRegex(RuntimeError, "selector unavailable"):
                worker_helper._run_bounded_systemd_environment()
        popen.assert_not_called()

    def test_manager_sshd_opts_fail_before_policy_write_or_service_start(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            root.chmod(0o755)
            config = root / "sshd_config"
            original = b"Port 22\n"
            config.write_bytes(original)
            config.chmod(0o644)
            with patch.object(
                    worker_helper, "_validate_systemd_manager_environment",
                    side_effect=RuntimeError("manager SSHD_OPTS contains overrides")), \
                    patch.object(worker_helper, "_replace_sshd_config") as replace:
                with self.assertRaisesRegex(RuntimeError, "manager SSHD_OPTS"):
                    worker_helper.ensure_relay_sshd_policy(
                        config_path=config, trusted_root=root, owner_uid=os.getuid(),
                    )
            self.assertEqual(config.read_bytes(), original)
            replace.assert_not_called()

        with patch.object(
                worker_helper, "_validate_systemd_manager_environment",
                side_effect=RuntimeError("manager SSHD_OPTS contains overrides")), \
                patch.object(worker_helper, "ensure_relay_sshd_policy",
                             side_effect=RuntimeError("manager SSHD_OPTS contains overrides")), \
                patch.object(worker_helper, "run") as run:
            with self.assertRaisesRegex(RuntimeError, "manager SSHD_OPTS"):
                worker_helper.prepare_ssh()
        run.assert_not_called()

    def test_live_sshd_process_rejects_alternate_config_and_option_flags(self):
        with tempfile.TemporaryDirectory() as directory:
            process = Path(directory) / "123"
            process.mkdir()
            (process / "cmdline").write_bytes(
                b"sshd: /usr/sbin/sshd -D [listener] 0 of 10-100 startups\0",
            )
            (process / "cgroup").write_text("0::/system.slice/ssh.service\n", encoding="utf-8")
            with patch.object(worker_helper.os, "readlink", return_value=worker_helper.SSHD):
                worker_helper._validate_live_sshd_process(
                    123, "/system.slice/ssh.service", proc_root=directory,
                )

            (process / "cmdline").write_bytes(
                b"sshd: /usr/sbin/sshd -D -f /etc/ssh/other.conf [listener] 0 of 10 startups\0",
            )
            with patch.object(worker_helper.os, "readlink", return_value=worker_helper.SSHD):
                with self.assertRaisesRegex(RuntimeError, "unapproved config or command-line overrides"):
                    worker_helper._validate_live_sshd_process(
                        123, "/system.slice/ssh.service", proc_root=directory,
                    )

    def test_prepare_ssh_validates_policy_before_active_listener_shortcut(self):
        with patch.object(worker_helper, "ensure_relay_sshd_policy") as ensure, \
                patch.object(worker_helper, "_ssh_systemd_state", return_value=self._state(
                    services=("ssh.service",),
                )), \
                patch.object(worker_helper, "run") as run:
            worker_helper.prepare_ssh()
        ensure.assert_called_once_with()
        run.assert_not_called()

    def _package_commands(self, results, executables=True):
        commands = []
        pending = iter(results)

        def command(argv, **kwargs):
            commands.append(argv)
            self.assertEqual(kwargs["env"]["LC_ALL"], "C")
            code, stdout, stderr = next(pending)
            return subprocess.CompletedProcess(argv, code, stdout, stderr)

        return commands, patch.object(worker_helper, "supported_linux"), patch.object(worker_helper.subprocess, "run", side_effect=command), patch.object(
            Path, "is_file", return_value=executables,
        ), patch.object(worker_helper.os, "access", return_value=executables)

    def test_install_packages_requires_only_missing_packages(self):
        ok = (0, "", "")
        installed = (0, "installed", "")
        absent = (1, "", "dpkg-query: no packages found matching avahi-daemon")
        utils = (0, "installed", "")
        for states, executables, expected in (
            ([installed, installed], True, []),
            ([installed, absent], True, ["avahi-daemon"]),
            ([(0, "config-files", ""), installed], True, ["openssh-server"]),
            ([(0, "config-files", ""), absent], True, ["openssh-server", "avahi-daemon"]),
            ([installed, installed], False, ["openssh-server", "avahi-daemon", "avahi-utils"]),
        ):
            with self.subTest(states=states, executables=executables):
                action = "Inst approved-package [1.0]"
                simulation = (0, action, "")
                results = states + [utils] + ([ok, simulation, ok] if expected else [])
                commands, distro, run, files, access = self._package_commands(results, executables)
                with distro, run, files, access:
                    worker_helper.install_packages([action] if expected else [])
                self.assertEqual([argv[-1] for argv in commands[:3]], ["openssh-server", "avahi-daemon", "avahi-utils"])
                self.assertTrue(all(argv[0] == "/usr/bin/dpkg-query" for argv in commands[:3]))
                if not expected:
                    self.assertEqual(len(commands), 3)
                    continue
                self.assertEqual(commands[3], ["/usr/bin/apt-get", "-o", "DPkg::Lock::Timeout=30", "update"])
                simulation, install = commands[4:]
                self.assertEqual(simulation[:-1], install[:-1])
                self.assertEqual(simulation[-1], "--simulate")
                self.assertEqual(install[-1], "-y")
                self.assertEqual(install[-len(expected) - 1:-1], expected)
                for option in ("--no-remove", "APT::Get::allow-downgrades=false",
                               "APT::Get::allow-change-held-packages=false"):
                    self.assertIn(option, install)
                self.assertEqual("--reinstall" in install, not executables)

    def test_install_packages_stops_at_failed_or_unsafe_transaction(self):
        ok = (0, "", "")
        states = [(0, "installed", ""), (0, "config-files", ""), (0, "installed", "")]
        for results, error in (
            ([(2, "", "database error")], "package state"),
            (states + [(100, "", "")], "index refresh failed"),
            (states + [ok, (100, "", "Could not get lock")], "simulation failed"),
            (states + [ok, (0, "Remv avahi-utils [1.0]", "")], "would remove"),
            (states + [ok, (0, "Purg avahi-utils [1.0]", "")], "would remove"),
            (states + [ok, (0, "The following packages will be DOWNGRADED:", "")], "downgrade"),
            (states + [ok, (0, "", "The following held packages will be changed:")], "held packages"),
            (states + [ok, (0, "Inst approved-package [1.0]", ""), (100, "", "")], "installation failed"),
        ):
            with self.subTest(error=error):
                commands, distro, run, files, access = self._package_commands(results)
                with distro, run, files, access, self.assertRaisesRegex(RuntimeError, error):
                    worker_helper.install_packages(["Inst approved-package [1.0]"])
                self.assertEqual(len(commands), len(results))

    def test_install_packages_rejects_unapproved_or_changed_transactions(self):
        with patch.object(worker_helper, "missing_packages", return_value=(["openssh-server"], False)), \
                patch.object(worker_helper.subprocess, "run") as run:
            for approval in (None, []):
                with self.assertRaisesRegex(RuntimeError, "not approved"):
                    worker_helper.install_packages(approval)
            run.assert_not_called()
        states = [(0, "installed", ""), (0, "config-files", ""), (0, "installed", "")]
        results = states + [(0, "", ""), (0, "Inst unexpected [1.0]", "")]
        commands, distro, run, files, access = self._package_commands(results)
        with distro, run, files, access, self.assertRaisesRegex(RuntimeError, "differ"):
            worker_helper.install_packages(["Inst approved [1.0]"])
        self.assertEqual(commands[-1][-1], "--simulate")

    def test_install_packages_rejects_unsupported_distribution_before_queries(self):
        with patch.object(Path, "read_text", return_value='ID=notubuntu\nID_LIKE=debian\n'), \
                patch.object(worker_helper.subprocess, "run") as run:
            with self.assertRaisesRegex(RuntimeError, "supports Debian"):
                worker_helper.install_packages()
        run.assert_not_called()

    def test_system_service_uses_relay_identity_and_isolates_filesystem_and_network(self):
        unit = worker_helper.service_unit(
            "/opt/Compute Relay/runtime/bin/python3", "/opt/Compute Relay/app/relay_app.py", 997, 997,
        )
        self.assertIn("User=compute-relay", unit)
        self.assertIn("Delegate=cpu memory pids", unit)
        self.assertIn("DelegateSubgroup=manager", unit)
        self.assertIn("WorkingDirectory=/var/lib/compute-relay-worker", unit)
        self.assertIn("Environment=HOME=/var/lib/compute-relay-worker", unit)
        self.assertNotIn(f"WorkingDirectory={worker_helper.RELAY_HOME}\n", unit)
        self.assertNotIn(f"Environment=HOME={worker_helper.RELAY_HOME}\n", unit)
        self.assertNotEqual(worker_helper.RELAY_STATE_DIR, worker_helper.RELAY_HOME)
        self.assertIn("StateDirectory=compute-relay-worker", unit)
        self.assertIn("StateDirectoryMode=0700", unit)
        self.assertIn(
            "TemporaryFileSystem=/var/lib/compute-relay-worker/tasks:size=2147483648,nr_inodes=65536,"
            "noswap,nodev,nosuid,mode=0700,uid=997,gid=997",
            unit,
        )
        self.assertIn("RuntimeDirectory=compute-relay-worker", unit)
        self.assertIn("RuntimeDirectoryMode=0700", unit)
        self.assertIn("Environment=PYTHONDONTWRITEBYTECODE=1", unit)
        self.assertIn("Type=notify", unit)
        self.assertIn("NotifyAccess=main", unit)
        self.assertIn("NoNewPrivileges=yes", unit)
        self.assertIn("CapabilityBoundingSet=", unit)
        self.assertIn("PrivateTmp=yes", unit)
        self.assertIn("ProtectHome=yes", unit)
        self.assertIn("ProtectSystem=strict", unit)
        self.assertIn("LimitCORE=0", unit)
        self.assertIn("RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX AF_NETLINK", unit)
        self.assertNotIn("%i", unit)

    def test_task_tmpfs_mountpoint_must_be_private_empty_and_unmounted(self):
        with tempfile.TemporaryDirectory() as directory:
            mountpoint = Path(directory) / "tasks"
            mountpoint.mkdir(mode=0o700)
            descriptor = os.open(mountpoint, worker_helper._DIRECTORY_FLAGS)
            try:
                owner_uid, owner_gid = os.geteuid(), os.getegid()
                worker_helper._verify_task_mountpoint(
                    descriptor, mountpoint, owner_uid=owner_uid, owner_gid=owner_gid,
                )
                with patch.object(worker_helper.os.path, "ismount", return_value=True):
                    with self.assertRaisesRegex(RuntimeError, "already mounted"):
                        worker_helper._verify_task_mountpoint(
                            descriptor, mountpoint, owner_uid=owner_uid, owner_gid=owner_gid,
                        )
                (mountpoint / "old-result").write_text("preserve", encoding="utf-8")
                with self.assertRaisesRegex(RuntimeError, "contains data"):
                    worker_helper._verify_task_mountpoint(
                        descriptor, mountpoint, owner_uid=owner_uid, owner_gid=owner_gid,
                    )
                (mountpoint / "old-result").unlink()
                mountpoint.chmod(0o755)
                with self.assertRaisesRegex(RuntimeError, "private directory"):
                    worker_helper._verify_task_mountpoint(
                        descriptor, mountpoint, owner_uid=owner_uid, owner_gid=owner_gid,
                    )
                mountpoint.chmod(0o700)
                with self.assertRaisesRegex(RuntimeError, "private directory"):
                    worker_helper._verify_task_mountpoint(
                        descriptor, mountpoint, owner_uid=owner_uid + 1, owner_gid=owner_gid,
                    )
            finally:
                os.close(descriptor)

            outside = Path(directory) / "outside"
            outside.mkdir(mode=0o700)
            symlink = Path(directory) / "symlink"
            symlink.symlink_to(outside, target_is_directory=True)
            with self.assertRaises(OSError):
                os.open(symlink, worker_helper._DIRECTORY_FLAGS)

    def test_install_unit_checks_mountpoint_before_replacing_unit(self):
        with tempfile.TemporaryDirectory() as directory:
            unit = Path(directory) / "compute-relay-worker.service"
            original = f"{worker_helper.MARKER}\nold unit\n"
            unit.write_text(original, encoding="utf-8")
            with patch.object(worker_helper, "UNIT", unit), \
                    patch.object(worker_helper, "_relay_group", return_value=type("G", (), {"gr_gid": 997})()), \
                    patch.object(worker_helper, "_relay_user", return_value=type("U", (), {"pw_uid": 997})()), \
                    patch.object(
                        worker_helper, "ensure_task_tmpfs_mountpoint",
                        side_effect=RuntimeError("unsafe mountpoint"),
                    ) as preflight:
                with self.assertRaisesRegex(RuntimeError, "unsafe mountpoint"):
                    worker_helper.install_unit("/runtime/python3", "/app/relay_app.py")
            preflight.assert_called_once_with(997, 997)
            self.assertEqual(unit.read_text(encoding="utf-8"), original)

    def test_start_does_not_restart_an_unchanged_active_service(self):
        commands = []
        calls = []
        completed = subprocess.CompletedProcess(["systemctl"], 0, "", "")
        with patch.object(worker_helper.sys, "argv", ["worker-helper", "start"]), \
                patch.object(worker_helper.os, "geteuid", return_value=0), \
                patch.object(worker_helper.pwd, "getpwnam", return_value=object()), \
                patch.object(worker_helper, "trusted_install", return_value=(Path("/runtime"), Path("/app"))), \
                patch.object(worker_helper, "validate_runtime", return_value=Path("/runtime")), \
                patch.object(worker_helper, "validate_protocol_script", return_value=Path("/dispatcher")), \
                patch.object(worker_helper, "ensure_relay_identity", side_effect=lambda *_: calls.append("identity")), \
                patch.object(worker_helper, "ensure_relay_sshd_policy", side_effect=lambda: calls.append("policy")), \
                patch.object(worker_helper, "install_packages", side_effect=lambda *_: calls.append("packages")), \
                patch.object(worker_helper, "prepare_ssh", side_effect=lambda: calls.append("ssh")), \
                patch.object(worker_helper, "install_unit", side_effect=lambda *_: calls.append("unit")), \
                patch.object(worker_helper, "_worker_refresh_pending", return_value=False), \
                patch.object(worker_helper, "_set_worker_refresh_pending"), \
                patch.object(worker_helper, "run", side_effect=lambda argv: commands.append(argv) or True), \
                patch.object(worker_helper.subprocess, "run", return_value=completed):
            self.assertEqual(worker_helper.main(), None)
        self.assertEqual(calls, ["policy", "packages", "ssh", "identity", "unit"])
        self.assertNotIn(["/usr/bin/systemctl", "restart", "compute-relay-worker.service"], commands)

    def test_start_fails_closed_when_relay_identity_cannot_be_ensured(self):
        with patch.object(worker_helper.sys, "argv", ["worker-helper", "start"]), \
                patch.object(worker_helper.os, "geteuid", return_value=0), \
                patch.object(worker_helper, "trusted_install", return_value=(Path("/runtime"), Path("/app"))), \
                patch.object(worker_helper.pwd, "getpwnam", side_effect=KeyError), \
                patch.object(worker_helper, "install_packages"), \
                patch.object(worker_helper, "prepare_ssh"), \
                patch.object(worker_helper, "validate_runtime", return_value=Path("/runtime")), \
                patch.object(worker_helper, "validate_protocol_script", return_value=Path("/dispatcher")), \
                patch.object(worker_helper, "ensure_relay_identity",
                             side_effect=RuntimeError("identity validation failed")), \
                patch.object(worker_helper, "install_unit") as install_unit, \
                patch.object(worker_helper, "run") as run:
            with self.assertRaisesRegex(RuntimeError, "identity validation failed"):
                worker_helper.main()
        install_unit.assert_not_called()
        run.assert_not_called()

    def test_stop_disables_and_stops_fixed_unit_across_systemd_states(self):
        command = ["/usr/bin/systemctl", "disable", "--now", "compute-relay-worker.service"]
        for initial_state in ("inactive", "activating", "active"):
            with self.subTest(initial_state=initial_state):
                commands = []
                service_state = {"state": initial_state}

                def systemctl(argv):
                    commands.append(argv)
                    if argv != command:
                        return False
                    if service_state["state"] in ("activating", "active"):
                        service_state["state"] = "inactive"
                    return True

                with patch.object(worker_helper.sys, "argv", ["worker-helper", "stop"]), \
                        patch.object(worker_helper.os, "geteuid", return_value=0), \
                        patch.object(worker_helper, "run", side_effect=systemctl):
                    worker_helper.main()
                self.assertEqual(commands, [command])
                self.assertEqual(service_state["state"], "inactive")

    def test_stop_propagates_systemd_failure_without_success_message(self):
        with patch.object(worker_helper.sys, "argv", ["worker-helper", "stop"]), \
                patch.object(worker_helper.os, "geteuid", return_value=0), \
                patch.object(worker_helper, "run", return_value=False) as run, \
                patch("builtins.print") as print_message:
            with self.assertRaisesRegex(RuntimeError, "could not be stopped and disabled"):
                worker_helper.main()
        run.assert_called_once_with(
            ["/usr/bin/systemctl", "disable", "--now", "compute-relay-worker.service"],
        )
        print_message.assert_not_called()

    def test_start_validates_existing_relay_identity_before_package_install(self):
        with patch.dict(os.environ, {"PKEXEC_UID": str(os.getuid())}), \
                patch.object(worker_helper.sys, "argv", ["worker-helper", "start"]), \
                patch.object(worker_helper.os, "geteuid", return_value=0), \
                patch.object(worker_helper, "trusted_install", return_value=(Path("/runtime"), Path("/app"))), \
                patch.object(worker_helper.pwd, "getpwnam", return_value=object()), \
                patch.object(worker_helper, "ensure_relay_sshd_policy",
                             side_effect=RuntimeError("unsafe existing Relay SSH state")) as ensure, \
                patch.object(worker_helper, "install_packages") as install_packages:
            with self.assertRaisesRegex(RuntimeError, "unsafe existing Relay SSH state"):
                worker_helper.main()
        ensure.assert_called_once_with()
        install_packages.assert_not_called()


if __name__ == "__main__":
    unittest.main()
