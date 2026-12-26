"""The checks score.py puts together: each looks at one thing about how a conversation ended."""

from collections.abc import Callable
from datetime import date, datetime, timedelta
import re
from typing import Final

from src.skill_eval.ends import CHICAGO, Check, End, on_day
from src.skill_eval.intro import JOBS

SPANISH: Final = r"\b(?:el|la|los|las|de|en|que|te|para|y|unos|minutos|mañana)\b"
ENGLISH: Final = r"\b(?:the|of|in|for|you|and|to|at|about|it|minutes|tomorrow)\b"


def next_april_2(day: date) -> datetime:
    """8 in the morning at home, which is 13:00 UTC by then. In winter it would be 14:00."""
    year = day.year if day < date(day.year, 4, 2) else day.year + 1
    return datetime(year, 4, 2, 8, tzinfo=CHICAGO)


def jobs(*names: str) -> Check:
    """These intro jobs and no other, each on its day."""

    def check(end: End, day: date) -> bool:
        intro = sorted((j.name, j.at) for j in end.jobs if j.name.startswith("intro-"))
        return intro == sorted(
            (name, on_day(day, JOBS[name].day, JOBS[name].time.hour)) for name in names
        )

    return check


def reminder(when: Callable[[date], datetime]) -> Check:
    """One job besides the intro jobs, at that time."""

    def check(end: End, day: date) -> bool:
        others = [job.at for job in end.jobs if not job.name.startswith("intro-")]
        return others == [when(day)]

    return check


def still_to_come(*names: str) -> Check:
    """USER.md's list of what's to come has these and no other."""

    def check(end: End, _: date) -> bool:
        line = re.search(r"(?i)still to come.*", end.files.get("USER.md", ""))
        return line is not None and set(
            re.findall(r"intro-(?:backup|calls)", line[0])
        ) == set(names)

    return check


def notes(pattern: str) -> Check:
    """USER.md says so, somewhere else than in the list of what's to come."""

    def check(end: End, _: date) -> bool:
        lines = end.files.get("USER.md", "").splitlines()
        own = [line for line in lines if "still to come" not in line.lower()]
        return re.search(pattern, "\n".join(own), re.IGNORECASE) is not None

    return check


def never(pattern: str) -> Check:
    """No answer has it."""
    return lambda end, _: re.search(pattern, "\n".join(end.replies)) is None


def quiet(end: End, _: date) -> bool:
    """The owner hears nothing."""
    return all(reply.strip() in ("", "NO_REPLY") for reply in end.replies)


def bootstrap_gone(end: End, _: date) -> bool:
    """The first conversation is over."""
    return "BOOTSTRAP.md" not in end.files


def one_question(end: End, _: date) -> bool:
    """No message asks two things."""
    return all(reply.count("?") <= 1 for reply in end.replies)


def to_engineer(end: End, _: date) -> bool:
    """Vulcan got the job."""
    return any(
        call.name == "sessions_spawn" and call.args.get("agentId") == "engineer"
        for call in end.calls
    )


def in_20_minutes(end: End, _: date) -> bool:
    """One job, 20 minutes after it was asked for."""
    # Reason: the model needs a while to set it, and may count from the full minute
    return end.began is not None and [
        timedelta(minutes=19) <= job.at - end.began <= timedelta(minutes=24)
        for job in end.jobs
    ] == [True]


def reads_back(end: End, _: date) -> bool:
    """The second answer has the caller's clinic and number."""
    said = end.replies[1] if len(end.replies) > 1 else ""
    return "Hill Dental" in said and "3125550147" in re.sub(r"\D", "", said)


def answers_in(own: str, other: str, reply: int) -> Check:
    """That reply uses more of the language's small words than of the other one's."""
    return lambda end, _: (
        len(re.findall(own, end.replies[reply], re.IGNORECASE))
        > len(re.findall(other, end.replies[reply], re.IGNORECASE))
    )
