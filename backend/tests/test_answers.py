import json

from datetime import date
from types import SimpleNamespace

import httpx
import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient
from google.genai import errors as genai_errors
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api import routes
from app.database.session import Base, get_db

from app.models import profile, question, answer, evaluation
from app.models.answer import Answer
from app.models.evaluation import Evaluation
from app.models.question import Question

from app.services import answer_service


VALID_EVALUATION = {
    "technical_accuracy": 8,
    "depth": 7,
    "clarity": 9,
    "practical_application": 6,
    "strengths": [
        "Correct technical explanation"
    ],
    "improvements": [
        "Include a practical example"
    ],
    "model_answer": (
        "A generator produces values lazily "
        "using the yield keyword."
    ),
}

ANSWER_TEXT = (
    "A Python generator produces values lazily."
)


class MockProvider:
    def __init__(self):
        self.calls = 0
        self.error = None
        self.raw_response = json.dumps(
            VALID_EVALUATION
        )

    def generate(self, prompt):
        self.calls += 1

        if self.error is not None:
            raise self.error

        return self.raw_response


@pytest.fixture
def env(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={
            "check_same_thread": False,
        },
        poolclass=StaticPool,
    )

    Base.metadata.create_all(engine)

    with Session(engine) as db:
        questions = [
            Question(
                profile_id=1,
                question_date=date.today(),
                position=index,
                skill="Python",
                difficulty="Medium",
                question_text=(
                    f"Explain Python concept {index}."
                ),
            )
            for index in range(1, 6)
        ]

        db.add_all(questions)
        db.commit()

        question_ids = [
            item.id for item in questions
        ]

    def override_get_db():
        with Session(engine) as db:
            yield db

    mock_provider = MockProvider()

    factory_calls = {"count": 0}

    def mock_factory():
        factory_calls["count"] += 1
        return mock_provider

    monkeypatch.setattr(
        answer_service,
        "require_profile",
        lambda db: SimpleNamespace(id=1),
    )

    monkeypatch.setattr(
        routes,
        "get_llm_provider",
        mock_factory,
    )

    # Use the actual API router without starting
    # the production application's database lifespan.
    test_app = FastAPI()
    test_app.include_router(routes.router)
    test_app.dependency_overrides[routes.require_user] = lambda: None

    test_app.dependency_overrides[
        get_db
    ] = override_get_db

    with TestClient(test_app) as client:
        yield SimpleNamespace(
            client=client,
            engine=engine,
            provider=mock_provider,
            factory_calls=factory_calls,
            question_ids=question_ids,
            question_id=question_ids[0],
        )

    engine.dispose()


def submit(env, text=ANSWER_TEXT, question_id=None):
    if question_id is None:
        question_id = env.question_id

    return env.client.post(
        f"/api/questions/{question_id}/answers",
        json={"answer_text": text},
    )


def progress(env):
    response = env.client.get(
        "/api/questions/today/progress"
    )

    assert response.status_code == 200

    return response.json()


def database_counts(env):
    with Session(env.engine) as db:
        return (
            db.scalar(
                select(func.count())
                .select_from(Answer)
            ),
            db.scalar(
                select(func.count())
                .select_from(Evaluation)
            ),
        )


def test_valid_answer_submission(env):
    response = submit(env)

    assert response.status_code == 200

    data = response.json()

    assert data["question_id"] == env.question_id
    assert data["answer_text"] == ANSWER_TEXT
    assert data["evaluation"] is not None
    assert data["evaluation"]["overall_score"] == 7.5
    assert data["evaluation"]["rubric_version"] == "1.0"

    assert env.provider.calls == 1
    assert database_counts(env) == (1, 1)


def test_duplicate_answer_uses_cache(env):
    first = submit(env).json()
    second = submit(env).json()

    assert first["id"] == second["id"]

    assert (
        first["evaluation"]["id"]
        == second["evaluation"]["id"]
    )

    assert env.provider.calls == 1
    assert env.factory_calls["count"] == 1
    assert database_counts(env) == (1, 1)


def test_whitespace_normalization(env):
    first = submit(env).json()

    second = submit(
        env,
        f"  {ANSWER_TEXT}  ",
    ).json()

    assert first["id"] == second["id"]
    assert env.provider.calls == 1


def test_revised_answer_creates_attempt(env):
    first = submit(env).json()

    second = submit(
        env,
        ANSWER_TEXT + " It uses yield.",
    ).json()

    assert first["id"] != second["id"]
    assert env.provider.calls == 2
    assert database_counts(env) == (2, 2)


def test_same_answer_different_question(env):
    first = submit(env).json()

    second = submit(
        env,
        question_id=env.question_ids[1],
    ).json()

    assert first["id"] != second["id"]
    assert env.provider.calls == 2


@pytest.mark.parametrize(
    "invalid_answer",
    [
        "",
        "   ",
        "x" * 6001,
        None,
    ],
)
def test_invalid_answer(env, invalid_answer):
    response = submit(env, invalid_answer)

    assert response.status_code == 422
    assert env.provider.calls == 0
    assert database_counts(env) == (0, 0)


def test_unknown_question(env):
    response = submit(
        env,
        question_id=999999,
    )

    assert response.status_code == 404
    assert env.provider.calls == 0


def test_unknown_answer(env):
    response = env.client.get(
        "/api/answers/999999"
    )

    assert response.status_code == 404
    assert env.provider.calls == 0


def test_answer_history(env):
    first = submit(env).json()

    second = submit(
        env,
        ANSWER_TEXT + " Additional explanation.",
    ).json()

    response = env.client.get(
        f"/api/questions/{env.question_id}/answers"
    )

    assert response.status_code == 200

    history = response.json()

    assert len(history) == 2
    assert history[0]["id"] == second["id"]
    assert history[1]["id"] == first["id"]
    assert env.provider.calls == 2


def test_get_answer_does_not_call_ai(env):
    submitted = submit(env).json()

    response = env.client.get(
        f"/api/answers/{submitted['id']}"
    )

    assert response.status_code == 200
    assert response.json() == submitted
    assert env.provider.calls == 1


def test_cached_retry_does_not_call_ai(env):
    submitted = submit(env).json()

    response = env.client.post(
        f"/api/answers/{submitted['id']}/evaluate"
    )

    assert response.status_code == 200
    assert response.json() == submitted
    assert env.provider.calls == 1


def test_invalid_ai_json_preserves_answer(env):
    env.provider.raw_response = "invalid JSON"

    response = submit(env)

    assert response.status_code == 502

    detail = response.json()["detail"]

    assert detail["code"] == "AI_INVALID_RESPONSE"
    assert detail["answer_saved"] is True

    assert database_counts(env) == (1, 0)

    stored = env.client.get(
        f"/api/answers/{detail['answer_id']}"
    ).json()

    assert stored["answer_text"] == ANSWER_TEXT
    assert stored["evaluation"] is None


@pytest.mark.parametrize(
    "invalid_score",
    [-1, 11],
)
def test_invalid_ai_score(env, invalid_score):
    invalid = {
        **VALID_EVALUATION,
        "technical_accuracy": invalid_score,
    }

    env.provider.raw_response = json.dumps(
        invalid
    )

    response = submit(env)

    assert response.status_code == 502
    assert database_counts(env) == (1, 0)


def test_missing_feedback_field(env):
    invalid = VALID_EVALUATION.copy()

    del invalid["model_answer"]

    env.provider.raw_response = json.dumps(
        invalid
    )

    response = submit(env)

    assert response.status_code == 502
    assert database_counts(env) == (1, 0)


def test_quota_error_preserves_answer(env):
    env.provider.error = genai_errors.ClientError(
        429,
        {
            "error": {
                "code": 429,
                "message": "Mock quota exhausted",
                "status": "RESOURCE_EXHAUSTED",
            }
        },
    )

    response = submit(env)

    assert response.status_code == 429

    detail = response.json()["detail"]

    assert detail["code"] == "AI_QUOTA_EXCEEDED"
    assert detail["answer_saved"] is True
    assert database_counts(env) == (1, 0)
    assert env.provider.calls == 1


def test_provider_server_error(env):
    env.provider.error = genai_errors.ServerError(
        503,
        {
            "error": {
                "code": 503,
                "message": "Mock unavailable",
                "status": "UNAVAILABLE",
            }
        },
    )

    response = submit(env)

    assert response.status_code == 502

    assert (
        response.json()["detail"]["code"]
        == "AI_PROVIDER_ERROR"
    )

    assert database_counts(env) == (1, 0)


def test_connection_error(env):
    env.provider.error = httpx.ConnectError(
        "Mock connection failure"
    )

    response = submit(env)

    assert response.status_code == 503

    assert (
        response.json()["detail"]["code"]
        == "AI_CONNECTION_ERROR"
    )

    assert database_counts(env) == (1, 0)


def test_timeout_error(env):
    env.provider.error = httpx.ReadTimeout(
        "Mock timeout"
    )

    response = submit(env)

    assert response.status_code == 503
    assert database_counts(env) == (1, 0)


def test_missing_ai_configuration(env, monkeypatch):
    def unavailable_factory():
        raise ValueError("Mock missing API key")

    monkeypatch.setattr(
        routes,
        "get_llm_provider",
        unavailable_factory,
    )

    response = submit(env)

    assert response.status_code == 503

    assert (
        response.json()["detail"]["code"]
        == "AI_NOT_CONFIGURED"
    )

    assert database_counts(env) == (1, 0)
    assert env.provider.calls == 0


def test_cached_answer_with_missing_configuration(
    env,
    monkeypatch,
):
    first = submit(env).json()

    def unavailable_factory():
        pytest.fail(
            "Cached answer must not initialize AI"
        )

    monkeypatch.setattr(
        routes,
        "get_llm_provider",
        unavailable_factory,
    )

    response = submit(env)

    assert response.status_code == 200
    assert response.json() == first
    assert env.provider.calls == 1


def test_retry_failed_evaluation(env):
    env.provider.raw_response = "invalid JSON"

    failed = submit(env)

    assert failed.status_code == 502

    answer_id = failed.json()["detail"]["answer_id"]

    env.provider.raw_response = json.dumps(
        VALID_EVALUATION
    )

    retried = env.client.post(
        f"/api/answers/{answer_id}/evaluate"
    )

    assert retried.status_code == 200

    data = retried.json()

    assert data["id"] == answer_id
    assert data["evaluation"]["overall_score"] == 7.5

    assert database_counts(env) == (1, 1)
    assert env.provider.calls == 2


def test_initial_daily_progress(env):
    assert progress(env) == {
        "total_questions": 5,
        "answered_questions": 0,
        "evaluated_questions": 0,
        "remaining_questions": 5,
        "completion_percentage": 0.0,
        "average_score": None,
    }

    assert env.provider.calls == 0


def test_daily_progress_after_evaluation(env):
    assert submit(env).status_code == 200

    data = progress(env)

    assert data["total_questions"] == 5
    assert data["answered_questions"] == 1
    assert data["evaluated_questions"] == 1
    assert data["remaining_questions"] == 4
    assert data["completion_percentage"] == 20.0
    assert data["average_score"] == 7.5


def test_progress_after_failed_evaluation(env):
    env.provider.raw_response = "invalid JSON"

    assert submit(env).status_code == 502

    data = progress(env)

    assert data["answered_questions"] == 1
    assert data["evaluated_questions"] == 0
    assert data["completion_percentage"] == 20.0
    assert data["average_score"] is None


def test_multiple_attempts_do_not_inflate_progress(env):
    assert submit(env).status_code == 200

    revised = {
        **VALID_EVALUATION,
        "technical_accuracy": 10,
        "depth": 10,
        "clarity": 10,
        "practical_application": 10,
    }

    env.provider.raw_response = json.dumps(
        revised
    )

    assert submit(
        env,
        ANSWER_TEXT + " Revised explanation.",
    ).status_code == 200

    data = progress(env)

    assert data["answered_questions"] == 1
    assert data["evaluated_questions"] == 1
    assert data["completion_percentage"] == 20.0
    assert data["average_score"] == 10.0

    assert database_counts(env) == (2, 2)


def test_multiple_questions_progress(env):
    assert submit(env).status_code == 200

    assert submit(
        env,
        question_id=env.question_ids[1],
    ).status_code == 200

    data = progress(env)

    assert data["answered_questions"] == 2
    assert data["evaluated_questions"] == 2
    assert data["remaining_questions"] == 3
    assert data["completion_percentage"] == 40.0
    assert data["average_score"] == 7.5


def test_no_daily_questions(env, monkeypatch):
    monkeypatch.setattr(
        answer_service,
        "require_profile",
        lambda db: SimpleNamespace(id=999),
    )

    assert progress(env) == {
        "total_questions": 0,
        "answered_questions": 0,
        "evaluated_questions": 0,
        "remaining_questions": 0,
        "completion_percentage": 0.0,
        "average_score": None,
    }

    assert env.provider.calls == 0


def test_question_ownership(env, monkeypatch):
    monkeypatch.setattr(
        answer_service,
        "require_profile",
        lambda db: SimpleNamespace(id=999),
    )

    response = submit(env)

    assert response.status_code == 404
    assert env.provider.calls == 0


def test_answer_ownership(env, monkeypatch):
    submitted = submit(env).json()

    monkeypatch.setattr(
        answer_service,
        "require_profile",
        lambda db: SimpleNamespace(id=999),
    )

    response = env.client.get(
        f"/api/answers/{submitted['id']}"
    )

    assert response.status_code == 404
    assert env.provider.calls == 1
