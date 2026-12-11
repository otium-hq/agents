"""Reads which shell commands an agent session ran, from its trajectory export."""

import json

from src.skill_eval.tower import GATEWAY, Tower


def exec_commands(agent: str, session: str, tower: Tower) -> list[str]:
    """Shell commands the session ran, from its trajectory export; deletes the export after."""
    export = [
        *GATEWAY,
        "sessions",
        "export-trajectory",
        "--session-key",
        f"agent:{agent}:{session}",
        "--output",
        session,
        "--json",
    ]
    out_dir = json.loads(tower(export, None))["outputDir"]
    try:
        events = tower(
            ["docker", "exec", "openclaw-gateway-1", "cat", f"{out_dir}/events.jsonl"],
            None,
        )
    finally:
        tower(["docker", "exec", "openclaw-gateway-1", "rm", "-rf", out_dir], None)
    # Reason: in code mode the model's exec holds JS; each shell command it runs is its own
    # runtime tool.call with args.command (the transcript repeats them, so read runtime only).
    calls = [json.loads(line) for line in events.splitlines() if line.strip()]
    return [
        call["data"]["args"]["command"]
        for call in calls
        if call["source"] == "runtime"
        and call["type"] == "tool.call"
        and call["data"]["name"] == "exec"
        and "command" in call["data"]["args"]
    ]
