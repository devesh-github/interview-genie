"""PostgreSQL integration tests; use only a disposable local/CI server."""
import os
from uuid import uuid4
from concurrent.futures import ThreadPoolExecutor
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session
from fastapi import HTTPException
from fastapi.testclient import TestClient
from app.database.session import get_db
from app.database.migrate import migrate
from app.main import app
from app.api import auth
from app.services.quota import reserve

@pytest.fixture
def pg(monkeypatch):
    raw = os.getenv("IG_TEST_POSTGRES_URL")
    if not raw:
        pytest.skip("Disposable PostgreSQL test server not configured")
    url = make_url(raw)
    if url.host not in ("localhost", "127.0.0.1", "::1") or url.database != "ig_test":
        pytest.fail("PostgreSQL tests require local ig_test database")
    admin = create_engine(url.set(drivername="postgresql+psycopg"))
    schema = "ig_test_" + uuid4().hex
    with admin.begin() as conn:
        conn.execute(text(f"CREATE SCHEMA {schema}"))
    engine = create_engine(url.set(drivername="postgresql+psycopg"),
                           connect_args={"options": f"-csearch_path={schema}"},
                           isolation_level="READ COMMITTED")
    try:
        migrate(engine)
        migrate(engine)
        def override():
            with Session(engine, expire_on_commit=False) as db:
                yield db
        monkeypatch.setitem(app.dependency_overrides, get_db, override)
        monkeypatch.setattr(auth, "reserve_attempt", lambda *args: None)
        yield engine
    finally:
        engine.dispose()
        with admin.begin() as conn:
            conn.execute(text(f"DROP SCHEMA {schema} CASCADE"))
        admin.dispose()

def test_postgres_accounts_schedule(pg):
    headers = {"Origin": "http://localhost:5173", "X-IG-CSRF": "1"}
    with TestClient(app, headers=headers) as a, TestClient(app, headers=headers) as b:
        for client, email in [(a, "a@example.com"), (b, "b@example.com")]:
            assert client.post("/api/auth/register", json={"email": email,
                "password": "test-password-123"}).status_code == 201
        assert a.put("/api/profile", json={"name":"Test", "role":"Engineer",
            "experience_years":3,"target_company":"Example"}).status_code == 200
        assert b.get("/api/profile").status_code == 404
        for time in ("09:30", "10:30"):
            assert a.put("/api/schedule", json={"enabled":True,
                "practice_time":time,"timezone":"UTC"}).status_code == 200
        assert a.get("/api/schedule").json()["practice_time"] == "10:30"
        assert b.get("/api/schedule").json()["enabled"] is False
        pg.dispose()
        assert a.get("/api/auth/me").status_code == 200
        assert a.get("/api/schedule").json()["practice_time"] == "10:30"

def test_postgres_concurrent_quota(pg, monkeypatch):
    monkeypatch.setenv("IG_AI_USER_DAILY", "3")
    monkeypatch.setenv("IG_AI_GLOBAL_DAILY", "5")
    def attempt(uid):
        try:
            reserve(uid, pg)
            return 200
        except HTTPException as exc:
            return exc.status_code
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(attempt, [1, 2]*8))
    assert results.count(200) == 5
    assert results.count(429) == 11
    with pg.connect() as conn:
        counts = conn.execute(text("SELECT user_id,count(*) FROM ai_usage GROUP BY user_id")).all()
    assert sum(n for _, n in counts) == 5
    assert all(n <= 3 for _, n in counts)

def test_postgres_mock_workflow(pg, monkeypatch):
    from test_final_integration import test_mock_interview_security_and_recovery
    headers = {"Origin": "http://localhost:5173", "X-IG-CSRF": "1"}
    with TestClient(app, headers=headers) as a, TestClient(app, headers=headers) as b:
        test_mock_interview_security_and_recovery((a, b, pg), monkeypatch)


def test_postgres_account_deletion(pg):
    from test_account_deletion import exercise
    exercise(pg)
