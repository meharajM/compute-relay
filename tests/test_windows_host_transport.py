from __future__ import annotations

import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import compute_handoff
from app import pairing


STATUS = {
    "platform": "Linux", "cpu_count": 4, "load": [0.1, 0.2, 0.3],
    "memory_total_mib": 8192, "memory_available_mib": 4096, "swap_free_mib": 0,
    "disk_free_gib": 20.5, "battery": None, "sampled_at": "2026-12-21T00:00:00Z",
}


@unittest.skipUnless(os.name == "nt", "Windows Host transport integration check")
class WindowsHostTransportTests(unittest.TestCase):
    def test_status_uses_bounded_windows_pipes_and_validates_the_response(self):
        with tempfile.TemporaryDirectory(prefix="relay-ssh-") as temporary:
            ssh_directory = Path(temporary) / "ssh"
            ssh_directory.mkdir()
            identity = ssh_directory / pairing.HOST_IDENTITY_NAME
            identity.write_text("private test fixture", encoding="utf-8")
            known_hosts = ssh_directory / "known-host-test"
            known_hosts.write_text("192.0.2.8 ssh-ed25519 test-public-key\n", encoding="utf-8")

            status = json.dumps(STATUS, separators=(",", ":"))
            script = (
                "import json,sys; request=json.loads(sys.stdin.readline()); "
                f"status=json.loads({status!r}); "
                "response={'protocol_version':1,'request_id':request['request_id'],"
                "'ok':True,'result':{'status':status}}; "
                "sys.stdout.buffer.write(json.dumps(response,separators=(',',':')).encode()+b'\\n')"
            )
            config = {
                "managed_pairing": True,
                "pairing_protocol": 1,
                "ssh_host": "192.0.2.8",
                "ssh_port": 22,
                "identity_file": str(identity),
                "known_hosts_file": str(known_hosts),
                "worker_host_fingerprint": "SHA256:AAAAAAAAAAAAAAAAAAAAAA",
            }
            request_id = "windows-transport-test"
            request = {
                "protocol_version": 1,
                "request_id": request_id,
                "operation": "worker.status",
                "payload": {},
            }
            with (
                patch.object(pairing, "ssh_directory", return_value=ssh_directory),
                patch.object(pairing, "SSH_CLIENT", sys.executable),
                patch.object(pairing, "_ssh_options", return_value=["-c", script]),
                patch.object(pairing, "_fingerprint", return_value=config["worker_host_fingerprint"]),
            ):
                result = compute_handoff._exchange_worker_frame(config, request, None, False)

        self.assertTrue(result["ok"], result)
        self.assertEqual(result["request_id"], request_id)
        self.assertEqual(result["status"], STATUS)


if __name__ == "__main__":
    unittest.main()
