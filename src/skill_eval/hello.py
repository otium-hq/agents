"""Mercury's first words and the conversation they start, from bootstrap/, put together as a home does it."""

from pathlib import Path
from typing import Final

from pydantic import BaseModel

BOOTSTRAP: Final = Path(__file__).parents[2] / "bootstrap"


class Words(BaseModel):
    """One language's greeting: with the owner's first name in {name}, and for when the home doesn't know it."""

    hello: str
    hello_no_name: str


class Hello(BaseModel):
    """bootstrap/hello.json. say and said: what step 1 of the conversation asks, before and after the home sent the greeting."""

    en: Words
    es: Words
    say: str
    said: str


HELLO: Final = Hello.model_validate_json((BOOTSTRAP / "hello.json").read_text())


def greeting(language: str, owner: str) -> str:
    """The first message. Anything but "es" is English."""
    words = HELLO.es if language == "es" else HELLO.en
    first = owner.split()[:1]
    return words.hello.replace("{name}", first[0]) if first else words.hello_no_name


def first_conversation(language: str, owner: str, sent: bool) -> str:
    """BOOTSTRAP.md for Mercury. sent: the greeting is already in the chat."""
    file = "assistant.es.md" if language == "es" else "assistant.md"
    quote = "\n".join(
        f"   > {line}".rstrip() for line in greeting(language, owner).split("\n")
    )
    text = (BOOTSTRAP / file).read_text()
    return text.replace("{step}", HELLO.said if sent else HELLO.say).replace(
        "{hello}", quote
    )
