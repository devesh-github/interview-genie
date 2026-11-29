
from datetime import datetime
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
)


Score = Annotated[
    float,
    Field(ge=0, le=10, allow_inf_nan=False),
]

FeedbackItem = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=500,
    ),
]


class GeneratedEvaluation(BaseModel):
    """Validated response from the AI provider."""

    model_config = ConfigDict(extra="forbid")

    technical_accuracy: Score
    depth: Score
    clarity: Score
    practical_application: Score

    strengths: list[FeedbackItem] = Field(
        max_length=3,
    )

    improvements: list[FeedbackItem] = Field(
        min_length=1,
        max_length=3,
    )

    model_answer: str = Field(
        min_length=1,
        max_length=4000,
    )


class EvaluationResponse(GeneratedEvaluation):
    """Evaluation returned by the REST API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    answer_id: int
    overall_score: Score
    rubric_version: str
    evaluated_at: datetime
