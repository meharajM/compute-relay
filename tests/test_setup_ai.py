import unittest
from unittest.mock import patch

from app.setup_ai import check_ai_readiness


@patch("app.setup_ai.MagnitudeBackend")
class AIReadinessTests(unittest.TestCase):
    def test_unavailable_inventory_returns_safe_status(self, backend):
        backend.return_value.models.side_effect = RuntimeError(
            "Unable to read /private/config with token=secret"
        )
        self.assertEqual(
            check_ai_readiness(), {"status": "unavailable", "model_count": None}
        )
        backend.return_value.models.assert_called_once_with()
        backend.return_value.generate.assert_not_called()

    def test_empty_inventory(self, backend):
        backend.return_value.models.return_value = []
        self.assertEqual(
            check_ai_readiness(), {"status": "empty_inventory", "model_count": 0}
        )
        backend.return_value.models.assert_called_once_with()
        backend.return_value.generate.assert_not_called()

    def test_advertised_inventory_returns_count_only(self, backend):
        backend.return_value.models.return_value = ["model-a", "/private/model-b"]
        self.assertEqual(
            check_ai_readiness(), {"status": "models_available", "model_count": 2}
        )
        backend.assert_called_once_with()
        backend.return_value.models.assert_called_once_with()
        backend.return_value.generate.assert_not_called()
