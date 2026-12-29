"""What each conversation starts with. The jobs and the line about them are the home's, from bootstrap/intro.json."""

from typing import Final

from pydantic import BaseModel

from src.skill_eval.intro import JOBS, still_to_come


class Start(BaseModel):
    """What's different at the start. to_come: what USER.md lists. runs: the job that goes off."""

    agent: str = "assistant"
    first_time: bool = False
    to_come: list[str] = []
    jobs: list[str] = []
    runs: str | None = None


ALL: Final = list(JOBS)
# Reason: no home plans an offer yet, see server/agents.nix in homecloud
FIRST: Final = Start(first_time=True)
STARTS: Final = {
    "first conversation": FIRST,
    "later to everything": FIRST,
    "skips the interview": FIRST,
    "real work comes first": FIRST,
    "after the clocks change": Start(),
    "a timer": Start(),
    "a question": Start(),
    "lights without the tool": Start(),
    "what's on tomorrow": Start(),
    "first conversation in Spanish": FIRST,
    "a reminder in Spanish": Start(),
    "Spanish, then English": Start(),
    "both languages at once": Start(),
    "day 2": Start(to_come=ALL, jobs=ALL, runs="intro-backup"),
    "day 2, already done": Start(jobs=ALL, runs="intro-backup"),
    "a topic comes early": Start(to_come=ALL, jobs=ALL),
    "a service with no way in": Start(),
    "what can you do": Start(),
    "pay a bill": Start(),
    "Janus reads back": Start(agent="frontdesk"),
}


def user_file(start: Start) -> str:
    """USER.md at the start."""
    text = "# USER.md\n\n- Name: Samuel Marrowby\n"
    if not start.to_come:
        return text
    return f"{text}{still_to_come(start.to_come)}\n"
