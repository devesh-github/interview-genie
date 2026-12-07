import json
import time
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text, update
from sqlalchemy.orm import Session

from app.main import app
from app.database.session import Base, get_db
from app.models.auth import LoginSession
from app.api import auth, mock_interview
from app.services.quota import reserve


HEADERS = {
    "Origin": "http://localhost:5173",
    "X-IG-CSRF": "1",
}


@pytest.fixture
def environment(tmp_path, monkeypatch):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'integration.db'}",
        connect_args={"check_same_thread": False},
    )

    Base.metadata.create_all(engine)

    def override_db():
        with Session(engine, expire_on_commit=False) as db:
            yield db

    monkeypatch.setitem(
        app.dependency_overrides,
        get_db,
        override_db,
    )

    monkeypatch.setattr(auth, "reserve_attempt", lambda *args: None)

    a = TestClient(app, headers=HEADERS)
    b = TestClient(app, headers=HEADERS)

    try:
        yield a, b, engine
    finally:
        a.close()
        b.close()
        engine.dispose()


def register(client, email):
    response = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": "integration-password-123",
        },
    )
    assert response.status_code == 201
    return response.json()


def profile(client):
    response = client.put(
        "/api/profile",
        json={
            "name": "Integration User",
            "role": "Software Engineer",
            "experience_years": 5,
            "target_company": "Example",
        },
    )
    assert response.status_code == 200


@pytest.mark.parametrize("path", [
    "/api/auth/me",
    "/api/profile",
    "/api/skills",
    "/api/questions/today",
    "/api/questions/today/progress",
    "/api/learning/insights",
    "/api/analytics/dashboard",
    "/api/schedule",
    "/api/mock-interviews",
])
def test_protected_endpoints(environment, path):
    a, _, _ = environment
    response = a.get(path)
    assert response.status_code == 401
    assert response.headers["Cache-Control"] == "no-store"


def test_schedule_account_isolation(environment):
    a, b, _ = environment
    register(a, "schedule-a@example.com")
    register(b, "schedule-b@example.com")

    response = a.put("/api/schedule", json={
        "enabled": True,
        "practice_time": "09:30",
        "timezone": "Europe/London",
    })

    assert response.status_code == 200
    assert a.get("/api/schedule").json()["enabled"] is True
    assert b.get("/api/schedule").json()["enabled"] is False

    response = a.put(
        "/api/schedule",
        json={"enabled": False},
        headers={"Origin": "https://invalid.example"},
    )

    assert response.status_code == 403
    assert a.get("/api/schedule").json()["enabled"] is True


def test_expired_session(environment):
    a, _, engine = environment
    register(a, "expired@example.com")

    assert a.get("/api/auth/me").status_code == 200

    with engine.begin() as conn:
        conn.execute(
            update(LoginSession).values(
                expires=int(time.time()) - 1
            )
        )

    assert a.get("/api/auth/me").status_code == 401
    assert a.get("/api/mock-interviews").status_code == 401


def test_validation_does_not_expose_password(environment):
    a, _, _ = environment
    password = "Secret123"

    response = a.post("/api/auth/register", json={
        "email": "privacy@example.com",
        "password": password,
    })

    assert response.status_code == 422
    assert password not in response.text


def test_mock_interview_security_and_recovery(
    environment, monkeypatch
):
    a, b, _ = environment

    register(a, "mock-a@example.com")
    register(b, "mock-b@example.com")

    profile(a)
    profile(b)

    calls = []

    class FakeProvider:
        def generate(self, prompt):
            calls.append(prompt)

            if len(calls) == 1:
                return json.dumps({
                    "questions": [
                        f"Explain concept number {i}"
                        for i in range(1, 6)
                    ]
                })

            if len(calls) == 2:
                return "invalid-json"

            return json.dumps({
                "feedback": [{
                    "position": 1,
                    "score": 8,
                    "feedback": "Good explanation",
                }],
                "strengths": ["Clear explanation"],
                "improvements": ["Add examples"],
            })

    monkeypatch.setattr(
        mock_interview,
        "request_provider",
        lambda db: FakeProvider(),
    )

    setup = {
        "request_id": str(uuid4()),
        "role": "Software Engineer",
        "kind": "Technical",
        "difficulty": "Medium",
        "duration": 15,
    }

    response = a.post("/api/mock-interviews", json=setup)
    assert response.status_code == 201

    interview_id = response.json()["id"]
    path = f"/api/mock-interviews/{interview_id}"

    # Duplicate request must return the same interview.
    response = a.post("/api/mock-interviews", json=setup)
    assert response.status_code == 201
    assert response.json()["id"] == interview_id
    assert len(calls) == 1

    # Other accounts cannot see or modify the interview.
    assert b.get("/api/mock-interviews").json() == []
    assert b.get(path).status_code == 404

    assert b.put(
        f"{path}/answers/1",
        json={"answer_text": "Unauthorized modification"},
    ).status_code == 404

    assert b.post(f"{path}/finish").status_code == 404
    assert b.post(f"{path}/evaluate").status_code == 404
    assert len(calls) == 1

    # Owner saves an answer and finishes.
    answer = "My original interview answer"

    assert a.put(
        f"{path}/answers/1",
        json={"answer_text": answer},
    ).status_code == 200

    assert a.post(f"{path}/evaluate").status_code == 409
    assert a.post(f"{path}/finish").status_code == 200

    # Malformed AI output must not destroy saved answers.
    assert a.post(f"{path}/evaluate").status_code == 502

    saved = a.get(path).json()
    assert saved["answers"]["1"] == answer
    assert saved["report"] is None
    assert saved["status"] == "finished"

    # Explicit retry succeeds.
    response = a.post(f"{path}/evaluate")
    assert response.status_code == 200
    assert response.json()["report"]["overall_score"] == 1.6
    assert response.json()["status"] == "evaluated"

    # Cached report must not trigger another AI request.
    assert a.post(f"{path}/evaluate").status_code == 200
    assert len(calls) == 3


def test_concurrent_quota_enforcement(tmp_path, monkeypatch):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'concurrent-quota.db'}"
    )

    try:
        with engine.begin() as conn:
            conn.execute(text(
                "CREATE TABLE ai_usage ("
                "id INTEGER PRIMARY KEY, "
                "day TEXT NOT NULL, "
                "user_id INTEGER NOT NULL)"
            ))

        monkeypatch.setenv("IG_AI_USER_DAILY", "3")
        monkeypatch.setenv("IG_AI_GLOBAL_DAILY", "5")

        def attempt(user_id):
            try:
                reserve(user_id, engine)
                return 200
            except HTTPException as exc:
                return exc.status_code

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(
                attempt,
                [1, 2] * 8,
            ))

        assert results.count(200) == 5
        assert results.count(429) == 11

        with engine.connect() as conn:
            counts = conn.execute(text(
                "SELECT user_id, count(*) "
                "FROM ai_usage GROUP BY user_id"
            )).all()

        assert sum(count for _, count in counts) == 5
        assert all(count <= 3 for _, count in counts)

    finally:
        engine.dispose()
