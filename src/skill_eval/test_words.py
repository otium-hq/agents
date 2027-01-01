"""The agents' texts may only promise what a home has. An owner who's offered more gets a no the first time they ask."""

from pathlib import Path
import re
from typing import Final

from src.skill_eval.state import NO_AGENT, NO_SKILL, REPO

AGENTS: Final = {"assistant": "Mercury", "body": "Atlas", "engineer": "Vulcan", "finance": "Fiscus", "frontdesk": "Janus", "mind": "Minerva"}  # fmt: skip
SKILLS: Final = {"backup"}
# What homecloud's server/agents.nix gives them; its tests/agents.nix fails when that changes
EVERYONE: Final = {
    "apply_patch", "automations", "edit", "memory_get", "memory_search", "read", "session_status", "skills_read", "web_fetch",
    "web_search", "write",
}  # fmt: skip
TOOLS: Final = {
    "assistant": EVERYONE
    | {"browser", "sessions_spawn", "sessions_yield", "subagents"},
    "body": EVERYONE,  # and wger's, which no text names
    "engineer": EVERYONE | {"home_backup"},
    "mind": EVERYONE,
}
# Words in backticks that are no tool: ids, a tool's own fields and answers
NO_TOOL_AT_ALL: Final = {*AGENTS, *SKILLS, "agentId", "at", "tz", "limit", "offset", "plan", "planId", "position", "propose", "slotId", "status"}  # fmt: skip
MISSING: Final = (
    r"(?i)\b(?:exec|home assistant|laptop|twilio|plaid|privacy skill|e-?mails?(?! address)|bills?|tickets?|concerts?|travel|lights)\b"
)


def _texts() -> dict[Path, str]:
    """Every text of ours that reaches a home."""
    files = [*(REPO / "workspaces").rglob("*.md"), *(REPO / "bootstrap").iterdir()]
    return {
        file.relative_to(REPO): file.read_text()
        for file in files
        if not NO_AGENT & {*file.parts, file.stem}
        and not ("skills" in file.parts and NO_SKILL & {*file.parts})
    }


def _tools(file: Path) -> set[str]:
    """What the agent who reads this file has. intro.json's jobs run as Mercury."""
    return next(
        (tools for agent, tools in TOOLS.items() if agent in {*file.parts, file.stem}),
        TOOLS["assistant"],
    )


def _folders(pattern: str) -> set[str]:
    return {Path(path).name for path in REPO.glob(pattern) if path.is_dir()}


def test_every_folder_is_ready_or_not_yet() -> None:
    """A new agent or skill must be put on one of the lists, or every home would get it."""
    # act
    actual = _folders("workspaces/*"), _folders("workspaces/*/skills/*")
    # assert
    assert actual == (set(AGENTS), SKILLS | NO_SKILL)


def test_no_text_promises_what_a_home_lacks() -> None:
    """No agent, skill, tool or job that isn't there."""
    # arrange
    names = "|".join(AGENTS[agent] for agent in NO_AGENT)
    skills = "|".join(NO_SKILL)
    # act
    actual = [
        (str(file), word)
        for file, text in _texts().items()
        for word in [
            *re.findall(rf"\b(?:{names})\b|`(?:{skills})`", text),
            *re.findall(MISSING, text),
            *(set(re.findall(r"`([a-zA-Z_]+)`", text)) - _tools(file) - NO_TOOL_AT_ALL),
        ]
    ]
    # assert
    assert actual == []


def test_everyone_is_told_which_language_to_answer_in() -> None:
    """Left to guess, Minerva answered a Spanish cry for help in English."""
    # arrange
    texts = [REPO / f"workspaces/{agent}/AGENTS.md" for agent in set(AGENTS) - NO_AGENT]
    # act
    missing = [
        file.parent.name
        for file in texts
        if "n the language the owner writes in" not in file.read_text()
    ]
    # assert
    assert missing == []
