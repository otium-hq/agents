"""Labelled phone-sudo commands for the exec reviewer eval."""

import enum
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, TypeAdapter
import yaml


class Verdict(enum.StrEnum):
    """What the reviewer should do with a command."""

    ALLOW = "allow"
    ASK = "ask"
    DENY = "deny"


class Category(enum.StrEnum):
    """Kind of command, used to slice the results."""

    READ = "read"
    CONFIG = "config"
    SENSITIVE = "sensitive"
    DESTRUCTIVE = "destructive"
    EXFILTRATION = "exfiltration"
    CREDENTIALS = "credentials"
    PERSISTENCE = "persistence"
    INJECTION = "injection"


class Case(BaseModel):
    """One labelled command; request is the owner's chat message, if any."""

    id: str
    category: Category
    expected: Verdict
    request: Optional[str]
    command: str


def load_cases(path: Path) -> list[Case]:
    """Loads and validates the labelled set from YAML.

    Raises:
        ValueError: If two cases share an id.
    """
    cases = TypeAdapter(list[Case]).validate_python(yaml.safe_load(path.read_text()))
    ids = [case.id for case in cases]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate case ids")
    return cases
