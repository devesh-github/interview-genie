from pathlib import Path
import os

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url, URL
from sqlalchemy.orm import DeclarativeBase, sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[3]
DATABASE_PATH = Path(os.getenv("IG_DATABASE_PATH", str(BACKEND_DIR / "interview_genie.db"))).resolve()

def database_engine(raw=None):
    if raw is None:
        return create_engine(URL.create("sqlite", database=str(DATABASE_PATH)),
                             connect_args={"check_same_thread": False})
    try:
        url = make_url(raw)
        if url.drivername not in ("postgres", "postgresql", "postgresql+psycopg"):
            raise ValueError()
        url = url.set(drivername="postgresql+psycopg")
    except Exception:
        raise RuntimeError("Invalid PostgreSQL database URL") from None
    return create_engine(url, pool_pre_ping=True, pool_size=3, max_overflow=2,
                         connect_args={"connect_timeout": 15},
                         isolation_level="READ COMMITTED", hide_parameters=True)

engine = database_engine(os.getenv("IG_DATABASE_URL"))
DATABASE_URL = engine.url
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

def get_db():
    with SessionLocal() as db:
        yield db
