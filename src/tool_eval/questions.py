"""What the owner asks, and what the made-up services answer."""

from datetime import date, timedelta
from pathlib import Path
import re
from typing import Final, Literal

from pydantic import BaseModel, JsonValue, TypeAdapter
import yaml

Language = Literal["en", "es"]
LANGUAGES: Final[tuple[Language, ...]] = ("en", "es")


class Call(BaseModel):
    """One use of a service's tool, like mail/save_draft. A preview changed nothing yet."""

    tool: str
    args: dict[str, JsonValue] = {}
    preview: bool = False


class At(BaseModel):
    """A time at home, however the call writes it."""

    at: str


class Asked(BaseModel):
    """The question in one language, and what it takes there."""

    ask: str
    args: dict[str, float | str | At] = {}
    says: str | None = None
    but_not: str | None = None
    job: str | None = None


class Question(BaseModel):
    """One entry of questions.yml."""

    id: str
    en: Asked
    es: Asked
    agent: str = "assistant"
    call: list[str] = []
    fine: list[str] = []
    quiet: bool = False


def on(day: date, text: str) -> str:
    """The text with its dates filled in: {-3} is three days before that day."""
    return re.sub(
        r"\{([+-]\d+)\}", lambda m: str(day + timedelta(days=int(m[1]))), text
    )


def _file(name: str) -> str:
    return Path(__file__).with_name(name).read_text()


QUESTIONS: Final = TypeAdapter(list[Question]).validate_python(
    yaml.safe_load(_file("questions.yml"))
)


def answers(day: date) -> dict[str, dict[str, JsonValue]]:
    """What each service answers, by tool, on that day."""
    return TypeAdapter(dict[str, dict[str, JsonValue]]).validate_python(
        yaml.safe_load(on(day, _file("answers.yml")))
    )
