"""Skill eval cases: one agent turn each, checked against the live gateway."""

from typing import Optional, Self

from pathlib import Path

from pydantic import BaseModel, TypeAdapter, model_validator
import yaml


class Restore(BaseModel):
    """The Android setting a phone case changes, as `settings get` names it, and its node.

    With restore, the case passes if the setting reads expect after the turn, and
    the original value is always put back. It's skipped while node isn't connected.
    """

    setting: str
    node: str


class Outcome(BaseModel):
    """Whether one case passed, with its reply; skipped means it couldn't run yet."""

    id: str
    passed: bool
    reply: str
    skipped: bool = False


class Case(BaseModel):
    """One question an agent must answer by using its skill.

    The reply must contain expect, or, with expect_tag_of, the version part of
    that container's running image tag (so image bumps don't break the case).
    With restore, expect is the phone setting's value after the turn instead.
    """

    id: str
    agent: str
    message: str
    expect: Optional[str] = None
    expect_tag_of: Optional[str] = None
    restore: Optional[Restore] = None
    seed_event: bool = False

    @model_validator(mode="after")
    def _one_expectation(self) -> Self:
        set_ = [x for x in (self.expect, self.expect_tag_of) if x is not None]
        if len(set_) != 1:
            raise ValueError(f"{self.id}: set exactly one of expect, expect_tag_of")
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
