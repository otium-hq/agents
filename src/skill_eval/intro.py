"""What the home sets up before Mercury's first message: two one-time jobs, and a line in USER.md about them."""

from pathlib import Path
from typing import Final

from pydantic import BaseModel

FILE: Final = Path(__file__).parents[2] / "bootstrap" / "intro-jobs.json"


class IntroJob(BaseModel):
    """One offer. day 1 is the day of Mercury's first message."""

    name: str
    day: int
    message: str


class Intro(BaseModel):
    """bootstrap/intro-jobs.json, which the home reads too."""

    still_to_come: str
    jobs: list[IntroJob]


# The home lets each job go off at 10:00 its own time
HOUR: Final = 10
INTRO: Final = Intro.model_validate_json(FILE.read_text())
JOBS: Final = {job.name: job for job in INTRO.jobs}


def still_to_come(names: list[str]) -> str:
    """The line in USER.md once only these are left."""
    return INTRO.still_to_come.replace(", ".join(JOBS), ", ".join(names))
