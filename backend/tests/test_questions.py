import json
from datetime import date

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.session import Base
from app.models.profile import Profile, Skill
from app.services.question_service import generate_daily_questions


class FakeLLMProvider:
    def __init__(self):
        self.calls = 0

    def generate(self, prompt: str) -> str:
        self.calls += 1

        return json.dumps({
            "questions": [
                {
                    "skill": "Python",
                    "difficulty": "Medium",
                    "question": (
                        f"Explain Python architecture scenario {i} "
                        "and discuss its trade-offs."
                    ),
                }
                for i in range(1, 6)
            ]
        })


def test_generate_five_questions_once():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    SessionFactory = sessionmaker(
        bind=engine,
        expire_on_commit=False,
    )

    provider = FakeLLMProvider()

    with SessionFactory() as db:
        profile = Profile(
            name="Test User",
            role="Software Engineer",
            experience_years=5,
            target_company="Google",
        )

        profile.user_id = 1
        db.info["user_id"] = 1
        db.add(profile)
        db.flush()

        db.add(Skill(
            profile_id=profile.id,
            name="Python",
            level="Advanced",
            priority="High",
        ))

        db.commit()

        first = generate_daily_questions(db, provider)
        second = generate_daily_questions(db, provider)

        assert len(first) == 5
        assert len(second) == 5
        assert provider.calls == 1

        assert [q.id for q in first] == [
            q.id for q in second
        ]

        assert all(
            q.question_date == date.today()
            for q in first
        )

    engine.dispose()
