"""What OpenClaw tells an agent in a real home and not in a run, or the other way round.

python -m src.skill_eval.compare REAL.json MINE.json, each one recorded request. Run it with every new OpenClaw before the conversations.
"""

from difflib import ndiff
from pathlib import Path
import re
import sys
from typing import Final

from pydantic import BaseModel

NOTE: Final = "OpenClaw runtime context:"
# Differs in every request and means nothing: times, ids, the machine, the model
VARIES: Final = re.compile(
    r"\d{4}-\d\d-\d\d(?: \d\d:\d\d(?::\d\d)?)?|\b(?:host|session|model|default_model)=\S+|Linux \S+|\$[\w-]{20,}|room:![\w-]+"
)


class _Function(BaseModel):
    name: str
    description: str = ""
    parameters: dict[str, object] = {}


class _Tool(BaseModel):
    function: _Function


class _Part(BaseModel):
    text: str = ""


class _Message(BaseModel):
    role: str
    content: str | list[_Part] | None = None

    def words(self) -> str:
        """What it says, in one piece or in parts."""
        if isinstance(self.content, list):
            return "\n".join(part.text for part in self.content)
        return self.content or ""


class _Request(BaseModel):
    messages: list[_Message]
    tools: list[_Tool] = []


def _openclaws(request: _Request) -> list[str]:
    """Every line OpenClaw wrote itself. Our own files aren't in it, and not what the owner said."""
    system, *rest = [message.words() for message in request.messages]
    before, _, after = system.partition("# Project Context")
    _, _, after = after.partition("\n## Tooling")
    at = next(i for i, text in enumerate(rest) if text.startswith(NOTE))
    # Reason: the sender stands in a code block before the owner's words
    sender = rest[at + 1].rpartition("```")[0]
    tools = [
        f"{tool.function.name}: {line}"
        for tool in request.tools
        for line in [
            *tool.function.description.splitlines(),
            *map(str, tool.function.parameters.items()),
        ]
    ]
    text = "\n".join([before, after, rest[at], sender, *tools])
    return VARIES.sub("…", text).splitlines()


def differences(real: Path, mine: Path) -> list[str]:
    """Each line that only one of the two requests has, in order."""
    there, here = (
        _openclaws(_Request.model_validate_json(file.read_bytes()))
        for file in (real, mine)
    )
    who = {"- ": "mine: ", "+ ": "real: "}
    return [
        who[line[:2]] + line[2:]
        for line in ndiff(here, there)
        if line[:2] in who and line[2:].strip()
    ]


if __name__ == "__main__":
    sys.stdout.write("\n".join(differences(Path(sys.argv[1]), Path(sys.argv[2]))))
