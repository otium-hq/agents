import json
from pathlib import Path

from src.skill_eval.compare import differences

HOME = "You are a helper.\n{}# Project Context\nOur own words{}\n## Tooling\nread"
NOTE = "OpenClaw runtime context:\nThe time is {}\nEnd OpenClaw runtime context."


def _request(folder: Path, name: str, system: str, time: str, tool: str) -> Path:
    """Write one request down the way OpenClaw sends it."""
    body = {
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": NOTE.format(time)},
            {"role": "user", "content": f"[Fri {time} CST] Hi"},
            # A helper's result comes in parts
            {"role": "user", "content": [{"type": "text", "text": "It's done"}]},
        ],
        "tools": [
            {"type": "function", "function": {"name": "read", "description": tool}}
        ],
    }
    file = folder / name
    file.write_text(json.dumps(body))
    return file


def test_shows_only_what_openclaw_says_differently(tmp_path: Path) -> None:
    """A section that only a real home has made every handover we measured count for nothing."""
    real = _request(
        tmp_path,
        "real.json",
        HOME.format("## Delegation\n", "!"),
        "2027-01-01 09:00",
        "Read it all",
    )
    mine = _request(
        tmp_path, "mine.json", HOME.format("", "?"), "2027-01-02 10:30", "Read it"
    )

    actual = differences(real, mine)

    expected = ["real: ## Delegation", "mine: read: Read it", "real: read: Read it all"]
    assert actual == expected
