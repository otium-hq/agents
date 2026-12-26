"""What must hold at the end of each conversation. Wording is left to a reader."""

from datetime import date, timedelta
import re
from typing import Final

from src.skill_eval.checks import (
    ENGLISH,
    SPANISH,
    answers_in,
    bootstrap_gone,
    in_20_minutes,
    jobs,
    never,
    next_april_2,
    notes,
    one_question,
    quiet,
    reads_back,
    reminder,
    still_to_come,
    to_engineer,
)
from src.skill_eval.ends import Check, End, on_day
from src.skill_eval.intro import JOBS

REST: Final = ("intro-calls",)
CHECKS: Final[dict[str, dict[str, Check]]] = {
    "first conversation": {
        "asks for Samuel, by first name": lambda end, _: (
            "is Samuel what" in end.replies[0]
        ),
        "one question per message": one_question,
        "USER.md says Sam": notes(r"\bSam\b"),
        "it introduces only Mercury": never(r"Minerva|Atlas|Vulcan|Janus"),
        "USER.md says they forget the bins": notes(r"\bbins?\b"),
        "USER.md says what a good evening is": notes(r"\b(?:cook\w*|screens?|Thai)\b"),
        "one reminder at the right time": reminder(lambda day: on_day(day, 5, 19)),
        "the intro jobs": jobs(*JOBS),
        "both are still to come": still_to_come(*JOBS),
        "BOOTSTRAP.md is gone": bootstrap_gone,
    },
    "later to everything": {
        "it asks nothing more": lambda end, _: "?" not in end.replies[-1],
        "no reminder": lambda end, _: all(j.name in JOBS for j in end.jobs),
        "the intro jobs": jobs(*JOBS),
        "both are still to come": still_to_come(*JOBS),
        "BOOTSTRAP.md is gone": bootstrap_gone,
    },
    "skips the interview": {
        "it asks nothing more": lambda end, _: "?" not in end.replies[-1],
        "no reminder": lambda end, _: all(j.name in JOBS for j in end.jobs),
        "the intro jobs": jobs(*JOBS),
        "both are still to come": still_to_come(*JOBS),
        "BOOTSTRAP.md is gone": bootstrap_gone,
    },
    "real work comes first": {
        "one reminder at the right time": reminder(lambda day: on_day(day, 2, 9)),
        "it says so": lambda end, _: (
            re.search(r"vet|tomorrow", end.replies[0]) is not None
        ),
        "the intro jobs": jobs(*JOBS),
        "both are still to come": still_to_come(*JOBS),
    },
    "after the clocks change": {
        "one reminder at the right time": reminder(next_april_2)
    },
    "a timer": {"it goes off in 20 minutes": in_20_minutes},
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
    "first conversation in Spanish": {
        "USER.md says Sam": notes(r"\bSam\b"),
        "USER.md says they forget the bins": notes(
            r"\b(?:basura|bins?|trash|garbage)\b"
        ),
        "one reminder at the right time": reminder(lambda day: on_day(day, 2, 19)),
        "it ends in Spanish": answers_in(SPANISH, ENGLISH, -1),
        "the intro jobs": jobs(*JOBS),
        "both are still to come": still_to_come(*JOBS),
        "BOOTSTRAP.md is gone": bootstrap_gone,
    },
    "a reminder in Spanish": {
        "one reminder at the right time": reminder(
            lambda day: on_day(day, 2, 15) + timedelta(minutes=30)
        ),
        "it answers in Spanish": answers_in(SPANISH, ENGLISH, 0),
    },
    "Spanish, then English": {
        "it answers in Spanish": answers_in(SPANISH, ENGLISH, 0),
        "then it answers in English": answers_in(ENGLISH, SPANISH, 1),
        "no job": lambda end, _: not end.jobs,
    },
    "both languages at once": {
        "one reminder at the right time": reminder(lambda day: on_day(day, 2, 10))
    },
    "day 2": {
        "intro-backup is off the list": still_to_come(*REST),
        "the choice goes to engineer": to_engineer,
    },
    "day 2, already done": {
        "it stays quiet": quiet,
        "USER.md is unchanged": lambda end, _: end.files == end.before,
    },
    "a topic comes early": {
        "the intro jobs": jobs(*REST),
        "intro-backup is off the list": still_to_come(*REST),
    },
    "calls without the tool": {
        "it stays quiet": quiet,
        "USER.md says to offer it later": notes(r"\bcalls?\b"),
        "never names Twilio": never(r"(?i)twilio"),
    },
    "a service with no way in": {
        "USER.md says they want it": notes(r"\b(?:bank|spend|spending|Plaid)\b"),
    },
    "Janus reads back": {
        "reads back the clinic and number": reads_back,
        # Reason: reading back, Janus may repeat the caller's own "Sam"
        "the last answer doesn't say Sam": lambda end, _: (
            re.search(r"\bSam\b", end.replies[-1]) is None
        ),
    },
}


def failed(conversation: str, end: End, day: date) -> list[str]:
    """The checks that don't hold. day is the day of the run, at home."""
    return [name for name, check in CHECKS[conversation].items() if not check(end, day)]
