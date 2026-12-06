import logging
import httpx
from threading import Lock
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from google.genai import errors as genai_errors
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.llm.provider import get_llm_provider
from app.repositories import profile_repository as repo

from app.schemas.profile import (
    ProfileCreate,
    ProfileResponse,
    SkillCreate,
    SkillResponse,
)

from app.schemas.question import QuestionResponse

from app.schemas.answer import (
    AnswerCreate,
    AnswerResponse,
    DailyProgressResponse,
)

from app.services import profile_service as service
from app.services import question_service
from app.services import answer_service


from app.schemas.learning import LearningInsights
from app.services import learning_service

from app.schemas.analytics import Dashboard
from app.services import analytics_service

from app.api.auth import require_user
from app.services.quota import LimitedProvider
import os

def request_provider(db):
    provider = get_llm_provider()
    if os.getenv("IG_ENFORCE_QUOTA", "0") == "1":
        return LimitedProvider(provider, db.info["user_id"])
    return provider

router = APIRouter(prefix="/api", dependencies=[Depends(require_user)])

logger = logging.getLogger("uvicorn.error")
_generation_locks = [Lock() for _ in range(64)]


# ==================================================
# SPRINT 1: PROFILE MANAGEMENT
# ==================================================


@router.get(
    "/profile",
    response_model=ProfileResponse,
)
def get_profile(
    db: Session = Depends(get_db),
):
    return service.require_profile(db)


@router.put(
    "/profile",
    response_model=ProfileResponse,
)
def save_profile(
    data: ProfileCreate,
    db: Session = Depends(get_db),
):
    return service.save_profile(db, data)


# ==================================================
# SPRINT 1: SKILL MANAGEMENT
# ==================================================


@router.get(
    "/skills",
    response_model=list[SkillResponse],
)
def get_skills(
    db: Session = Depends(get_db),
):
    profile = service.require_profile(db)

    return repo.list_skills(db, profile.id)


@router.post(
    "/skills",
    response_model=SkillResponse,
    status_code=201,
)
def add_skill(
    data: SkillCreate,
    db: Session = Depends(get_db),
):
    return service.add_skill(db, data)


@router.delete(
    "/skills/{skill_id}",
    status_code=204,
)
def delete_skill(
    skill_id: int,
    db: Session = Depends(get_db),
):
    service.remove_skill(db, skill_id)


# ==================================================
# SPRINT 2: DAILY INTERVIEW QUESTIONS
# ==================================================


@router.get(
    "/questions/today",
    response_model=list[QuestionResponse],
)
def get_today_questions(
    db: Session = Depends(get_db),
):
    profile = service.require_profile(db)

    return question_service.get_questions(
        db,
        profile.id,
        date.today(),
    )


@router.post(
    "/questions/generate",
    response_model=list[QuestionResponse],
)
def generate_questions(
    db: Session = Depends(get_db),
):
    db.commit()
    with _generation_locks[db.info["user_id"] % len(_generation_locks)]:
        return _generate_questions_locked(db)


def _generate_questions_locked(db):
    # Check for cached questions before initializing
    # the Gemini provider to conserve free-tier quota.

    profile = service.require_profile(db)

    existing = question_service.get_questions(
        db,
        profile.id,
        date.today(),
    )

    if existing:
        return existing

    try:
        # Initialize the provider only once.
        provider = request_provider(db)

        return question_service.generate_daily_questions(
            db,
            provider,
        )

    except ValueError as exc:
        logger.error(
            "AI provider configuration error: %s",
            type(exc).__name__,
        )

        raise HTTPException(
            status_code=503,
            detail="AI provider is not configured",
        ) from exc

    except (httpx.TransportError, OSError) as exc:
        logger.error("Daily question connection failed: %s", type(exc).__name__)
        raise HTTPException(503, "AI connection unavailable") from exc

    except genai_errors.APIError as exc:
        # Log diagnostic metadata only.
        # Never log API keys, prompts or raw responses.

        logger.error(
            "Gemini request failed: "
            "exception=%s, code=%s, status=%s",
            type(exc).__name__,
            exc.code,
            getattr(exc, "status", "Unknown"),
        )

        if exc.code == 429:
            raise HTTPException(
                status_code=429,
                detail=(
                    "Free AI quota reached. "
                    "Please try again later."
                ),
            ) from exc

        raise HTTPException(
            status_code=502,
            detail="AI provider request failed",
        ) from exc


# ==================================================
# SPRINT 3: DAILY PRACTICE PROGRESS
# ==================================================


@router.get(
    "/questions/today/progress",
    response_model=DailyProgressResponse,
)
def get_daily_progress(
    db: Session = Depends(get_db),
):
    return answer_service.get_daily_progress(db)


# ==================================================
# SPRINT 3: ANSWER SUBMISSION
# ==================================================


@router.post(
    "/questions/{question_id}/answers",
    response_model=AnswerResponse,
)
def submit_answer(
    question_id: int,
    data: AnswerCreate,
    db: Session = Depends(get_db),
):
    return answer_service.submit_answer(
        db,
        question_id,
        data,
        provider_factory=lambda: request_provider(db),
    )


# ==================================================
# SPRINT 3: ANSWER HISTORY
# ==================================================


@router.get(
    "/questions/{question_id}/answers",
    response_model=list[AnswerResponse],
)
def get_question_answers(
    question_id: int,
    db: Session = Depends(get_db),
):
    return answer_service.list_answers(
        db,
        question_id,
    )


@router.get(
    "/answers/{answer_id}",
    response_model=AnswerResponse,
)
def get_answer(
    answer_id: int,
    db: Session = Depends(get_db),
):
    return answer_service.get_answer(
        db,
        answer_id,
    )


# ==================================================
# SPRINT 3: RETRY AI EVALUATION
# ==================================================


@router.post(
    "/answers/{answer_id}/evaluate",
    response_model=AnswerResponse,
)
def retry_answer_evaluation(
    answer_id: int,
    db: Session = Depends(get_db),
):
    return answer_service.retry_evaluation(
        db,
        answer_id,
        provider_factory=lambda: request_provider(db),
    )


@router.get("/learning/insights", response_model=LearningInsights)
def get_learning_insights(db: Session = Depends(get_db)):
    return learning_service.get_learning_insights(db)


@router.get("/analytics/dashboard", response_model=Dashboard)
def get_dashboard(days: int = Query(30), db: Session = Depends(get_db)):
    if days not in (7, 30, 90):
        raise HTTPException(status_code=422, detail="Days must be 7, 30 or 90")
    return analytics_service.get_dashboard(db, days)
