"""Runs commands on the home server, where the live OpenClaw gateway is."""

from collections.abc import Callable
import os
import shlex
import uuid
import subprocess  # nosec B404: runs ssh to our own home server
from typing import Final, Optional

from pydantic import BaseModel

from src.config import SkillEvalConfig

GATEWAY: Final[list[str]] = [
    "docker",
    "exec",
    "openclaw-gateway-1",
    "node",
    "dist/index.js",
]

# argv, optional stdin → stdout; raises on non-zero exit.
HomeServer = Callable[[list[str], Optional[str]], str]


def ssh_home_server(cfg: SkillEvalConfig) -> HomeServer:
    """A HomeServer that runs argv on the real home server over ssh; raises on non-zero exit."""

    def run(argv: list[str], stdin: Optional[str] = None) -> str:
        ssh = [
            "ssh",
            "-o",
            "BatchMode=yes",
            "-i",
            os.path.expanduser(cfg.ssh_key),
            "-p",
            str(cfg.ssh_port),
        ]
        return subprocess.run(  # noqa: S603  # nosec B603: fixed argv, remote args shell-quoted
            [*ssh, f"{cfg.ssh_user}@{cfg.ssh_host}", shlex.join(argv)],
            input=stdin,
            capture_output=True,
            text=True,
            check=True,
        ).stdout

    return run


class Turn(BaseModel):
    """One agent turn: the fresh session it ran in, and the agent's reply."""

    session: str
    reply: str


def agent_turn(server: HomeServer, agent: str, label: str, message: str) -> Turn:
    """Sends message to agent in a new session through the gateway CLI."""
    # Reason: a fresh session per run, so the agent can't answer from a previous run's history.
    session = f"skill-eval-{label}-{uuid.uuid4().hex[:8]}"
    argv = [
        *GATEWAY,
        "agent",
        "--agent",
        agent,
        "--session-key",
        session,
        "--message",
        message,
    ]
    return Turn(session=session, reply=server(argv, None).strip())
