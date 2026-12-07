"""Persistent fixed-window authentication limits; no raw identifiers stored."""
import hashlib
import time
from fastapi import HTTPException
from sqlalchemy import String, Integer, delete, select, text
from sqlalchemy.orm import Mapped, mapped_column, Session
from app.database.session import Base

class AuthLimit(Base):
    __tablename__ = "auth_limits"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    expires: Mapped[int] = mapped_column(Integer, index=True)
    count: Mapped[int] = mapped_column(Integer)

def reserve_attempt(bind, request, email, action):
    now = int(time.time())
    ip = request.client.host if request.client else "unknown"
    rules = [("ip", ip, 60, 10), ("account", email, 900, 5)] if action in ("login", "delete") else [("ip", ip, 3600, 3)]
    with Session(bind) as db:
        if bind.dialect.name == "sqlite":
            db.execute(text("BEGIN IMMEDIATE"))
        else:
            db.execute(text("SELECT pg_advisory_xact_lock(48172003)"))
        db.execute(delete(AuthLimit).where(AuthLimit.expires <= now))
        for kind, value, seconds, maximum in rules:
            end = (now // seconds + 1) * seconds
            key = hashlib.sha256(f"{action}:{kind}:{end}:{value}".encode()).hexdigest()
            row = db.get(AuthLimit, key)
            if row and row.count >= maximum:
                raise HTTPException(429, "Too many attempts. Try again later.", headers={"Retry-After": str(end-now)})
            if row:
                row.count += 1
            else:
                db.add(AuthLimit(key=key, expires=end, count=1))
        db.commit()
