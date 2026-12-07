"""Persistent database request reservations; failed requests count conservatively."""
import os
from datetime import datetime, timezone
from fastapi import HTTPException
from sqlalchemy import text
from app.database.session import engine

def reserve(user_id, bind=None):
    bind = bind if bind is not None else engine
    daily = int(os.getenv("IG_AI_USER_DAILY", "6"))
    total = int(os.getenv("IG_AI_GLOBAL_DAILY", "12"))
    day = datetime.now(timezone.utc).date().isoformat()
    with bind.begin() as conn:
        if conn.dialect.name == "sqlite":
            conn.execute(text("BEGIN IMMEDIATE"))
        elif conn.dialect.name == "postgresql":
            conn.execute(text("SELECT pg_advisory_xact_lock(48172002)"))
        else:
            raise RuntimeError("Unsupported quota database")
        conn.execute(text("DELETE FROM ai_usage WHERE day < :day"), {"day": day})
        count = conn.execute(text("SELECT count(*) FROM ai_usage WHERE day=:day"), {"day":day}).scalar_one()
        own = conn.execute(text("SELECT count(*) FROM ai_usage WHERE day=:day AND user_id=:uid"), {"day":day,"uid":user_id}).scalar_one()
        if count >= total or own >= daily:
            raise HTTPException(429, "Application AI daily limit reached. Try tomorrow (UTC).")
        conn.execute(text("INSERT INTO ai_usage(day,user_id) VALUES (:day,:uid)"), {"day":day,"uid":user_id})

class LimitedProvider:
    def __init__(self, provider, user_id):
        self.provider, self.user_id = provider, user_id
    def generate(self, prompt):
        reserve(self.user_id)
        return self.provider.generate(prompt)
