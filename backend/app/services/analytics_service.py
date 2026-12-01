from datetime import date, datetime, timezone, timedelta
from collections import defaultdict
from app.repositories import analytics_repository as repo
from app.schemas.analytics import Dashboard, DayStats, SkillStats
from app.services.profile_service import require_profile
from app.services.learning_service import normalize_skill


def mean(values):
    return round(sum(values) / len(values), 2) if values else None


def streaks(dates, today):
    dates = sorted(d for d in dates if d <= today)
    longest = run = 0
    previous = None
    for day in dates:
        run = run + 1 if previous and day - previous == timedelta(days=1) else 1
        longest = max(longest, run)
        previous = day
    return (run if previous and (today - previous).days <= 1 else 0), longest


def build_dashboard(db, profile_id, today, days):
    start = today - timedelta(days=days - 1)
    previous_start = start - timedelta(days=days)
    questions = {}
    for row in repo.question_rows(db, profile_id, previous_start, today):
        item = questions.setdefault(row['id'], dict(day=row['question_date'], skill=row['skill'], answered=False, score=None))
        item['answered'] |= row['answer_id'] is not None
        if item['score'] is None and row['rubric_version'] == '1.0':
            item['score'] = row['overall_score']
    current = [q for q in questions.values() if q['day'] >= start]
    previous = [q['score'] for q in questions.values() if q['day'] < start and q['score'] is not None]
    scores = [q['score'] for q in current if q['score'] is not None]
    average = mean(scores)
    prior = mean(previous)
    answered = sum(q['answered'] for q in current)
    trend = []
    groups = defaultdict(list)
    for q in current:
        if q['score'] is not None:
            groups[normalize_skill(q['skill'])].append(q)
    for offset in range(days):
        day = start + timedelta(days=offset)
        items = [q for q in current if q['day'] == day]
        values = [q['score'] for q in items if q['score'] is not None]
        trend.append(DayStats(day=day, generated=len(items), answered=sum(q['answered'] for q in items), evaluated=len(values), average_score=mean(values)))
    streak, longest = streaks(repo.activity_dates(db, profile_id), today)
    return Dashboard(days=days, generated=len(current), answered=answered, evaluated=len(scores), average_score=average,
        score_change=round(average-prior, 2) if average is not None and prior is not None else None,
        completion_rate=round(100*answered/len(current), 2) if current else 0,
        current_streak=streak, longest_streak=longest,
        readiness=round(average*10*min(len(scores)/20, 1), 1) if len(scores)>=5 else None,
        trend=trend, skills=[SkillStats(skill=items[0]['skill'].strip(), evaluated=len(items), average_score=mean([q['score'] for q in items])) for _,items in sorted(groups.items())])


def get_dashboard(db, days):
    return build_dashboard(db, require_profile(db).id, datetime.now(timezone.utc).date(), days)
