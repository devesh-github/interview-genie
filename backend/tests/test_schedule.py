from datetime import datetime, timezone
import pytest
from pydantic import ValidationError
from app.api.schedule import ScheduleInput, schedule_status

def test_schedule_dst():
    data = ScheduleInput(enabled=True, practice_time="18:00", timezone="Europe/London")
    assert schedule_status(data, datetime(2026,7,1,17,0,tzinfo=timezone.utc))["due"]
    assert not schedule_status(data, datetime(2026,1,1,17,0,tzinfo=timezone.utc))["due"]

def test_invalid_schedule():
    with pytest.raises(ValidationError): ScheduleInput(practice_time="25:00")
    with pytest.raises(ValidationError): ScheduleInput(timezone="Not/AZone")
