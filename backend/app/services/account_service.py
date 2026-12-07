"""Transactional account removal; called under the exclusive API gate."""
import hashlib
from datetime import datetime, timezone, timedelta
from sqlalchemy import delete, select, text
from app.models.auth import User, LoginSession
from app.models.profile import Profile, Skill
from app.models.question import Question
from app.models.answer import Answer
from app.models.evaluation import Evaluation
from app.models.schedule import PracticeSchedule
from app.models.mock_interview import MockInterview
from app.services.security import AuthLimit


def recreation_key(email):
    return hashlib.sha256(('deleted-account:' + email).encode()).hexdigest()


def remove_account(db, user):
    uid = user.id
    profiles = select(Profile.id).where(Profile.user_id == uid)
    questions = select(Question.id).where(Question.profile_id.in_(profiles))
    answers = select(Answer.id).where(Answer.question_id.in_(questions))
    for model, predicate in [
        (Evaluation, Evaluation.answer_id.in_(answers)),
        (Answer, Answer.question_id.in_(questions)),
        (Question, Question.profile_id.in_(profiles)),
        (Skill, Skill.profile_id.in_(profiles)),
        (Profile, Profile.user_id == uid),
        (PracticeSchedule, PracticeSchedule.user_id == uid),
        (MockInterview, MockInterview.user_id == uid),
        (LoginSession, LoginSession.user_id == uid),
    ]:
        db.execute(delete(model).where(predicate))
    # Preserve global usage, without retaining the deleted account identifier.
    db.execute(text('UPDATE ai_usage SET user_id=0 WHERE user_id=:uid'), {'uid': uid})
    tomorrow = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
    db.merge(AuthLimit(key=recreation_key(user.email), expires=int(tomorrow.timestamp()), count=1))
    db.execute(delete(User).where(User.id == uid))
    db.commit()
