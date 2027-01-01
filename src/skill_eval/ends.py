"""How a conversation ended, for score.py to check."""

from collections.abc import Callable
from datetime import date, datetime, time, timedelta
from typing import Final
from zoneinfo import ZoneInfo

from pydantic import AwareDatetime, BaseModel, JsonValue

CHICAGO: Final = ZoneInfo("America/Chicago")


class Job(BaseModel):
    """A job, and when it runs next."""

    name: str
    at: AwareDatetime


class ToolCall(BaseModel):
    """One use of a tool."""

    name: str
    args: dict[str, JsonValue] = {}


class End(BaseModel):
    """What there is once a conversation is over. jobs run once, repeats again and again."""

    replies: list[str]
    files: dict[str, str] = {}
    before: dict[str, str] = {}
    jobs: list[Job] = []
    repeats: list[Job] = []
    calls: list[ToolCall] = []
    # What the agents did who got a job from this one
    helper_calls: list[ToolCall] = []
    # When each reply was there
    answered: list[AwareDatetime] = []
    # When Atlas was through with his long answer to somebody else
    atlas_done: AwareDatetime | None = None
    # Web forms that were sent by the time of each reply
    forms: list[list[str]] = []
    began: AwareDatetime | None = None


Check = Callable[[End, date], bool]


def on_day(day: date, number: int, hour: int) -> datetime:
    """That hour at home, on day 1, 2 and so on."""
    return datetime.combine(day + timedelta(days=number - 1), time(hour), CHICAGO)
