"""Read-only inventory check for the local Magnitude server."""

from app.magnitude_backend import MagnitudeBackend


def check_ai_readiness():
    """Report advertised inventory without verifying generation."""
    try:
        models = MagnitudeBackend().models()
    except RuntimeError:
        return {"status": "unavailable", "model_count": None}

    return {
        "status": "models_available" if models else "empty_inventory",
        "model_count": len(models),
    }
