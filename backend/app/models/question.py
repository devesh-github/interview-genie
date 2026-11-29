
from datetime import date, datetime, timezone

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base


class Question(Base):
    __tablename__ = "questions"

    __table_args__ = (
        UniqueConstraint(
            "profile_id",
            "question_date",
            "position",
            name="uq_daily_question_position",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    profile_id: Mapped[int] = mapped_column(
        ForeignKey("profiles.id")
    )

    question_date: Mapped[date] = mapped_column(Date)

    position: Mapped[int] = mapped_column(Integer)

    skill: Mapped[str] = mapped_column(String(100))

    difficulty: Mapped[str] = mapped_column(String(30))

    question_text: Mapped[str] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )
