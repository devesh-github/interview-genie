from datetime import date

from app.llm.provider import (
    LLMProvider,
    get_llm_provider,
)
from app.schemas.question import QuestionResponse
from app.services import question_service

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.repositories import profile_repository as repo
from app.schemas.profile import (
    ProfileCreate,
    ProfileResponse,
    SkillCreate,
    SkillResponse,
)
from app.services import profile_service as service
from fastapi import HTTPException
from google.genai import errors as genai_errors

router = APIRouter(prefix="/api")


@router.get("/profile", response_model=ProfileResponse)
def get_profile(db: Session = Depends(get_db)):
    return service.require_profile(db)


@router.put("/profile", response_model=ProfileResponse)
def save_profile(
    data: ProfileCreate,
    db: Session = Depends(get_db),
):
    return service.save_profile(db, data)


@router.get("/skills", response_model=list[SkillResponse])
def get_skills(db: Session = Depends(get_db)):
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


@router.delete("/skills/{skill_id}", status_code=204)
def delete_skill(
    skill_id: int,
    db: Session = Depends(get_db),
):
    service.remove_skill(db, skill_id)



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
    # Check before initializing the AI client.
    profile = service.require_profile(db)

    existing = question_service.get_questions(
        db, profile.id, date.today()
    )

    if existing:
        return existing

    provider = get_llm_provider()

    
    try:
        provider = get_llm_provider()

        return question_service.generate_daily_questions(
            db, provider
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=503,
            detail="AI provider is not configured",
        ) from exc

    except genai_errors.APIError as exc:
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

