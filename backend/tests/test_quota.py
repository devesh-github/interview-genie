import pytest
from sqlalchemy import create_engine, text
from fastapi import HTTPException
from app.services.quota import reserve

def test_limits(tmp_path, monkeypatch):
    db = create_engine(f"sqlite:///{tmp_path / 'quota.db'}")
    with db.begin() as conn:
        conn.execute(text("CREATE TABLE ai_usage (id INTEGER PRIMARY KEY, day TEXT, user_id INTEGER)"))
    monkeypatch.setenv("IG_AI_USER_DAILY", "1")
    monkeypatch.setenv("IG_AI_GLOBAL_DAILY", "2")
    reserve(1, db)
    with pytest.raises(HTTPException) as err:
        reserve(1, db)
    assert err.value.status_code == 429
    reserve(2, db)
    with pytest.raises(HTTPException) as err:
        reserve(3, db)
    assert err.value.status_code == 429
    db.dispose()
