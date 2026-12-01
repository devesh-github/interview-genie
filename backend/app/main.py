from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.api.auth import router as auth_router, ORIGIN
from app.database.migrate import migrate
from app.database.session import Base, engine
from app.models import profile, question, answer, evaluation


@asynccontextmanager
async def lifespan(app: FastAPI):
    migrate()
    yield


app = FastAPI(
    title="InterviewGenie API",
    description="AI Interview Preparation Application",
    version="0.1.0",
    lifespan=lifespan,
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[ORIGIN],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type", "X-IG-CSRF"],
)


app.include_router(auth_router)
app.include_router(router)


@app.get("/health")
def health_check():
    return {"status": "ok"}
