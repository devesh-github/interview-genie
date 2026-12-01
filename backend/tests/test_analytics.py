from datetime import date, datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.database.session import Base
from app.models.profile import Profile
from app.models.question import Question
from app.models.answer import Answer
from app.models.evaluation import Evaluation
from app.services.analytics_service import build_dashboard, streaks


def test_streaks():
    today = date(2026, 1, 10)
    assert streaks({today-timedelta(days=1), today-timedelta(days=2)}, today) == (2,2)
    assert streaks({today-timedelta(days=3)}, today) == (0,1)
    assert streaks(set(), today) == (0,0)


def test_dashboard():
    engine = create_engine('sqlite://')
    Base.metadata.create_all(engine)
    today = date(2026,1,10)
    with Session(engine) as db:
        assert build_dashboard(db,1,today,7).average_score is None
        db.add_all([Profile(id=i,name='Test',role='Dev',experience_years=1,target_company='Test') for i in (1,2)])
        for i, profile, day in [(1,1,today),(2,1,today-timedelta(days=7)),(3,2,today),(4,1,today)]:
            db.add(Question(id=i,profile_id=profile,question_date=day,position=i,skill='Python',difficulty='Medium',question_text='Test question'))
        db.flush()
        for i,q,score in [(1,1,3),(2,1,8),(3,1,None),(4,2,5),(5,3,10)]:
            db.add(Answer(id=i,question_id=q,answer_text='Test',answer_hash=str(i),created_at=datetime(2026,1,10)))
            db.flush()
            if score is not None:
                db.add(Evaluation(answer_id=i,overall_score=score,technical_accuracy=score,depth=score,clarity=score,practical_application=score,strengths=[],improvements=['Improve'],model_answer='Test'))
        db.commit()
        result=build_dashboard(db,1,today,7)
        assert (result.generated,result.answered,result.evaluated)==(2,1,1)
        assert result.average_score==8 and result.score_change==3
        assert result.completion_rate==50 and result.readiness is None
        assert result.trend[-1].average_score==8 and result.trend[0].average_score is None
        assert result.skills[0].evaluated==1 and result.current_streak==1
