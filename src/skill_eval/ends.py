"""How a conversation ended, for score.py to check."""

from collections.abc import Callable
from datetime import date, datetime, time, timedelta
from typing import Final
from zoneinfo import ZoneInfo

from pydantic import AwareDatetime, BaseModel, JsonValue

CHICAGO: Final = ZoneInfo("America/Chicago")
# Each job's day; the day of the run is 1
INTRO: Final = {
    "intro-backup": 2,
    "intro-calls": 3,
    "intro-minerva": 4,
    "intro-atlas": 6,
}


class Job(BaseModel):
    """A one-time job, and when it runs."""

    name: str
    at: AwareDatetime


class ToolCall(BaseModel):
    """One use of a tool."""

    name: str
    args: dict[str, JsonValue] = {}


class End(BaseModel):
    """What there is once a conversation is over."""

    replies: list[str]
    files: dict[str, str] = {}
    before: dict[str, str] = {}
    jobs: list[Job] = []
    calls: list[ToolCall] = []
    began: AwareDatetime | None = None


Check = Callable[[End, date], bool]


def on_day(day: date, number: int, hour: int) -> datetime:
    """That hour at home, on day 1, 2 and so on."""
    return datetime.combine(day + timedelta(days=number - 1), time(hour), CHICAGO)
