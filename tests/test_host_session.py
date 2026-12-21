import tempfile
import unittest
from pathlib import Path

from app import host_session


class HostSessionTests(unittest.TestCase):
    def test_process_lock_reports_running_until_owner_closes_it(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "config.json"
            config.write_text("{}", encoding="utf-8")
            first = host_session.acquire(config)
            try:
                self.assertTrue(host_session.running(config))
                with self.assertRaises(OSError):
                    host_session.acquire(config)
            finally:
                host_session.release(first)
            self.assertFalse(host_session.running(config))


if __name__ == "__main__":
    unittest.main()
