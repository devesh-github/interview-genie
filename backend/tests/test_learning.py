from datetime import date, timedelta
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.database.session import Base
from app.models import profile, question, answer, evaluation
from app.models.profile import Profile, Skill
from app.models.question import Question
from app.models.answer import Answer
from app.models.evaluation import Evaluation
from app.services.learning_service import build_insights, classify

@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(Profile(id=1, name="Test", role="Engineer", experience_years=3, target_company="Test"))
        session.add(Skill(profile_id=1, name="Python", level="Advanced", priority="High"))
        session.commit()
        yield session
    engine.dispose()


def add_attempt(db, q, score, suffix):
    a = Answer(question_id=q.id, answer_text=suffix, answer_hash=suffix)
    db.add(a)
    db.flush()
    if score is not None:
        db.add(Evaluation(answer_id=a.id, overall_score=score, technical_accuracy=score,
            depth=score, clarity=score, practical_application=score, strengths=[],
            improvements=["Practice"], model_answer="Example"))
    db.commit()


def test_cold_start(db):
    result = build_insights(db, 1, date.today())
    assert result.average_score is None
    assert result.skills[0].mastery == "Unassessed"
    assert len(result.practice_plan) == 5
    assert all(s.difficulty == "Medium" for s in result.practice_plan)


def test_latest_success_and_recency(db):
    today = date.today()
    for i, (age, score) in enumerate([(0, 4), (40, 8), (1, 4), (100, 10)]):
        q = Question(profile_id=1, question_date=today-timedelta(days=age), position=1,
            skill=" python ", difficulty="Medium", question_text="Test question")
        db.add(q)
        db.flush()
        add_attempt(db, q, 10, "old")
        add_attempt(db, q, score, "new")
        add_attempt(db, q, None, "pending")
    result = build_insights(db, 1, today)
    assert result.evaluated_questions == 3
    assert result.average_score == 4.8
    assert result.focus_skills == ["Python"]
    assert build_insights(db, 2, today).evaluated_questions == 0

@pytest.mark.parametrize("score,expected", [(0,"Foundation needed"),(4,"Developing"),(6,"Proficient"),(8,"Strong")])
def test_thresholds(score, expected):
    assert classify(score, 3, "Advanced")[0] == expected
    assert classify(score, 2, "Advanced")[0] == "Unassessed"
