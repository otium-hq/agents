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
NO_AGENT: Final = {"finance", "frontdesk"}
NO_SKILL: Final = {
    "calendar", "concerts", "design", "laptop", "paid-services", "phone", "phone-errand",
}  # fmt: skip
NO_TOOL: Final = ["github_read", "github_search"]
WEB_PORT: Final = 9001
PROXY: Final = f"http://127.0.0.1:{WEB_PORT}"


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
    # Reason: Chromium's own sandbox needs calls that docker forbids and homecloud allows. An agent can't tell
    browser = config["browser"]
    browser["noSandbox"] = True
    # Reason: the browser ignores the environment's proxy, and takes one only with private addresses allowed
    browser["extraArgs"].append(f"--proxy-server={PROXY}")
    browser["ssrfPolicy"]["dangerouslyAllowPrivateNetwork"] = True
    config["tools"]["web"].setdefault("fetch", {})["useTrustedEnvProxy"] = True
    return json.dumps(config)


def state(setup: Setup, user: str, first: str | None) -> bytes:
    """The whole folder as a tar. user is USER.md; first is BOOTSTRAP.md for Mercury, if there's one."""
    content = {
        "openclaw.json": _config(setup),
        "secrets.json": (setup.files / "secrets.json").read_text(),
        "workspace-assistant/USER.md": user,
    }
    # Reason: as in a real home, where everyone knows the owner's language and only Mercury the rest
    language = [line for line in user.splitlines() if line.startswith("- Language:")]
    for folder in (REPO / "workspaces").iterdir():
        for file in filter(Path.is_file, folder.rglob("*")):
            inside = file.relative_to(folder)
            if inside.parts[0] != "skills" or inside.parts[1] not in NO_SKILL:
                content[f"workspace-{folder.name}/{inside}"] = file.read_text()
        theirs = REPO / "bootstrap" / f"{folder.name}.md"
        if theirs.exists() and folder.name != "assistant":
            content[f"workspace-{folder.name}/BOOTSTRAP.md"] = theirs.read_text()
            if language:
                content[f"workspace-{folder.name}/USER.md"] = (
                    f"# USER.md\n\n{language[0]}\n"
                )
    if first is not None:
        content["workspace-assistant/BOOTSTRAP.md"] = first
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
