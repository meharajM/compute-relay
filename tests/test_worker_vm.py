from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

from app.worker_vm import WorkerVM


class WorkerVMTests(unittest.TestCase):
    def test_private_lima_home_rejects_shared_configuration_and_symlink(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            vm = WorkerVM(root / "vm")
            environment = vm._environment()
            self.assertEqual(environment["LIMA_HOME"], str(root / "vm"))
            self.assertNotIn("SSH_AUTH_SOCK", environment)
            (root / "vm" / "_config").mkdir()
            (root / "vm" / "_config" / "default.yaml").write_text("mounts: []")
            with self.assertRaisesRegex(ValueError, "Global Lima"):
                vm._environment()
            (root / "link").symlink_to(root / "vm", target_is_directory=True)
            with self.assertRaisesRegex(ValueError, "symlink"):
                WorkerVM(root / "link")._environment()

    def test_create_refuses_existing_machine_and_existing_template(self):
        with tempfile.TemporaryDirectory() as temporary:
            vm = WorkerVM(Path(temporary).resolve() / "vm")
            with patch.object(vm, "_run") as run, patch("app.worker_vm.shutil.disk_usage") as disk:
                disk.return_value.free = 100 * 1024 ** 3
                vm.create()
                template = json.loads((vm.state / "worker.yaml").read_text())
                self.assertTrue(template["plain"])
                self.assertEqual(template["mounts"], [])
                self.assertFalse(template["ssh"]["forwardAgent"])
                self.assertIn("--mount-none", run.call_args.args[0])
                with self.assertRaises(FileExistsError):
                    vm.create()
                (vm.state / "compute-relay").mkdir()
                with self.assertRaisesRegex(RuntimeError, "refusing"):
                    vm.create()

    def test_missing_runtime_does_not_fall_back_to_host_execution(self):
        with tempfile.TemporaryDirectory() as temporary:
            vm = WorkerVM(Path(temporary) / "vm")
            with patch("app.worker_vm.shutil.which", return_value=None), patch("app.worker_vm.subprocess.run") as run:
                with self.assertRaisesRegex(RuntimeError, "Lima is required"):
                    vm.status()
                run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
