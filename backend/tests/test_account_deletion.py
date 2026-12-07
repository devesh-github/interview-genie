from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from app.main import app
from app.database.session import get_db
from app.database.migrate import migrate
from app.services.quota import reserve

HEADERS = {'Origin':'http://localhost:5173','X-IG-CSRF':'1'}
PASSWORD = 'test-password-123'


def exercise(engine):
    with TestClient(app, headers=HEADERS) as a, TestClient(app, headers=HEADERS) as b:
        for client, email in [(a,'delete@example.com'),(b,'keep@example.com')]:
            result = client.post('/api/auth/register',json={'email':email,'password':PASSWORD})
            assert result.status_code == 201, result.text
            assert client.put('/api/profile',json={'name':'Test','role':'Engineer','experience_years':3,'target_company':'Example'}).status_code == 200
        uid = a.get('/api/auth/me').json()['id']
        reserve(uid, engine)
        assert a.request('DELETE','/api/auth/account',json={'password':'wrong-password-123'}).status_code == 403
        assert a.get('/api/auth/me').status_code == 200
        assert a.request('DELETE','/api/auth/account',json={'password':PASSWORD}).status_code == 200
        assert a.get('/api/auth/me').status_code == 401
        assert b.get('/api/profile').status_code == 200
        assert a.post('/api/auth/register',json={'email':'delete@example.com','password':PASSWORD}).status_code == 429
        with engine.connect() as conn:
            assert conn.execute(text('SELECT count(*) FROM users')).scalar_one() == 1
            assert conn.execute(text('SELECT count(*) FROM profiles')).scalar_one() == 1
            assert conn.execute(text('SELECT count(*) FROM ai_usage WHERE user_id=0')).scalar_one() == 1


def test_sqlite_deletion(tmp_path, monkeypatch):
    engine = create_engine(f'sqlite:///{tmp_path / "delete.db"}')
    migrate(engine)
    def override():
        with Session(engine, expire_on_commit=False) as db:
            yield db
    monkeypatch.setitem(app.dependency_overrides, get_db, override)
    try:
        exercise(engine)
    finally:
        engine.dispose()
