import json
from datetime import date
import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.database.session import Base
from app.models import profile, question, answer, evaluation
from app.models.profile import Profile, Skill
from app.services.learning_service import build_insights
from app.services.question_service import generate_daily_questions

@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.info["user_id"] = 1
        session.add(Profile(id=1,user_id=1,name="Test",role="Engineer",experience_years=2,target_company="Test"))
        session.add_all([Skill(profile_id=1,name="Python",level="Beginner",priority="High"),
                         Skill(profile_id=1,name="SQL",level="Advanced",priority="Low")])
        session.commit()
        yield session
    engine.dispose()

class FakeProvider:
    def __init__(self, plan, invalid=False):
        self.plan = plan
        self.calls = 0
        self.invalid = invalid
    def generate(self, prompt):
        self.calls += 1
        assert "Adaptive practice plan" in prompt
        return json.dumps({"questions": [{"skill": "Unknown" if self.invalid else s.skill,
            "difficulty": s.difficulty, "question": f"Explain technical concept number {i} in detail."}
            for i,s in enumerate(self.plan)]})


def test_plan_and_cache(db):
    plan = build_insights(db,1,date.today()).practice_plan
    assert len(plan) == 5
    assert {s.skill for s in plan} == {"Python", "SQL"}
    provider = FakeProvider(plan)
    first = generate_daily_questions(db,provider)
    second = generate_daily_questions(db,provider)
    assert [q.id for q in first] == [q.id for q in second]
    assert [(q.skill,q.difficulty) for q in first] == [(s.skill,s.difficulty) for s in plan]
    assert provider.calls == 1


def test_invalid_plan_rejected(db):
    provider = FakeProvider(build_insights(db,1,date.today()).practice_plan, True)
    with pytest.raises(HTTPException) as exc:
        generate_daily_questions(db,provider)
    assert exc.value.status_code == 502
    assert provider.calls == 1
