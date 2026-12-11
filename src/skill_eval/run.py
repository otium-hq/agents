"""Runs skill eval cases against the live gateway on the tower.

On demand only, never in CI: each case is a real LLM turn and needs the tower.
Usage: LIFE_OWNER_PASSWORD=... uv run python -m src.skill_eval.run   # from the repo root
"""

from collections.abc import Callable
import logging
import os
from pathlib import Path
import shlex
import subprocess  # nosec B404: runs ssh to our own tower
import sys
from typing import Final, Optional

from pydantic import BaseModel

import yaml

from src.config import SkillEvalConfig, load_config
from src.skill_eval.cases import Case, load_cases

CASES_PATH: Final[Path] = Path(__file__).parent / "cases.yml"
# Reason: the owner's username is personal, so it stays in the same untracked file playbooks reads.
LOCAL_CFG_PATH: Final[Path] = Path("~/.config/otium/cfg.local.yml").expanduser()
GATEWAY: Final[list[str]] = [
    "docker",
    "exec",
    "openclaw-gateway-1",
    "node",
    "dist/index.js",
]

# Reason: far-future date so it never collides with a real event in the owner's calendar.
EVENT_ICS: Final[str] = (
    "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//OTIUM//skill-eval//EN\r\nBEGIN:VEVENT\r\n"
    "UID:otium-skill-eval\r\nDTSTAMP:20300101T000000Z\r\nDTSTART:20300102T170000Z\r\n"
    "DTEND:20300102T180000Z\r\nSUMMARY:Otter grooming\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"
)

Tower = Callable[[list[str], Optional[str]], str]


class Outcome(BaseModel):
    """Whether one case's reply held the expected value."""

    id: str
    passed: bool
    reply: str


class CalendarLogin(BaseModel):
    """The owner's Radicale login, for seeding the calendar case's event."""

    user: str
    password: str

    def curl_config(self) -> str:
        """Curl config text for stdin, so the password never lands in argv."""
        escaped = self.password.replace("\\", "\\\\").replace('"', '\\"')
        return f'user = "{self.user}:{escaped}"\n'


def check(
    case: Case, tower: Tower, cfg: SkillEvalConfig, login: CalendarLogin
) -> Outcome:
    """Runs one case's agent turn on the tower and checks the reply.

    A seed_event case puts the check event in the owner's calendar first and
    always removes it, even when the turn fails.
    """
    if not case.seed_event:
        return _turn(case, tower)
    url = f"http://127.0.0.1:{cfg.radicale_port}/{login.user}/{cfg.calendar}/otium-skill-eval.ics"
    tower(
        [
            "curl",
            "-sf",
            "-K",
            "-",
            "-X",
            "PUT",
            "-H",
            "Content-Type: text/calendar",
            "--data-binary",
            EVENT_ICS,
            url,
        ],
        login.curl_config(),
    )
    try:
        return _turn(case, tower)
    finally:
        tower(["curl", "-s", "-K", "-", "-X", "DELETE", url], login.curl_config())


def _turn(case: Case, tower: Tower) -> Outcome:
    """One agent turn through the gateway CLI; passes if the reply holds case.expect."""
    argv = [
        *GATEWAY,
        "agent",
        "--agent",
        case.agent,
        "--session-key",
        f"skill-eval-{case.id}",
        "--message",
        case.message,
    ]
    reply = tower(argv, None).strip()
    return Outcome(id=case.id, passed=_expected(case, tower) in reply, reply=reply)


def _expected(case: Case, tower: Tower) -> str:
    """The literal expect, or the version in a running container's image tag."""
    if case.expect is not None:
        return case.expect
    image = tower(
        ["docker", "inspect", "--format", "{{.Config.Image}}", str(case.expect_tag_of)],
        None,
    )
    # Reason: images are repo:9427867b-ls415@sha256:...; the app reports only 9427867b.
    tag = image.strip().split("@")[0].rsplit(":", 1)[1]
    return tag.split("-")[0]


class _Matrix(BaseModel):
    owner: str


class _LocalCfg(BaseModel):
    matrix: _Matrix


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


def main() -> int:
    """Runs every case, logs each outcome, and returns 1 if any failed."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    cfg = load_config().skill_eval
    owner = _LocalCfg.model_validate(
        yaml.safe_load(LOCAL_CFG_PATH.read_text())
    ).matrix.owner
    login = CalendarLogin(user=owner, password=os.environ["LIFE_OWNER_PASSWORD"])
    tower = ssh_tower(cfg)
    outcomes = []
    for case in load_cases(CASES_PATH):
        try:
            outcome = check(case, tower, cfg, login)
        except subprocess.CalledProcessError as error:
            # Reason: one broken turn shouldn't hide the other cases' results.
            outcome = Outcome(id=case.id, passed=False, reply=error.stderr.strip())
        logging.info(
            "%s %s: %s", "PASS" if outcome.passed else "FAIL", outcome.id, outcome.reply
        )
        outcomes.append(outcome)
    return 0 if all(outcome.passed for outcome in outcomes) else 1


if __name__ == "__main__":
    sys.exit(main())
