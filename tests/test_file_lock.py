import os
import tempfile
import unittest

from app.file_lock import exclusive_file_lock


class ExclusiveFileLockTests(unittest.TestCase):
    def test_nonblocking_lock_fails_while_another_handle_owns_the_byte(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "relay.lock")
            first = os.open(path, os.O_CREAT | os.O_RDWR, 0o600)
            second = os.open(path, os.O_RDWR)
            try:
                with exclusive_file_lock(first):
                    with self.assertRaises(BlockingIOError):
                        with exclusive_file_lock(second, blocking=False):
                            self.fail("A second handle acquired an active lock.")
                with exclusive_file_lock(second, blocking=False):
                    pass
            finally:
                os.close(second)
                os.close(first)


if __name__ == "__main__":
    unittest.main()
