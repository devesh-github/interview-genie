from typing import Literal
from pydantic import BaseModel

Difficulty = Literal["Easy", "Medium", "Hard"]

class SkillInsight(BaseModel):
    skill: str
    priority: str
    level: str
    evaluated_questions: int
    average_score: float | None
    mastery: str
    dimension_scores: dict[str, float]
    recommendation: str
    difficulty: Difficulty

class PracticeSlot(BaseModel):
    skill: str
    difficulty: Difficulty

class LearningInsights(BaseModel):
    skills: list[SkillInsight]
    evaluated_questions: int
    average_score: float | None
    focus_skills: list[str]
    practice_plan: list[PracticeSlot]
