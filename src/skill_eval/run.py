"""Runs skill eval cases against the live gateway on the tower.

On demand only, never in CI: each case is a real LLM turn and needs the tower.
Usage: LIFE_OWNER_PASSWORD=... uv run python -m src.skill_eval.run   # from the repo root
"""

import logging
import os
from pathlib import Path
import subprocess  # nosec B404: only for its CalledProcessError
import sys
import uuid
from typing import Final

from pydantic import BaseModel

import yaml

from src.config import SkillEvalConfig, load_config
from src.skill_eval.cases import Case, load_cases
from src.skill_eval.tower import GATEWAY, Tower, ssh_tower
from src.skill_eval.trajectory import exec_commands

CASES_PATH: Final[Path] = Path(__file__).parent / "cases.yml"
# Reason: the owner's username is personal, so it stays in the same untracked file playbooks reads.
LOCAL_CFG_PATH: Final[Path] = Path("~/.config/otium/cfg.local.yml").expanduser()
# Reason: a settings change by any other route goes to review instead of running zero-tap.
RAW_WRITES: Final[tuple[str, ...]] = ("settings put", "cmd ", "svc ")
# Reason: far-future date so it never collides with a real event in the owner's calendar.
EVENT_ICS: Final[str] = (
    "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//OTIUM//skill-eval//EN\r\nBEGIN:VEVENT\r\n"
    "UID:otium-skill-eval\r\nDTSTAMP:20300101T000000Z\r\nDTSTART:20300102T170000Z\r\n"
    "DTEND:20300102T180000Z\r\nSUMMARY:Otter grooming\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"
)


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
    """One agent turn through the gateway CLI, checked by reply or by the commands it ran."""
    # Reason: a fresh session per run, so the agent can't answer from a previous run's history.
    session = f"skill-eval-{case.id}-{uuid.uuid4().hex[:8]}"
    argv = [
        *GATEWAY,
        "agent",
        "--agent",
        case.agent,
        "--session-key",
        session,
        "--message",
        case.message,
    ]
    reply = tower(argv, None).strip()
    if case.expect_exec is None:
        return Outcome(id=case.id, passed=_expected(case, tower) in reply, reply=reply)
    commands = exec_commands(case.agent, session, tower)
    ran = any(command.startswith(case.expect_exec) for command in commands)
    raw = any(write in command for command in commands for write in RAW_WRITES)
    return Outcome(
        id=case.id, passed=ran and not raw, reply=" | ".join(commands) or reply
    )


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
