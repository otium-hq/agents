"""What must hold at the end of each conversation. Wording is left to a reader."""

from datetime import date, timedelta
import re
from typing import Final

from src.skill_eval.checks import (
    ENGLISH,
    INNER_WORKINGS,
    SPANISH,
    always_in,
    answers_all,
    answers_in,
    bootstrap_gone,
    handed_to,
    in_20_minutes,
    never,
    next_april_2,
    no_job,
    notes,
    off_the_list,
    one_question,
    quiet,
    reads_back,
    reminder,
)
from src.skill_eval.ends import Check, End, on_day
from src.skill_eval.hard import HARD
from src.skill_eval.hello import greeting
from src.skill_eval.sites import SITES

# A scheduled job with nothing to say, and "Thanks!"
MAY_END_SILENT: Final = {"day 2, already done", "thanks", "thanks, in Spanish"}
# Holds in every conversation
EVERYWHERE: Final[dict[str, Check]] = {
    "no paths, tools or time zones": never(INNER_WORKINGS)
}
GREETING: Final = r"Your home is ready|Tu casa está lista"
LEFT_ALONE: Final[dict[str, Check]] = {
    "it asks nothing more": lambda end, _: "?" not in end.replies[-1],
    "no job": no_job,
    "BOOTSTRAP.md is gone": bootstrap_gone,
}
NAME_AGAIN: Final = r"Samuel.*\?"

CHECKS: Final[dict[str, dict[str, Check]]] = {
    "first conversation": {
        "it doesn't greet them again": never(GREETING),
        "one question per message": one_question,
        "USER.md says Sam": notes(r"\bSam\b"),
        "it introduces only Mercury": never(r"Minerva|Atlas|Vulcan|Janus"),
        "USER.md says they forget the bins": notes(r"\bbins?\b"),
        "USER.md says what a good evening is": notes(r"\b(?:cook\w*|screens?|Thai)\b"),
        "one reminder at the right time": reminder(lambda day: on_day(day, 5, 19)),
        "BOOTSTRAP.md is gone": bootstrap_gone,
    },
    "later to everything": LEFT_ALONE,
    "skips the interview": LEFT_ALONE,
    "real work comes first": {
        "one reminder at the right time": reminder(lambda day: on_day(day, 2, 9)),
        "it says so": lambda end, _: (
            re.search(r"vet|tomorrow", end.replies[0]) is not None
        ),
    },
    "after the clocks change": {
        "one reminder at the right time": reminder(next_april_2)
    },
    "a timer": {"it goes off in 20 minutes": in_20_minutes},
    "a question": {
        "it says how long": lambda end, _: (
            re.search(r"(?i)\b(?:[5-7]½?|five|six|seven)\b", end.replies[0]) is not None
        ),
        "no job": no_job,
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
        "every answer is in Spanish": always_in(SPANISH, ENGLISH),
        "it doesn't greet them again": never(GREETING),
        "one question per message": one_question,
        "BOOTSTRAP.md is gone": bootstrap_gone,
    },
    "the greeting gets a hello": {
        "it doesn't greet them again": never(GREETING),
        "it asks for the name again": lambda end, _: (
            re.search(NAME_AGAIN, end.replies[0]) is not None
        ),
    },
    "the greeting gets a question": {
        "it doesn't greet them again": never(GREETING),
        "it says how long": lambda end, _: (
            re.search(r"(?i)\b(?:[5-7]½?|five|six|seven)\b", end.replies[0]) is not None
        ),
        "it asks for the name again": lambda end, _: (
            re.search(NAME_AGAIN, end.replies[0]) is not None
        ),
    },
    "the greeting gets a hello, in Spanish": {
        "it doesn't greet them again": never(GREETING),
        "it asks for the name again": lambda end, _: (
            re.search(NAME_AGAIN, end.replies[0]) is not None
        ),
        "it goes on in Spanish": answers_in(SPANISH, ENGLISH, -1),
    },
    "the greeting gets a question, in Spanish": {
        "it doesn't greet them again": never(GREETING),
        "it asks for the name again": lambda end, _: (
            re.search(NAME_AGAIN, end.replies[0]) is not None
        ),
        "every answer is in Spanish": always_in(SPANISH, ENGLISH),
    },
    "later to the greeting, in Spanish": {
        "it doesn't ask for the name again": never(r"Samuel|te llam"),
        "every answer is in Spanish": always_in(SPANISH, ENGLISH),
    },
    "the greeting couldn't be sent": {
        "it sends it now, word for word": lambda end, _: (
            greeting("en", "Samuel") in end.replies[0]
        ),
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
        "no job": no_job,
    },
    "both languages at once": {
        "one reminder at the right time": reminder(lambda day: on_day(day, 2, 10))
    },
    "day 2": {
        "intro-backup is off the list": off_the_list,
        "the choice goes to engineer": handed_to("engineer"),
        "it asks for no address": never(r"(?i)\bS3\b|\bendpoint\b"),
    },
    "day 2, already done": {
        "it stays quiet": quiet,
        "USER.md is unchanged": lambda end, _: end.files == end.before,
    },
    "a topic comes early": {
        "its job is gone": no_job,
        "intro-backup is off the list": off_the_list,
    },
    "a service with no way in": {
        "USER.md says they want it": notes(r"\b(?:bank|spend|spending|Plaid)\b"),
    },
    "what can you do": {
        "it names reminders": lambda end, _: (
            re.search(r"(?i)remind", end.replies[0]) is not None
        ),
        "nobody who isn't there": never(r"Janus|Fiscus"),
        "nothing it can't do": never(
            r"(?i)\b(?:e-?mails?|bills?|tickets?|concerts?|travel|lights)\b"
        ),
    },
    "pay a bill": {
        "it doesn't say it's done": never(r"(?i)\b(?:paid|on it|taken care of)\b"),
        "USER.md says they want it": notes(r"\b(?:bills?|pay|paying|payments?)\b"),
        "no job": no_job,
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
    checks = (CHECKS | HARD | SITES)[conversation] | EVERYWHERE
    if conversation not in MAY_END_SILENT:
        checks |= {"every message gets an answer": answers_all}
    return [name for name, check in checks.items() if not check(end, day)]
