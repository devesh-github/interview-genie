"""Isolate automated tests from deployment runtime settings."""

import os
import tempfile
import pytest

os.environ.pop("IG_DATABASE_URL", None)

_test_database = tempfile.TemporaryDirectory(prefix="ig-tests-")
os.environ["IG_DATABASE_PATH"] = os.path.join(_test_database.name, "test.db")

TEST_ENVIRONMENT = {
    "IG_FRONTEND_ORIGIN": "http://localhost:5173",
    "IG_SECURE_COOKIE": "0",
    "IG_ENFORCE_QUOTA": "0",
    "IG_ALLOW_REGISTRATION": "1",
    "IG_PRODUCTION": "0",
    "IG_SERVE_FRONTEND": "0",
    "IG_AI_USER_DAILY": "6",
    "IG_AI_GLOBAL_DAILY": "12",
}

# Apply before test modules import application configuration.
for key, value in TEST_ENVIRONMENT.items():
    os.environ[key] = value


@pytest.fixture(autouse=True)
def block_live_ai(monkeypatch):
    from app.llm.provider import GeminiProvider
    def forbidden(*args, **kwargs):
        raise AssertionError("Live Gemini calls are forbidden in tests")
    monkeypatch.setattr(GeminiProvider, "__init__", forbidden)
    monkeypatch.setattr(GeminiProvider, "generate", forbidden)


def pytest_sessionfinish(session, exitstatus):
    """Release SQLite connections before Windows temp cleanup."""
    from app.database.session import engine

    engine.dispose()
    _test_database.cleanup()
