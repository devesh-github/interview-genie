
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base


class Evaluation(Base):
    __tablename__ = "evaluations"

    __table_args__ = (
        CheckConstraint(
            "overall_score BETWEEN 0 AND 10",
            name="ck_evaluation_overall_score",
        ),
        CheckConstraint(
            "technical_accuracy BETWEEN 0 AND 10",
            name="ck_evaluation_accuracy",
        ),
        CheckConstraint(
            "depth BETWEEN 0 AND 10",
            name="ck_evaluation_depth",
        ),
        CheckConstraint(
            "clarity BETWEEN 0 AND 10",
            name="ck_evaluation_clarity",
        ),
        CheckConstraint(
            "practical_application BETWEEN 0 AND 10",
            name="ck_evaluation_practical",
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    answer_id: Mapped[int] = mapped_column(
        ForeignKey("answers.id"),
        unique=True,
        nullable=False,
    )

    overall_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    technical_accuracy: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    depth: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    clarity: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    practical_application: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    strengths: Mapped[list[str]] = mapped_column(
        JSON,
        nullable=False,
    )

    improvements: Mapped[list[str]] = mapped_column(
        JSON,
        nullable=False,
    )

    model_answer: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    rubric_version: Mapped[str] = mapped_column(
        String(20),
        default="1.0",
        nullable=False,
    )

    evaluated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

