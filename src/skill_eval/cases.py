"""Skill eval cases: one agent turn each, checked against the live gateway."""

from typing import Optional, Self

from pathlib import Path

from pydantic import BaseModel, TypeAdapter, model_validator
import yaml


class Restore(BaseModel):
    """How a phone case reads a setting first and puts it back after.

    read prints the current value; value // divisor is what otium-settings takes for
    setting, and it must lie in [min, max] or the case refuses to start.
    """

    read: str
    setting: str
    divisor: int
    min: int
    max: int


class Outcome(BaseModel):
    """Whether one case passed, with the reply or the commands it ran."""

    id: str
    passed: bool
    reply: str


class Case(BaseModel):
    """One question an agent must answer by using its skill.

    The reply must contain expect, or, with expect_tag_of, the version part of
    that container's running image tag (so image bumps don't break the case).
    With expect_exec, the turn must have run that shell command and no raw
    settings write; the reply isn't checked.
    """

    id: str
    agent: str
    message: str
    expect: Optional[str] = None
    expect_tag_of: Optional[str] = None
    expect_exec: Optional[str] = None
    restore: Optional[Restore] = None
    seed_event: bool = False

    @model_validator(mode="after")
    def _one_expectation(self) -> Self:
        set_ = [
            x
            for x in (self.expect, self.expect_tag_of, self.expect_exec)
            if x is not None
        ]
        if len(set_) != 1:
            raise ValueError(
                f"{self.id}: set exactly one of expect, expect_tag_of, expect_exec"
            )
        return self


def load_cases(path: Path) -> list[Case]:
    """Loads and validates the cases from YAML.

    Raises:
        ValueError: If two cases share an id.
    """
    cases = TypeAdapter(list[Case]).validate_python(yaml.safe_load(path.read_text()))
    ids = [case.id for case in cases]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate case ids")
    return cases
