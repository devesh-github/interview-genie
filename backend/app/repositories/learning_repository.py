from datetime import date, timedelta
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from app.models.question import Question
from app.models.answer import Answer
from app.models.evaluation import Evaluation


def recent_evaluations(db: Session, profile_id: int, today: date):
    ranked = (
        select(Question.id.label("question_id"), Question.skill,
               Question.question_date, Evaluation.overall_score,
               Evaluation.technical_accuracy, Evaluation.depth,
               Evaluation.clarity, Evaluation.practical_application,
               func.row_number().over(partition_by=Question.id,
                   order_by=Answer.id.desc()).label("rank"))
        .join(Answer, Answer.question_id == Question.id)
        .join(Evaluation, Evaluation.answer_id == Answer.id)
        .where(Question.profile_id == profile_id,
               Question.question_date >= today - timedelta(days=89),
               Question.question_date <= today,
               Evaluation.rubric_version == "1.0")
        .subquery()
    )
    return db.execute(select(ranked).where(ranked.c.rank == 1)).mappings().all()
