from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.orm import Session
from app.api.auth import require_user
from app.database.session import get_db
from app.models.schedule import PracticeSchedule

router = APIRouter(prefix="/api", dependencies=[Depends(require_user)])

class ScheduleInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: bool = False
    practice_time: str = Field(default="18:00", pattern=r"^(?:[01][0-9]|2[0-3]):[0-5][0-9]$")
    timezone: str = Field(default="UTC", max_length=100)

    @field_validator("timezone")
    @classmethod
    def valid_zone(cls, value):
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError):
            raise ValueError("Use a valid IANA time zone")
        return value

def schedule_status(data, now=None):
    local = (now or datetime.now(timezone.utc)).astimezone(ZoneInfo(data.timezone))
    return {**data.model_dump(), "local_date": local.date().isoformat(),
            "due": data.enabled and local.strftime("%H:%M") >= data.practice_time}

@router.get("/schedule")
def get_schedule(db: Session = Depends(get_db)):
    row = db.get(PracticeSchedule, db.info["user_id"])
    data = ScheduleInput(enabled=row.enabled, practice_time=row.practice_time, timezone=row.timezone) if row else ScheduleInput()
    return schedule_status(data)

@router.put("/schedule")
def save_schedule(data: ScheduleInput, db: Session = Depends(get_db)):
    values = data.model_dump()
    dialect = db.get_bind().dialect.name
    if dialect == "sqlite":
        insert = sqlite_insert
    elif dialect == "postgresql":
        insert = postgres_insert
    else:
        raise RuntimeError("Unsupported schedule database")
    db.execute(insert(PracticeSchedule).values(user_id=db.info["user_id"], **values).on_conflict_do_update(index_elements=["user_id"], set_=values))
    db.commit()
    return schedule_status(data)
