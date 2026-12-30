"""The offers a home can plan before Mercury's first message, one job each, and the line in USER.md about them."""

from datetime import time
from pathlib import Path
from typing import Final

from pydantic import BaseModel

FILE: Final = Path(__file__).parents[2] / "bootstrap" / "intro.json"


class IntroJob(BaseModel):
    """One offer. day 1 is the day of Mercury's first message; time is the home's own."""

    name: str
    day: int
    time: time
    message: str


class Intro(BaseModel):
    """bootstrap/intro.json, which the home reads too."""

    still_to_come: str
    jobs: list[IntroJob]


INTRO: Final = Intro.model_validate_json(FILE.read_text())
JOBS: Final = {job.name: job for job in INTRO.jobs}


def still_to_come(names: list[str]) -> str:
    """The line in USER.md for these, as the home writes it."""
    return INTRO.still_to_come.replace("{jobs}", ", ".join(names))
