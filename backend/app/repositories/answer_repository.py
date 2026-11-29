
from datetime import date
from hashlib import sha256

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.answer import Answer
from app.models.evaluation import Evaluation
from app.models.question import Question


def get_question(
    db: Session,
    question_id: int,
    profile_id: int,
) -> Question | None:
    return db.scalar(
        select(Question).where(
            Question.id == question_id,
            Question.profile_id == profile_id,
        )
    )


def get_answer(
    db: Session,
    answer_id: int,
    profile_id: int,
) -> Answer | None:
    return db.scalar(
        select(Answer)
        .join(
            Question,
            Answer.question_id == Question.id,
        )
        .where(
            Answer.id == answer_id,
            Question.profile_id == profile_id,
        )
    )


def get_answer_by_hash(
    db: Session,
    question_id: int,
    answer_hash: str,
) -> Answer | None:
    return db.scalar(
        select(Answer).where(
            Answer.question_id == question_id,
            Answer.answer_hash == answer_hash,
        )
    )


def get_or_create_answer(
    db: Session,
    question_id: int,
    answer_text: str,
) -> Answer:
    normalized = answer_text.strip()

    answer_hash = sha256(
        normalized.encode("utf-8")
    ).hexdigest()

    existing = get_answer_by_hash(
        db,
        question_id,
        answer_hash,
    )

    if existing is not None:
        return existing

    answer = Answer(
        question_id=question_id,
        answer_text=normalized,
        answer_hash=answer_hash,
    )

    db.add(answer)

    try:
        db.commit()

    except IntegrityError:
        db.rollback()

        existing = get_answer_by_hash(
            db,
            question_id,
            answer_hash,
        )

        if existing is not None:
            return existing

        raise

    db.refresh(answer)

    return answer


def list_answers(
    db: Session,
    question_id: int,
) -> list[Answer]:
    return list(
        db.scalars(
            select(Answer)
            .where(
                Answer.question_id == question_id
            )
            .order_by(
                Answer.created_at.desc(),
                Answer.id.desc(),
            )
        ).all()
    )


def get_evaluation(
    db: Session,
    answer_id: int,
) -> Evaluation | None:
    return db.scalar(
        select(Evaluation).where(
            Evaluation.answer_id == answer_id
        )
    )


def save_evaluation(
    db: Session,
    evaluation: Evaluation,
) -> Evaluation:
    answer_id = evaluation.answer_id

    db.add(evaluation)

    try:
        db.commit()

    except IntegrityError:
        db.rollback()

        existing = get_evaluation(
            db,
            answer_id,
        )

        if existing is not None:
            return existing

        raise

    db.refresh(evaluation)

    return evaluation


def get_daily_progress_rows(
    db: Session,
    profile_id: int,
    day: date,
):
    return db.execute(
        select(
            Question.id,
            Answer.id,
            Evaluation.overall_score,
        )
        .outerjoin(
            Answer,
            Answer.question_id == Question.id,
        )
        .outerjoin(
            Evaluation,
            Evaluation.answer_id == Answer.id,
        )
        .where(
            Question.profile_id == profile_id,
            Question.question_date == day,
        )
        .order_by(
            Question.id,
            Answer.id.desc(),
        )
    ).all()
