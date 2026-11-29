
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class GeneratedQuestion(BaseModel):
    skill: str = Field(min_length=1, max_length=100)

    difficulty: Literal["Easy", "Medium", "Hard"]

    question: str = Field(min_length=15)


class GeneratedQuestionSet(BaseModel):
    questions: list[GeneratedQuestion] = Field(
        min_length=5,
        max_length=5,
    )


class QuestionResponse(BaseModel):
    id: int
    question_date: date
    position: int
    skill: str
    difficulty: str
    question_text: str

    model_config = ConfigDict(from_attributes=True)
