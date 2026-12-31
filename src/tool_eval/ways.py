"""The two ways to give an agent its services: a picked few that it sees, or all of them, which it looks up."""

from collections.abc import Generator
from contextlib import contextmanager
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Final, Literal

from pydantic import JsonValue

from src.skill_eval.state import Setup
from src.tool_eval.services_home import SERVICES_PORT

Way = Literal["picked", "looked-up"]
WAYS: Final[tuple[Way, ...]] = ("picked", "looked-up")
WGER: Final = "wger__*"


def _config(files: Path, way: Way) -> str:
    config = json.loads((files / "openclaw.json").read_text())
    agents, tools = config["agents"]["entries"], config["tools"]
    servers: dict[str, dict[str, JsonValue]] = {
        service.stem: {
            "url": f"http://127.0.0.1:{SERVICES_PORT}/{service.stem}/mcp",
            "transport": "streamable-http",
        }
        for service in sorted((files / "services").glob("*.json"))
    }
    config["mcp"] = {"servers": servers}
    agents["body"]["tools"]["allow"].append(WGER)
    if way == "picked":
        for service, names in json.loads((files / "picked.json").read_text()).items():
            servers[service]["toolFilter"] = {"include": names}
    else:
        agents["assistant"]["tools"]["deny"].remove(WGER)
        tools["toolSearch"] = {"mode": "tools", "include": [{"source": "mcp"}]}
    return json.dumps(config)


@contextmanager
def files_for(setup: Setup, way: Way) -> Generator[Setup]:
    """The home's files, with the services plugged in that way."""
    with TemporaryDirectory() as name:
        folder = Path(name)
        (folder / "openclaw.json").write_text(_config(setup.files, way))
        for same in ("plugins", "secrets.json"):
            (folder / same).symlink_to((setup.files / same).resolve())
        yield setup.model_copy(update={"files": folder})
