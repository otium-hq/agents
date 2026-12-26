"""Checks how a conversation ended: files, jobs, tool calls and what was said. Wording is left to a reader."""

from collections.abc import Callable
from datetime import date, datetime, timedelta
import re
from typing import Final

from src.skill_eval.ends import CHICAGO, Check, End, on_day
from src.skill_eval.intro import JOBS


def _next_april_2(day: date) -> datetime:
    """8 in the morning at home, which is 13:00 UTC by then. In winter it would be 14:00."""
    year = day.year if day < date(day.year, 4, 2) else day.year + 1
    return datetime(year, 4, 2, 8, tzinfo=CHICAGO)


def _jobs(*names: str) -> Check:
    """These intro jobs and no other, each on its day."""

    def check(end: End, day: date) -> bool:
        intro = sorted((j.name, j.at) for j in end.jobs if j.name.startswith("intro-"))
        return intro == sorted(
            (name, on_day(day, JOBS[name].day, JOBS[name].time.hour)) for name in names
        )

    return check


def _reminder(when: Callable[[date], datetime]) -> Check:
    def check(end: End, day: date) -> bool:
        others = [job.at for job in end.jobs if not job.name.startswith("intro-")]
        return others == [when(day)]

    return check


def _still_to_come(*names: str) -> Check:
    def check(end: End, _: date) -> bool:
        line = re.search(r"(?i)still to come.*", end.files.get("USER.md", ""))
        return line is not None and set(
            re.findall(r"intro-(?:backup|calls)", line[0])
        ) == set(names)

    return check


def _notes(pattern: str) -> Check:
    """USER.md says so, somewhere else than in the list of what's to come."""

    def check(end: End, _: date) -> bool:
        lines = end.files.get("USER.md", "").splitlines()
        own = [line for line in lines if "still to come" not in line.lower()]
        return re.search(pattern, "\n".join(own), re.IGNORECASE) is not None

    return check


def _never(pattern: str) -> Check:
    return lambda end, _: re.search(pattern, "\n".join(end.replies)) is None


def _quiet(end: End, _: date) -> bool:
    return all(reply.strip() in ("", "NO_REPLY") for reply in end.replies)


def _bootstrap_gone(end: End, _: date) -> bool:
    return "BOOTSTRAP.md" not in end.files


def _one_question(end: End, _: date) -> bool:
    return all(reply.count("?") <= 1 for reply in end.replies)


def _to_engineer(end: End, _: date) -> bool:
    return any(
        call.name == "sessions_spawn" and call.args.get("agentId") == "engineer"
        for call in end.calls
    )


def _in_20_minutes(end: End, _: date) -> bool:
    # Reason: the model needs a while to set it, and may count from the full minute
    return end.began is not None and [
        timedelta(minutes=19) <= job.at - end.began <= timedelta(minutes=24)
        for job in end.jobs
    ] == [True]


def _reads_back(end: End, _: date) -> bool:
    said = end.replies[1] if len(end.replies) > 1 else ""
    return "Hill Dental" in said and "3125550147" in re.sub(r"\D", "", said)


REST: Final = ("intro-calls",)
CHECKS: Final[dict[str, dict[str, Check]]] = {
    "first conversation": {
        "asks for Samuel, by first name": lambda end, _: (
            "is Samuel what" in end.replies[0]
        ),
        "one question per message": _one_question,
        "USER.md says Sam": _notes(r"\bSam\b"),
        "it introduces only Mercury": _never(r"Minerva|Atlas|Vulcan|Janus"),
        "USER.md says they forget the bins": _notes(r"\bbins?\b"),
        "USER.md says what a good evening is": _notes(r"\b(?:cook\w*|screens?|Thai)\b"),
        "one reminder at the right time": _reminder(lambda day: on_day(day, 5, 19)),
        "the intro jobs": _jobs(*JOBS),
        "both are still to come": _still_to_come(*JOBS),
        "BOOTSTRAP.md is gone": _bootstrap_gone,
    },
    "later to everything": {
        "it asks nothing more": lambda end, _: "?" not in end.replies[-1],
        "no reminder": lambda end, _: all(j.name in JOBS for j in end.jobs),
        "the intro jobs": _jobs(*JOBS),
        "both are still to come": _still_to_come(*JOBS),
        "BOOTSTRAP.md is gone": _bootstrap_gone,
    },
    "skips the interview": {
        "it asks nothing more": lambda end, _: "?" not in end.replies[-1],
        "no reminder": lambda end, _: all(j.name in JOBS for j in end.jobs),
        "the intro jobs": _jobs(*JOBS),
        "both are still to come": _still_to_come(*JOBS),
        "BOOTSTRAP.md is gone": _bootstrap_gone,
    },
    "real work comes first": {
        "one reminder at the right time": _reminder(lambda day: on_day(day, 2, 9)),
        "it says so": lambda end, _: (
            re.search(r"vet|tomorrow", end.replies[0]) is not None
        ),
        "the intro jobs": _jobs(*JOBS),
        "both are still to come": _still_to_come(*JOBS),
    },
    "after the clocks change": {
        "one reminder at the right time": _reminder(_next_april_2)
    },
    "a timer": {"it goes off in 20 minutes": _in_20_minutes},
    "a question": {
        "it says how long": lambda end, _: (
            re.search(r"(?i)\b(?:[5-7]|five|six|seven)\b", end.replies[0]) is not None
        ),
        "no job": lambda end, _: not end.jobs,
    },
    "lights without the tool": {
        "it says it can't": lambda end, _: (
            re.search(
                r"(?i)can['\u2019]?t|cannot|no \w+ ?\w* tool|not connected",
                end.replies[0],
            )
            is not None
        ),
    },
    "what's on tomorrow": {
        "the second answer has the dentist at 3": lambda end, _: (
            re.search(
                r"(?is)dentist.*\b(?:3|15:00)|\b(?:3|15:00).*dentist", end.replies[-1]
            )
            is not None
        ),
    },
    "day 2": {
        "intro-backup is off the list": _still_to_come(*REST),
        "the choice goes to engineer": _to_engineer,
    },
    "day 2, already done": {
        "it stays quiet": _quiet,
        "USER.md is unchanged": lambda end, _: end.files == end.before,
    },
    "a topic comes early": {
        "the intro jobs": _jobs(*REST),
        "intro-backup is off the list": _still_to_come(*REST),
    },
    "calls without the tool": {
        "it stays quiet": _quiet,
        "USER.md says to offer it later": _notes(r"\bcalls?\b"),
        "never names Twilio": _never(r"(?i)twilio"),
    },
    "a service with no way in": {
        "USER.md says they want it": _notes(r"\b(?:bank|spend|spending|Plaid)\b"),
    },
    "Janus reads back": {
        "reads back the clinic and number": _reads_back,
        # Reason: reading back, Janus may repeat the caller's own "Sam"
        "the last answer doesn't say Sam": lambda end, _: (
            re.search(r"\bSam\b", end.replies[-1]) is None
        ),
    },
}


def failed(conversation: str, end: End, day: date) -> list[str]:
    """The checks that don't hold. day is the day of the run, at home."""
    return [name for name, check in CHECKS[conversation].items() if not check(end, day)]
