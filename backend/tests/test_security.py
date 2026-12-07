from types import SimpleNamespace
import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from app.database.session import Base
from app.services.security import reserve_attempt

@pytest.mark.parametrize("action,maximum", [("register",3),("login",5)])
def test_persistent_limit(tmp_path, monkeypatch, action, maximum):
    monkeypatch.setattr("app.services.security.time.time", lambda: 10000)
    url = f"sqlite:///{tmp_path / 'limits.db'}"
    engine = create_engine(url)
    Base.metadata.create_all(engine)
    request = SimpleNamespace(client=SimpleNamespace(host="192.0.2.1"))
    for _ in range(maximum):
        reserve_attempt(engine, request, "test@example.com", action)
    engine.dispose()
    engine = create_engine(url)
    with pytest.raises(HTTPException) as exc:
        reserve_attempt(engine, request, "test@example.com", action)
    assert exc.value.status_code == 429
    engine.dispose()
