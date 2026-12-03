
import logging

from collections.abc import Callable
from datetime import date
from threading import Lock

import httpx

from fastapi import HTTPException
from google.genai import errors as genai_errors
from sqlalchemy.orm import Session

from app.llm.provider import LLMProvider
from app.models.answer import Answer
from app.models.question import Question
from app.repositories import answer_repository as repo
from app.schemas.answer import (
    AnswerCreate,
    AnswerResponse,
    DailyProgressResponse,
)
from app.schemas.evaluation import EvaluationResponse
from app.services import evaluation_service
from app.services.profile_service import require_profile


logger = logging.getLogger("uvicorn.error")

ProviderFactory = Callable[[], LLMProvider]

_evaluation_locks = tuple(
    Lock() for _ in range(64)
)


def _require_question(
    db: Session,
    question_id: int,
) -> Question:
    profile = require_profile(db)

    question = repo.get_question(
        db,
        question_id,
        profile.id,
    )

    if question is None:
        raise HTTPException(
            status_code=404,
            detail="Question not found",
        )

    return question


def _require_answer(
    db: Session,
    answer_id: int,
) -> Answer:
    profile = require_profile(db)

    answer = repo.get_answer(
        db,
        answer_id,
        profile.id,
    )

    if answer is None:
        raise HTTPException(
            status_code=404,
            detail="Answer not found",
        )

    return answer


def _build_response(
    db: Session,
    answer: Answer,
) -> AnswerResponse:
    evaluation = repo.get_evaluation(
        db,
        answer.id,
    )

    return AnswerResponse(
        id=answer.id,
        question_id=answer.question_id,
        answer_text=answer.answer_text,
        created_at=answer.created_at,
        evaluation=(
            EvaluationResponse.model_validate(
                evaluation
            )
            if evaluation is not None
            else None
        ),
    )


def _evaluation_error(
    status_code: int,
    code: str,
    message: str,
    answer_id: int,
) -> HTTPException:
    return HTTPException(
        status_code=status_code,
        detail={
            "code": code,
            "message": message,
            "answer_id": answer_id,
            "answer_saved": True,
        },
    )


def _evaluate_if_needed(
    db: Session,
    answer: Answer,
    question: Question,
    provider_factory: ProviderFactory,
) -> AnswerResponse:
    answer_id = answer.id

    lock = _evaluation_locks[
        answer_id % len(_evaluation_locks)
    ]

    # Release any existing read transaction.
    db.commit()

    with lock:
        existing = repo.get_evaluation(
            db,
            answer_id,
        )

        if existing is not None:
            return _build_response(db, answer)

        # Construct the prompt while ORM objects
        # are still attached to the session.
        prompt = evaluation_service.build_evaluation_prompt(
            question,
            answer,
        )

        # Release the database transaction before
        # making the external AI request.
        db.commit()

        try:
            provider = provider_factory()

        except ValueError as exc:
            logger.error(
                "AI configuration error: answer_id=%s",
                answer_id,
            )

            raise _evaluation_error(
                503,
                "AI_NOT_CONFIGURED",
                "Answer saved. AI provider is not configured.",
                answer_id,
            ) from exc

        try:
            evaluation = evaluation_service.evaluate_prompt(
                answer_id=answer_id,
                prompt=prompt,
                provider=provider,
            )

        except HTTPException as exc:
            if exc.status_code != 429:
                raise
            raise _evaluation_error(429, "AI_QUOTA_EXCEEDED", "Answer saved. Application AI daily limit reached.", answer_id) from exc

        except genai_errors.APIError as exc:
            logger.error(
                "Gemini evaluation failed: "
                "answer_id=%s, code=%s, status=%s",
                answer_id,
                exc.code,
                getattr(exc, "status", "Unknown"),
            )

            if exc.code == 429:
                raise _evaluation_error(
                    429,
                    "AI_QUOTA_EXCEEDED",
                    (
                        "Answer saved. Free AI quota "
                        "reached. Please try again later."
                    ),
                    answer_id,
                ) from exc

            raise _evaluation_error(
                502,
                "AI_PROVIDER_ERROR",
                (
                    "Answer saved. AI evaluation "
                    "is temporarily unavailable."
                ),
                answer_id,
            ) from exc

        except (
            httpx.TransportError,
            TimeoutError,
            OSError,
        ) as exc:
            logger.error(
                "AI connection error: "
                "answer_id=%s, exception=%s",
                answer_id,
                type(exc).__name__,
            )

            raise _evaluation_error(
                503,
                "AI_CONNECTION_ERROR",
                (
                    "Answer saved. Could not connect "
                    "to the AI provider."
                ),
                answer_id,
            ) from exc

        except (
            ValueError,
            TypeError,
            RuntimeError,
        ) as exc:
            logger.error(
                "Invalid AI evaluation: "
                "answer_id=%s, exception=%s",
                answer_id,
                type(exc).__name__,
            )

            raise _evaluation_error(
                502,
                "AI_INVALID_RESPONSE",
                (
                    "Answer saved. AI evaluation "
                    "could not be validated."
                ),
                answer_id,
            ) from exc

        repo.save_evaluation(
            db,
            evaluation,
        )

        return _build_response(
            db,
            answer,
        )


def submit_answer(
    db: Session,
    question_id: int,
    data: AnswerCreate,
    provider_factory: ProviderFactory,
) -> AnswerResponse:
    question = _require_question(
        db,
        question_id,
    )

    answer = repo.get_or_create_answer(
        db,
        question.id,
        data.answer_text,
    )

    return _evaluate_if_needed(
        db,
        answer,
        question,
        provider_factory,
    )


def get_answer(
    db: Session,
    answer_id: int,
) -> AnswerResponse:
    answer = _require_answer(
        db,
        answer_id,
    )

    return _build_response(
        db,
        answer,
    )


def list_answers(
    db: Session,
    question_id: int,
) -> list[AnswerResponse]:
    question = _require_question(
        db,
        question_id,
    )

    return [
        _build_response(db, answer)
        for answer in repo.list_answers(
            db,
            question.id,
        )
    ]


def retry_evaluation(
    db: Session,
    answer_id: int,
    provider_factory: ProviderFactory,
) -> AnswerResponse:
    answer = _require_answer(
        db,
        answer_id,
    )

    question = _require_question(
        db,
        answer.question_id,
    )

    return _evaluate_if_needed(
        db,
        answer,
        question,
        provider_factory,
    )


def get_daily_progress(
    db: Session,
) -> DailyProgressResponse:
    profile = require_profile(db)

    rows = repo.get_daily_progress_rows(
        db,
        profile.id,
        date.today(),
    )

    question_ids = set()
    answered_ids = set()
    latest_scores = {}

    for question_id, answer_id, score in rows:
        question_ids.add(question_id)

        if answer_id is not None:
            answered_ids.add(question_id)

        if (
            score is not None
            and question_id not in latest_scores
        ):
            latest_scores[question_id] = score

    total = len(question_ids)
    answered = len(answered_ids)
    evaluated = len(latest_scores)

    completion = (
        round(answered / total * 100, 2)
        if total
        else 0.0
    )

    average = (
        round(
            sum(latest_scores.values()) / evaluated,
            2,
        )
        if evaluated
        else None
    )

    return DailyProgressResponse(
        total_questions=total,
        answered_questions=answered,
        evaluated_questions=evaluated,
        remaining_questions=total - answered,
        completion_percentage=completion,
        average_score=average,
    )
