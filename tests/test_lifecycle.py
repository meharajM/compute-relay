from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app import lifecycle
import compute_relay_worker


class WorkerLifecycleTests(unittest.TestCase):
    def test_worker_gate_tracks_service_identity_and_stop_marker(self):
        with tempfile.TemporaryDirectory() as temporary, patch.dict(os.environ, {"HOME": temporary}):
            state_dir = Path(temporary) / ".local" / "share" / "compute-relay"
            ok, message = lifecycle.set_worker_service_active(True)
            self.assertTrue(ok, message)
            state = json.loads((state_dir / "worker-active.json").read_text(encoding="utf-8"))
            self.assertEqual(state["pid"], os.getpid())
            self.assertTrue(compute_relay_worker.worker_service_active())

            lifecycle._set_worker_stopping(True)
            self.assertTrue((state_dir / "worker-stopping").is_file())
            self.assertFalse(compute_relay_worker.worker_service_active())

            lifecycle._set_worker_stopping(False)
            self.assertTrue(compute_relay_worker.worker_service_active())
            ok, message = lifecycle.set_worker_service_active(False)
            self.assertTrue(ok, message)
            self.assertFalse((state_dir / "worker-active.json").exists())
            self.assertFalse(compute_relay_worker.worker_service_active())


if __name__ == "__main__":
    unittest.main()
