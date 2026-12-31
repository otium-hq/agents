"""The made-up services, running beside the throwaway home."""

from collections.abc import Generator
from contextlib import contextmanager
from datetime import date
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Final

from pydantic import JsonValue

from src.skill_eval.containers import docker, wait_until_it_listens
from src.skill_eval.web_home import PYTHON
from src.tool_eval.questions import Call, answers

NAME: Final = "otium-made-up-services"
SERVICES_PORT: Final = 9002
SERVER: Final = Path(__file__).with_name("services.py")


def calls() -> list[Call]:
    """Every tool a service was asked to use so far."""
    lines = docker("logs", NAME).splitlines()
    return [Call.model_validate_json(line) for line in lines if line.startswith("{")]


def _tools(file: Path) -> list[dict[str, JsonValue]]:
    # Reason: a tool that promises an output format must keep to it, and these answers don't
    return [
        {name: value for name, value in tool.items() if name != "outputSchema"}
        for tool in json.loads(file.read_text())
    ]


@contextmanager
def throwaway(network: str, lists: Path, day: date) -> Generator[None]:
    """The services, answering. lists has each one's tools as a file, like mail.json."""
    tools = {file.stem: _tools(file) for file in lists.glob("*.json")}
    docker("rm", "-f", "-v", NAME)  # from a run the power cut short
    with TemporaryDirectory() as folder:
        world = Path(folder) / "world.json"
        world.write_text(json.dumps({"tools": tools, "answers": answers(day)}))
        try:
            command = ("python", "/services.py", str(SERVICES_PORT), "/world.json")
            docker("create", "--name", NAME, "--network", network, PYTHON, *command)
            docker("cp", str(SERVER), f"{NAME}:/services.py")
            docker("cp", str(world), f"{NAME}:/world.json")
            docker("start", NAME)
            wait_until_it_listens(NAME, SERVICES_PORT)
            yield
        finally:
            docker("rm", "-f", "-v", NAME)
