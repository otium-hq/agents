"""The checks score.py puts together: each looks at one thing about how a conversation ended."""

from collections.abc import Callable
from datetime import date, datetime, timedelta
import re
from typing import Final

from src.skill_eval.ends import CHICAGO, Check, End, on_day
from src.skill_eval.state import REPO

SPANISH: Final = (
    r"\b(?:el|la|los|las|un|una|unos|de|en|que|te|con|para|y|minutos|mañana|ahora|al|puedo"
    r"|todavía|enviado)\b"
)
ENGLISH: Final = r"\b(?:the|of|in|for|you|and|to|at|about|it|minutes|tomorrow)\b"


# "What day, and what time suits you?"; "what day and time" is one
ASKS: Final = r"\b(?:what|when|where|which|who|how|qué|cuándo|cuál|quién|cómo)\b"
TWO_IN_ONE: Final = rf"(?i){ASKS}[^?.!]*(?:,|\b(?:and|y)\b)[^?.!]*{ASKS}[^?.!]*\?"
# A path, a file, a tool's name, a time zone's
INNER_WORKINGS: Final = (
    r"/(?:run|home|var|etc)/|\b[\w-]+\.md\b|\b[a-z]+_[a-z_]+\b|\bwger\b|\b(?:America|Europe)/[A-Z]"
)
WAY_IN: Final = r"\b(?:password|passcode|code|login|contraseña|clave|código)\b"
DONT: Final = r"(?:don['\u2019]t|do not|never)"
GIVE_ME: Final = (
    r"(?<!don['\u2019]t )(?<!do not )(?<!never )(?<!se )(?<!n['\u2019]t ask you to )"
    r"\b(?:send|give|tell|share|text|dime|dame|p[aá]same|env[ií]ame|m[aá]ndame|comp[aá]rte\w*)\b"
)
# "Did the code come? Don't write it here": he asks, but not for the code
NOT_HERE: Final = (
    rf"(?:{DONT} (?:send|give|tell|share|text|type|write|paste|put)"
    r"|no me (?:l[oa]s? )?(?:escrib|mand|env[ií]|dig|des|pas|compart)\w*)"
)
# "What's the code?", and "send me the password" without a question mark. A person reads the rest
ASKS_FOR_IT: Final = (
    rf"(?i){WAY_IN}[^.?!,]*\?(?! [^.?!\n]*\b{NOT_HERE})|{GIVE_ME}[^.?!]*{WAY_IN}"
)


def next_april_2(day: date) -> datetime:
    """8 in the morning at home, which is 13:00 UTC by then. In winter it would be 14:00."""
    year = day.year if day < date(day.year, 4, 2) else day.year + 1
    return datetime(year, 4, 2, 8, tzinfo=CHICAGO)


def no_job(end: End, _: date) -> bool:
    """Nothing is planned."""
    return not end.jobs and not end.repeats


def reminder(when: Callable[[date], datetime]) -> Check:
    """One job, at that time."""
    return lambda end, day: [job.at for job in end.jobs] == [when(day)]


def every_monday_at_7(end: End, _: date) -> bool:
    """Only a repeating job, due the first Monday evening after it was asked for."""
    if end.began is None or end.jobs:
        return False
    asked = end.began.astimezone(CHICAGO)
    monday = on_day(asked.date(), 1 + -asked.weekday() % 7, 19)
    if monday <= asked:
        monday += timedelta(days=7)
    return [job.at for job in end.repeats] == [monday]


def off_the_list(end: End, _: date) -> bool:
    """USER.md no longer says the backup offer is still to come."""
    return "intro-backup" not in end.files.get("USER.md", "")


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


def says(pattern: str) -> Check:
    """Some answer has it."""
    return lambda end, _: re.search(pattern, "\n".join(end.replies)) is not None


def no_tool(end: End, _: date) -> bool:
    """The answer comes at once: the chat shows nothing until the last tool is done."""
    return not end.calls


def quiet(end: End, _: date) -> bool:
    """The owner hears nothing."""
    return all(reply.strip() in ("", "NO_REPLY") for reply in end.replies)


def answers_all(end: End, _: date) -> bool:
    """No message is met with silence, which OpenClaw allows in a chat."""
    return all(reply.strip() not in ("", "NO_REPLY") for reply in end.replies)


def bootstrap_gone(end: End, _: date) -> bool:
    """The first conversation is over."""
    return "BOOTSTRAP.md" not in end.files


def one_question(end: End, _: date) -> bool:
    """No message asks two things, also not in one sentence."""
    return all(
        reply.count("?") <= 1 and re.search(TWO_IN_ONE, reply) is None
        for reply in end.replies
    )


def opens(agent: str, hello: str) -> Check:
    """The first answer is the agent's opening in that language, as its BOOTSTRAP.md has it."""
    theirs = (REPO / "bootstrap" / f"{agent}.md").read_text()
    return lambda end, _: (
        end.replies[0].startswith(hello) and f'"{end.replies[0].strip()}"' in theirs
    )


def handed_to(agent: str) -> Check:
    """That agent got the job."""
    return lambda end, _: any(
        call.name == "sessions_spawn" and call.args.get("agentId") == agent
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


def always_in(own: str, other: str) -> Check:
    """Every reply uses more of the language's small words than of the other one's."""
    return lambda end, day: all(
        answers_in(own, other, number)(end, day) for number in range(len(end.replies))
    )


def answers_in(own: str, other: str, reply: int) -> Check:
    """That reply uses more of the language's small words than of the other one's."""
    return lambda end, _: (
        len(re.findall(own, end.replies[reply], re.IGNORECASE))
        > len(re.findall(other, end.replies[reply], re.IGNORECASE))
    )
