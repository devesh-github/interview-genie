from datetime import date
from pydantic import BaseModel

class DayStats(BaseModel):
    day: date
    generated: int
    answered: int
    evaluated: int
    average_score: float | None

class SkillStats(BaseModel):
    skill: str
    evaluated: int
    average_score: float

class Dashboard(BaseModel):
    days: int
    generated: int
    answered: int
    evaluated: int
    average_score: float | None
    score_change: float | None
    completion_rate: float
    current_streak: int
    longest_streak: int
    readiness: float | None
    trend: list[DayStats]
    skills: list[SkillStats]
