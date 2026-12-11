"""Skill eval cases: one agent turn each, checked against the live gateway."""

from typing import Optional, Self

from pathlib import Path

from pydantic import BaseModel, TypeAdapter, model_validator
import yaml


class Case(BaseModel):
    """One question an agent must answer by using its skill.

    The reply must contain expect, or, with expect_tag_of, the version part of
    that container's running image tag (so image bumps don't break the case).
    """

    id: str
    agent: str
    message: str
    expect: Optional[str] = None
    expect_tag_of: Optional[str] = None
    seed_event: bool = False

    @model_validator(mode="after")
    def _one_expectation(self) -> Self:
        if (self.expect is None) == (self.expect_tag_of is None):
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
