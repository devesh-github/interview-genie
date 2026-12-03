import json
from uuid import uuid4
from types import SimpleNamespace
import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.database.session import Base
from app.api import mock_interview as api
from app.schemas.mock_interview import StartInterview, SaveAnswer

@pytest.fixture
def setup(monkeypatch):
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    calls = []
    class Fake:
        def generate(self, prompt):
            calls.append(prompt)
            if len(calls) == 1:
                return json.dumps({"questions": [f"Explain concept number {i}" for i in range(5)]})
            return json.dumps({"feedback": [{"position": 1, "score": 8, "feedback": "Good"}], "strengths": [], "improvements": ["More detail"]})
    monkeypatch.setattr(api, "request_provider", lambda db: Fake())
    monkeypatch.setattr(api, "require_profile", lambda db: SimpleNamespace(id=1, experience_years=2, target_company="Example"))
    monkeypatch.setattr(api, "list_skills", lambda db, pid: [])
    with Session(engine, expire_on_commit=False) as db:
        db.info["user_id"] = 1
        yield db, calls
    engine.dispose()

def test_lifecycle(setup):
    db, calls = setup
    data = StartInterview(request_id=uuid4(), role="Developer", kind="Technical", difficulty="Medium", duration=15)
    row = api.start(data, db); i = row["id"]
    assert api.start(data, db)["id"] == i
    assert len(calls) == 1
    api.save(i, 1, SaveAnswer(answer_text="Example"), db)
    with pytest.raises(HTTPException) as exc: api.evaluate(i, db)
    assert exc.value.status_code == 409
    api.finish(i, db)
    assert api.evaluate(i, db)["report"]["overall_score"] == 1.6
    api.evaluate(i, db)
    assert len(calls) == 2
    db.info["user_id"] = 2
    assert api.history(db) == []
    with pytest.raises(HTTPException) as exc: api.get_interview(i, db)
    assert exc.value.status_code == 404

def test_deadline(setup, monkeypatch):
    db, calls = setup
    data = StartInterview(request_id=uuid4(), role="Developer", kind="Mixed", difficulty="Easy", duration=15)
    row = api.start(data, db)
    monkeypatch.setattr(api, "now", lambda: row["deadline"])
    with pytest.raises(HTTPException) as exc: api.save(row["id"], 1, SaveAnswer(answer_text="Late"), db)
    assert exc.value.status_code == 409
    assert api.get_interview(row["id"], db)["status"] == "finished"


@pytest.mark.parametrize("wrapper", ["object", "array", "encoded"])
def test_report_response_formats(setup, monkeypatch, wrapper):
    db, calls = setup

    report = {
        "feedback": [
            {
                "position": 1,
                "score": 8,
                "feedback": "Good explanation",
            }
        ],
        "strengths": ["Clear answer"],
        "improvements": ["Add practical examples"],
    }

    payload = json.dumps(report)

    if wrapper == "array":
        payload = json.dumps([report])
    elif wrapper == "encoded":
        payload = json.dumps(payload)

    class FakeProvider:
        def generate(self, prompt):
            calls.append(prompt)
            return payload

    monkeypatch.setattr(
        api,
        "request_provider",
        lambda db: FakeProvider(),
    )

    result = api.generate(
        db,
        "Evaluate interview",
        api.GeneratedReport,
    )

    assert result.feedback[0].score == 8
    assert len(calls) == 1


def test_invalid_report_score_rejected(setup, monkeypatch):
    db, calls = setup

    class FakeProvider:
        def generate(self, prompt):
            calls.append(prompt)
            return json.dumps({
                "feedback": [
                    {
                        "position": 1,
                        "score": 99,
                        "feedback": "Invalid score",
                    }
                ],
                "strengths": [],
                "improvements": ["Improve answer"],
            })

    monkeypatch.setattr(
        api,
        "request_provider",
        lambda db: FakeProvider(),
    )

    with pytest.raises(HTTPException) as exc:
        api.generate(
            db,
            "Evaluate interview",
            api.GeneratedReport,
        )

    assert exc.value.status_code == 502
    assert len(calls) == 1
