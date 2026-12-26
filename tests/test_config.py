import importlib
import os

import dotenv
import pytest

import backend.config as config


def test_missing_gemini_api_key_raises_error(monkeypatch):
    original_key = config.GEMINI_API_KEY
    original_model = config.GEMINI_MODEL
    original_loader = config.load_dotenv
    original_getenv = os.getenv

    # Prevent config.py from loading the .env file during reload.
    monkeypatch.setattr(dotenv, "load_dotenv", lambda: None)

    # Simulate a missing API key without changing other environment lookups.
    monkeypatch.setattr(
        os,
        "getenv",
        lambda key, default=None: (
            None
            if key == "GEMINI_API_KEY"
            else original_getenv(key, default)
        ),
    )

    try:
        with pytest.raises(
            ValueError,
            match="GEMINI_API_KEY is missing",
        ):
            importlib.reload(config)
    finally:
        # Restore the already-loaded module state for other tests.
        config.GEMINI_API_KEY = original_key
        config.GEMINI_MODEL = original_model
        config.load_dotenv = original_loader