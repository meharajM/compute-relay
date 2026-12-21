from __future__ import annotations

import os
from pathlib import Path
import tempfile
import unittest

from app.config_io import atomic_write_json, read_json_object
from app.windows_security import secure_user_private_path


@unittest.skipUnless(os.name == "nt", "Windows ACL integration check")
class WindowsPrivateACLTests(unittest.TestCase):
    def test_private_directory_and_file_accept_windows_acl_restriction(self):
        with tempfile.TemporaryDirectory(prefix="relay-acl-") as temporary:
            directory = Path(temporary) / "Compute Relay" / "ssh"
            directory.mkdir(parents=True)
            secure_user_private_path(directory.parent, directory=True)
            secure_user_private_path(directory, directory=True)
            private_key = directory / "host-ed25519"
            private_key.write_text("private test fixture", encoding="utf-8")
            secure_user_private_path(private_key)
            secure_user_private_path(private_key)
            config_path = directory.parent / "config.json"
            atomic_write_json(config_path, {"selected_role": "host"})
            self.assertEqual(read_json_object(config_path), {"selected_role": "host"})


if __name__ == "__main__":
    unittest.main()
