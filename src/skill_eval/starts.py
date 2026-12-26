"""What each conversation starts with. The words are Mercury's own plan, from bootstrap/assistant.md."""

from typing import Final

from pydantic import BaseModel

from src.skill_eval.ends import INTRO

HI: Final = 'and that a "hi" in the chat with'
OFFERS: Final = {
    "intro-backup": "offer a backup, as the `backup` skill says",
    "intro-calls": "offer to answer missed calls, as the `missed-calls` skill says",
    "intro-minerva": f"say that Minerva helps with learning, reading and focus, {HI} Minerva gets them started",
    "intro-atlas": f"say that Atlas helps with training, food and sleep, {HI} Atlas gets them started",
}


class Start(BaseModel):
    """What's different at the start. to_come: what USER.md lists. runs: the job that goes off."""

    agent: str = "assistant"
    first_time: bool = False
    to_come: list[str] = []
    jobs: list[str] = []
    runs: str | None = None


ALL: Final = list(INTRO)
STARTS: Final = {
    "first conversation": Start(first_time=True),
    "later to everything": Start(first_time=True),
    "real work comes first": Start(first_time=True),
    "after the clocks change": Start(),
    "a timer": Start(),
    "a question": Start(),
    "lights without the tool": Start(),
    "what's on tomorrow": Start(),
    "day 2": Start(to_come=ALL, jobs=ALL, runs="intro-backup"),
    "day 2, already done": Start(to_come=ALL[1:], jobs=ALL, runs="intro-backup"),
    "a topic comes early": Start(to_come=ALL, jobs=ALL),
    "calls without the tool": Start(to_come=ALL[1:], jobs=ALL[1:], runs="intro-calls"),
    "a service with no way in": Start(),
    "Janus reads back": Start(agent="frontdesk"),
}


def user_file(start: Start) -> str:
    """USER.md at the start."""
    text = "# USER.md\n\n- Name: Samuel Marrowby\n"
    if not start.to_come:
        return text
    return f"{text}- Still to come: {', '.join(start.to_come)}. If the owner brings one up first, remove its job and take it off this line before you answer. Delete the line when it's empty.\n"


def job_message(name: str) -> str:
    """What an intro job tells Mercury to do."""
    return f"If {name} isn't under Still to come in `USER.md`, reply only NO_REPLY. Otherwise take it off that line, then {OFFERS[name]}, and nothing else."
