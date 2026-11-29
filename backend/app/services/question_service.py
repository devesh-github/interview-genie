
import json
from datetime import date, timedelta

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.llm.provider import LLMProvider
from app.models.question import Question
from app.repositories import profile_repository as repo
from app.schemas.question import GeneratedQuestionSet
from app.services.profile_service import require_profile


def get_questions(db: Session, profile_id: int, day: date):
    return db.scalars(
        select(Question)
        .where(
            Question.profile_id == profile_id,
            Question.question_date == day,
        )
        .order_by(Question.position)
    ).all()


def generate_daily_questions(
    db: Session,
    provider: LLMProvider,
):
    profile = require_profile(db)
    today = date.today()

    existing = get_questions(db, profile.id, today)

    if existing:
        return existing

    skills = repo.list_skills(db, profile.id)

    if not skills:
        raise HTTPException(
            status_code=400,
            detail="Add at least one skill first",
        )

    skill_summary = "\n".join(
        f"- {s.name}: {s.level}, priority {s.priority}"
        for s in skills
    )

    history_start = today - timedelta(days=30)

    history = db.scalars(
        select(Question)
        .where(
            Question.profile_id == profile.id,
            Question.question_date >= history_start,
        )
        .order_by(Question.id.desc())
        .limit(100)
    ).all()

    previous = "\n".join(
        q.question_text for q in history
    ) or "None"

    prompt = f"""
You are an experienced technical interviewer.

Generate exactly five personalized interview questions.

Candidate:
Target role: {profile.role}
Experience: {profile.experience_years} years
Target company: {profile.target_company}

Skills:
{skill_summary}

Requirements:
- Generate exactly 5 questions.
- Prioritize high-priority skills.
- Match difficulty to candidate experience.
- Include conceptual and practical questions.
- Include at least one scenario-based question.
- Tailor the style to the target company.
- Do not claim these are actual company interview questions.
- Avoid repeating previous questions.
- Do not provide answers.

Previous questions:
{previous}

Return ONLY valid JSON matching:

{{
  "questions": [
    {{
      "skill": "Python",
      "difficulty": "Medium",
      "question": "Explain..."
    }}
  ]
}}

Allowed difficulty values: Easy, Medium, Hard.
"""

    try:
        raw = provider.generate(prompt)

        parsed = GeneratedQuestionSet.model_validate(
            json.loads(raw)
        )

    except (ValueError, RuntimeError, TypeError) as exc:
        raise HTTPException(
            status_code=502,
            detail="AI response could not be validated",
        ) from exc

    normalized = [
        item.question.strip().casefold()
        for item in parsed.questions
    ]

    if len(set(normalized)) != 5:
        raise HTTPException(
            status_code=502,
            detail="AI generated duplicate questions",
        )

    questions = []

    for index, item in enumerate(parsed.questions, start=1):
        question = Question(
            profile_id=profile.id,
            question_date=today,
            position=index,
            skill=item.skill,
            difficulty=item.difficulty,
            question_text=item.question,
        )

        db.add(question)
        questions.append(question)

    db.commit()

    for question in questions:
        db.refresh(question)

    return questions
