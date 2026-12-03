from typing import Literal, Annotated
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from app.schemas.evaluation import Score

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")
class StartInterview(Strict):
    request_id: UUID
    role: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
    kind: Literal["Technical", "Behavioral", "Mixed"]
    difficulty: Literal["Easy", "Medium", "Hard", "Adaptive"]
    duration: Literal[15, 30, 45]
class QuestionSet(Strict):
    questions: list[Text] = Field(min_length=5, max_length=5)
class SaveAnswer(Strict):
    answer_text: Annotated[str, StringConstraints(strip_whitespace=True, max_length=6000)]
class Feedback(Strict):
    position: int = Field(ge=1, le=5)
    score: Score
    feedback: Text
class GeneratedReport(Strict):
    feedback: list[Feedback] = Field(min_length=1, max_length=5)
    strengths: list[Text] = Field(max_length=3)
    improvements: list[Text] = Field(min_length=1, max_length=3)
