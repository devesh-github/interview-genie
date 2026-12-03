from contextlib import asynccontextmanager
import os
from pathlib import Path
from fastapi.staticfiles import StaticFiles

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.api.schedule import router as schedule_router
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi import Request
from app.api.schedule import router as schedule_router
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi import Request
from app.api.auth import router as auth_router, ORIGIN
from app.database.migrate import migrate
from app.database.session import Base, engine
from app.models import profile, question, answer, evaluation


@asynccontextmanager
async def lifespan(app: FastAPI):
    if os.getenv("IG_PRODUCTION") == "1":
        if not ORIGIN.startswith("https://") or os.getenv("IG_SECURE_COOKIE") != "1" or os.getenv("IG_ENFORCE_QUOTA") != "1" or not os.getenv("IG_DATABASE_PATH"):
            raise RuntimeError("Production requires HTTPS origin, secure cookies, quota enforcement and persistent database path")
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
app.include_router(schedule_router)

@app.exception_handler(RequestValidationError)
async def safe_validation(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={"detail": [{"loc": list(e["loc"]), "msg": "Invalid input", "type": e["type"]} for e in exc.errors()]})
app.include_router(schedule_router)

@app.exception_handler(RequestValidationError)
async def safe_validation(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={"detail": [{"loc": list(e["loc"]), "msg": "Invalid input", "type": e["type"]} for e in exc.errors()]})


@app.get("/health")
def health_check():
    return {"status": "ok"}

# Mount last so API and health routes take precedence.
frontend = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if os.getenv("IG_SERVE_FRONTEND") == "1":
    app.mount("/", StaticFiles(directory=frontend, html=True), name="frontend")
