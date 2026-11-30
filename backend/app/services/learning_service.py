from datetime import date
from sqlalchemy.orm import Session
from app.repositories import learning_repository, profile_repository
from app.schemas.learning import LearningInsights, SkillInsight
from app.services.adaptive_service import plan_practice
from app.services.profile_service import require_profile

DIMENSIONS = ("technical_accuracy", "depth", "clarity", "practical_application")


def normalize_skill(name: str) -> str:
    return " ".join(name.split()).casefold()


def weighted_score(rows, field, today):
    weights = [2 if (today - row["question_date"]).days < 30 else 1 for row in rows]
    return round(sum(row[field] * w for row, w in zip(rows, weights)) / sum(weights), 2) if rows else None


def classify(score, count, level):
    if count < 3:
        return "Unassessed", {"Beginner": "Easy", "Intermediate": "Medium", "Advanced": "Medium"}.get(level, "Medium")
    if score < 4:
        return "Foundation needed", "Easy"
    if score < 6:
        return "Developing", "Medium"
    if score < 8:
        return "Proficient", "Medium"
    return "Strong", "Hard"


def build_insights(db: Session, profile_id: int, today: date) -> LearningInsights:
    rows = learning_repository.recent_evaluations(db, profile_id, today)
    skills = []
    active_rows = []
    seen = set()
    for skill in profile_repository.list_skills(db, profile_id):
        key = normalize_skill(skill.name)
        if key in seen:
            continue
        seen.add(key)
        samples = [row for row in rows if normalize_skill(row["skill"]) == key]
        active_rows.extend(samples)
        score = weighted_score(samples, "overall_score", today)
        mastery, difficulty = classify(score, len(samples), skill.level)
        dimensions = {d: weighted_score(samples, d, today) for d in DIMENSIONS} if samples else {}
        if mastery == "Unassessed":
            recommendation = "Complete at least three distinct evaluated questions to establish a baseline."
        elif mastery == "Strong":
            recommendation = "Maintain your skills with advanced scenarios."
        else:
            weakest = min(dimensions, key=dimensions.get).replace("_", " ")
            recommendation = f"Focus on {weakest} in your next practice sessions."
        skills.append(SkillInsight(skill=skill.name, priority=skill.priority,
            level=skill.level, evaluated_questions=len(samples), average_score=score,
            mastery=mastery, dimension_scores=dimensions,
            recommendation=recommendation, difficulty=difficulty))
    focus = sorted((s for s in skills if s.mastery in ("Foundation needed", "Developing")), key=lambda s: s.average_score)
    return LearningInsights(skills=skills, evaluated_questions=len(active_rows),
        average_score=weighted_score(active_rows, "overall_score", today),
        focus_skills=[s.skill for s in focus], practice_plan=plan_practice(skills))


def get_learning_insights(db: Session) -> LearningInsights:
    return build_insights(db, require_profile(db).id, date.today())
