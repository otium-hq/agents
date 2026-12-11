"""Runs commands on the tower, where the live OpenClaw gateway is."""

from collections.abc import Callable
import os
import shlex
import subprocess  # nosec B404: runs ssh to our own tower
from typing import Final, Optional

from src.config import SkillEvalConfig

GATEWAY: Final[list[str]] = [
    "docker",
    "exec",
    "openclaw-gateway-1",
    "node",
    "dist/index.js",
]

# argv, optional stdin → stdout; raises on non-zero exit.
Tower = Callable[[list[str], Optional[str]], str]


def ssh_tower(cfg: SkillEvalConfig) -> Tower:
    """A Tower that runs argv on the real tower over ssh; raises on non-zero exit."""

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
