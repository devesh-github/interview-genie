
from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)

from app.schemas.evaluation import EvaluationResponse


class AnswerCreate(BaseModel):
    """Candidate answer submitted through the API."""

    model_config = ConfigDict(extra="forbid")

    answer_text: str = Field(
        min_length=1,
        max_length=6000,
    )

    @field_validator("answer_text", mode="before")
    @classmethod
    def normalize_answer(cls, value):
        if isinstance(value, str):
            return value.strip()

        return value


class AnswerResponse(BaseModel):
    """Stored answer returned by the REST API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    question_id: int
    answer_text: str
    created_at: datetime

    evaluation: EvaluationResponse | None = None


class DailyProgressResponse(BaseModel):
    """Completion statistics for today's questions."""

    total_questions: int = Field(ge=0)
    answered_questions: int = Field(ge=0)
    evaluated_questions: int = Field(ge=0)
    remaining_questions: int = Field(ge=0)

    completion_percentage: float = Field(
        ge=0,
        le=100,
    )

    average_score: float | None = Field(
        default=None,
        ge=0,
        le=10,
    )
