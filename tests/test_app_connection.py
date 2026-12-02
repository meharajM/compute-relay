import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import relay_app


class AppConnectionTests(unittest.TestCase):
    def test_verified_connection_updates_ssh_host_and_preserves_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / 'config.json'
            config.write_text(json.dumps({'ssh_host': 'old', 'recipes': {'keep': {}}}))
            with patch.object(relay_app, 'CONFIG_PATH', config), patch.object(relay_app, 'run_cmd', return_value=(True, '')):
                self.assertTrue(relay_app.connect_to_worker('user@worker')[0])
            data = json.loads(config.read_text())
            self.assertEqual(data['ssh_host'], 'user@worker')
            self.assertIn('keep', data['recipes'])

    def test_failed_connection_keeps_existing_configuration(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / 'config.json'
            config.write_text('{"ssh_host":"old"}')
            with patch.object(relay_app, 'CONFIG_PATH', config), patch.object(relay_app, 'run_cmd', return_value=(False, 'unreachable')):
                self.assertFalse(relay_app.connect_to_worker('user@worker')[0])
            self.assertEqual(json.loads(config.read_text())['ssh_host'], 'old')

    def test_worker_start_attempts_ssh_when_inactive(self):
        with patch.object(relay_app.platform, 'system', return_value='Linux'), patch.object(relay_app, 'run_cmd', side_effect=[(False, ''), (True, ''), (True, '')]) as run:
            self.assertEqual(relay_app.worker_ssh_status(start=True), 'active')
            self.assertEqual(run.call_args_list[1].args[0], ['sudo', '-n', 'systemctl', 'start', 'ssh'])


if __name__ == '__main__':
    unittest.main()
