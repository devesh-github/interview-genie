from fastapi.testclient import TestClient
from app.main import app
from app.database.session import DATABASE_PATH
from app.llm.provider import GeminiProvider
import os
import pytest

def test_test_database_isolated():
    assert DATABASE_PATH.name == "test.db"
    assert DATABASE_PATH.parent.name.startswith("ig-tests-")
    assert str(DATABASE_PATH) == os.environ["IG_DATABASE_PATH"]

def test_live_ai_blocked():
    with pytest.raises(AssertionError, match="Live Gemini"):
        GeminiProvider()

def test_private_api_cache_policy():
    with TestClient(app) as client:
        response = client.get("/api/auth/me")
        assert response.status_code == 401
        assert response.headers["Cache-Control"] == "no-store"
        assert response.headers["X-Content-Type-Options"] == "nosniff"
