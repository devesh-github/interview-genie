from sqlalchemy import select
from app.models.question import Question
from app.models.answer import Answer
from app.models.evaluation import Evaluation


def question_rows(db, profile_id, start, end):
    return db.execute(select(Question.id, Question.question_date, Question.skill,
        Answer.id.label("answer_id"), Evaluation.overall_score, Evaluation.rubric_version)
        .select_from(Question).outerjoin(Answer, Answer.question_id == Question.id)
        .outerjoin(Evaluation, Evaluation.answer_id == Answer.id)
        .where(Question.profile_id == profile_id, Question.question_date.between(start, end))
        .order_by(Question.id, Answer.id.desc())).mappings().all()


def activity_dates(db, profile_id):
    return {stamp.date() for stamp in db.scalars(select(Answer.created_at)
        .join(Question, Question.id == Answer.question_id)
        .where(Question.profile_id == profile_id))}
