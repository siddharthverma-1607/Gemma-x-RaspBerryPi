import pytest

from app.config import get_settings


@pytest.fixture(autouse=True)
def isolate_settings(monkeypatch):
    monkeypatch.setenv("MODEL_MODE", "mock")
    monkeypatch.setenv("SHEETS_MODE", "mock")
    monkeypatch.setenv("API_TOKEN", "change-me")
    monkeypatch.setenv("WIZ_ENABLED", "false")
    monkeypatch.setenv("WIZ_STATUS_LIGHT_ENABLED", "false")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
