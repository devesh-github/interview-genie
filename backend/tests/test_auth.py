from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from app.database.session import Base, get_db
from app.api.auth import router as auth_router
from app.api.routes import router
from app.models.profile import Profile

def test_isolation():
    engine = create_engine("sqlite://", connect_args={"check_same_thread":False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    app = FastAPI()
    app.include_router(auth_router); app.include_router(router)
    def db():
        with Session(engine) as session: yield session
    app.dependency_overrides[get_db] = db
    headers = {"Origin":"http://localhost:5173","X-IG-CSRF":"1"}
    a = TestClient(app, headers=headers); b = TestClient(app, headers=headers)
    assert a.get("/api/profile").status_code == 401
    for client,email in [(a,"a@example.com"),(b,"b@example.com")]:
        assert client.post("/api/auth/register",json={"email":email,"password":"long-test-password"}).status_code == 201
    data = {"name":"Private","role":"Engineer","experience_years":1,"target_company":"Test"}
    assert a.put("/api/profile",json=data).status_code == 200
    assert b.get("/api/profile").status_code == 404
    assert b.put("/api/profile",json={**data,"name":"Other"}).status_code == 200
    assert a.get("/api/profile").json()["name"] == "Private"
    skill = a.post("/api/skills",json={"name":"Python","level":"Advanced","priority":"High"}).json()
    assert b.delete(f"/api/skills/{skill['id']}").status_code == 404
    assert a.put("/api/profile",json=data,headers={"Origin":"https://evil.example"}).status_code == 403
    token = a.cookies.get("ig_session")
    assert a.post("/api/auth/logout").status_code == 200
    assert a.get("/api/profile",cookies={"ig_session":token}).status_code == 401
    engine.dispose()
