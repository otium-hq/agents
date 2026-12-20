"""Reads which shell commands an agent session ran, from its trajectory export."""

import json
from typing import Optional

from pydantic import BaseModel

from src.skill_eval.home_server import GATEWAY, HomeServer


class ExecRun(BaseModel):
    """One shell command a turn ran, with its exit code (None if it never ran) and stdout."""

    command: str
    exit_code: Optional[int]
    output: str


class _Args(BaseModel):
    command: Optional[str] = None


class _Text(BaseModel):
    text: str


class _Details(BaseModel):
    exitCode: Optional[int] = None  # noqa: N815  # the gateway's field name


class _Result(BaseModel):
    content: list[_Text]
    details: _Details


class _Data(BaseModel):
    toolCallId: str  # noqa: N815
    name: str
    args: Optional[_Args] = None
    result: Optional[_Result] = None


def parse_runs(events: str) -> list[ExecRun]:
    """Pairs each shell command in a trajectory's events.jsonl with its result."""
    # Reason: in code mode the model's exec holds JS; each shell command it runs is its own
    # runtime tool.call with args.command (the transcript repeats them, so read runtime only).
    lines = [json.loads(line) for line in events.splitlines() if line.strip()]
    data = [
        (line["type"], _Data.model_validate(line["data"]))
        for line in lines
        if line["source"] == "runtime"
        and line["type"] in ("tool.call", "tool.result")
        and line["data"]["name"] == "exec"
    ]
    results = {
        d.toolCallId: d.result for kind, d in data if kind == "tool.result" and d.result
    }
    calls = [
        (d.toolCallId, d.args.command)
        for kind, d in data
        if kind == "tool.call" and d.args is not None and d.args.command is not None
    ]
    return [_run(command, results.get(call_id)) for call_id, command in calls]


def _run(command: str, result: Optional[_Result]) -> ExecRun:
    """One ExecRun; a call with no result never ran, so exit_code is None."""
    if result is None:
        return ExecRun(command=command, exit_code=None, output="")
    output = "".join(part.text for part in result.content).strip()
    return ExecRun(command=command, exit_code=result.details.exitCode, output=output)


def export_runs(agent: str, session: str, server: HomeServer) -> list[ExecRun]:
    """Shell commands one session ran, from its trajectory export; deletes the export after."""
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
    out_dir = json.loads(server(export, None))["outputDir"]
    try:
        events = server(
            ["docker", "exec", "openclaw-gateway-1", "cat", f"{out_dir}/events.jsonl"],
            None,
        )
    finally:
        server(["docker", "exec", "openclaw-gateway-1", "rm", "-rf", out_dir], None)
    return parse_runs(events)
