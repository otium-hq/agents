"""OpenClaw's folder for a throwaway home, as homecloud's agent-folder.sh makes it in a real one."""

import io
import json
from pathlib import Path
import tarfile
import time
from typing import Final

from pydantic import BaseModel

STATE: Final = "home/node/.openclaw"
REPO: Final = Path(__file__).parents[2]
OUR_WORDS: Final = {"AGENTS.md", "SOUL.md", "SKILL.md"}
# Agents, skills and tools a home doesn't have yet, as homecloud's server/agents.nix says
NO_AGENT: Final = {"body", "finance", "frontdesk"}
NO_SKILL: Final = {
    "calendar", "concerts", "design", "laptop", "paid-services", "phone", "phone-errand", "wger",
}  # fmt: skip
NO_TOOL: Final = ["github_read", "github_search"]


class Shell(BaseModel):
    """What Vulcan is told about running commands, by where the home's model runs. homecloud puts it in the same way."""

    online: str
    inHome: str  # noqa: N815  # as homecloud calls it


SHELL: Final = Shell.model_validate_json(
    (REPO / "bootstrap" / "shell.json").read_text()
)


class Setup(BaseModel):
    """Where the config is, and how the container reaches the model."""

    files: Path
    url: str
    model: str
    network: str


def _config(setup: Setup) -> str:
    config = json.loads((setup.files / "openclaw.json").read_text())
    provider = config["models"]["providers"]["home"]
    provider["baseUrl"] = setup.url
    provider["models"][0] |= {"id": setup.model, "name": setup.model}
    agents = config["agents"]
    agents["defaults"]["model"]["primary"] = f"home/{setup.model}"
    agents["entries"]["assistant"]["tools"]["deny"] += NO_TOOL
    return json.dumps(config)


def state(setup: Setup, user: str, first_time: bool) -> bytes:
    """The whole folder as a tar. user is USER.md; first_time adds the text of Mercury's first conversation."""
    content = {
        "openclaw.json": _config(setup),
        "secrets.json": (setup.files / "secrets.json").read_text(),
        "workspace-assistant/USER.md": user,
    }
    for folder in (REPO / "workspaces").iterdir():
        for file in filter(Path.is_file, folder.rglob("*")):
            inside = file.relative_to(folder)
            if inside.parts[0] != "skills" or inside.parts[1] not in NO_SKILL:
                # Reason: a throwaway home always runs the local model
                text = file.read_text().replace("{shell}", SHELL.inHome)
                content[f"workspace-{folder.name}/{inside}"] = text
        first = REPO / "bootstrap" / f"{folder.name}.md"
        if first.exists() and (first_time or folder.name != "assistant"):
            content[f"workspace-{folder.name}/BOOTSTRAP.md"] = first.read_text()
    folders = {str(up) for name in content for up in Path(name).parents if up.name}
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as tar:
        for name in [*sorted(folders), *content]:
            data = content.get(name, "").encode()
            entry = tarfile.TarInfo(f"{STATE}/{name}")
            entry.size, entry.mtime = len(data), int(time.time())
            entry.type = tarfile.DIRTYPE if name in folders else tarfile.REGTYPE
            # Reason: our own words are read-only in a home; the rest is the image's user's
            ours = Path(name).name in OUR_WORDS
            entry.uid = entry.gid = 0 if ours else 1000
            entry.mode = 0o700 if name in folders else 0o644 if ours else 0o600
            tar.addfile(entry, io.BytesIO(data))
    return buffer.getvalue()
