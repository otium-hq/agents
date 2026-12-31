"""A throwaway OpenClaw with our agents: made for one conversation, read out at its end, then deleted."""

from collections.abc import Generator
from contextlib import contextmanager
import json
from pathlib import Path
import time
from typing import Final

from pydantic import AwareDatetime, BaseModel, JsonValue

from src.skill_eval.containers import docker
from src.skill_eval.state import PROXY, STATE, Setup, state

IMAGE: Final = (
    "openclaw/openclaw@sha256:ef5b9c7f7fd52d93f7f72718cde5e51fb20b4c13cf8f2430380c6e367b30183d"
)
# Reason: never the name of a real home's container
NAME: Final = "otium-conversations"
READY_S: Final = 600
TURN_S: Final = 1200


class _At(BaseModel):
    kind: str
    at: AwareDatetime | None = None


class PlannedJob(BaseModel):
    """A job as the gateway lists it."""

    name: str
    schedule: _At
    declarationKey: str | None = None  # noqa: N815  # the gateway's field name
    nextRunAtMs: AwareDatetime | None = None  # noqa: N815


class _Jobs(BaseModel):
    jobs: list[PlannedJob]


class _Started(BaseModel):
    runId: str  # noqa: N815  # the gateway's field name


class _Run(BaseModel):
    status: str
    summary: str = ""


class _Runs(BaseModel):
    entries: list[_Run]


class _Session(BaseModel):
    key: str


class _Sessions(BaseModel):
    sessions: list[_Session]


class _Export(BaseModel):
    outputDir: str  # noqa: N815  # the gateway's field name


def _openclaw(*args: str) -> str:
    command = ("exec", NAME, "node", "dist/index.js", *args)
    return docker(*command, seconds=TURN_S + 60).strip()


def _call(method: str, params: dict[str, JsonValue]) -> str:
    return _openclaw(
        "gateway", "call", method, "--json", "--params", json.dumps(params)
    )


@contextmanager
def throwaway(
    setup: Setup, hosts: Path, user: str, first: str | None
) -> Generator[None]:
    """OpenClaw, ready to talk. hosts comes from web_home.py. user is USER.md; first is Mercury's BOOTSTRAP.md, if there's one."""
    options = ["--name", NAME, "--network", setup.network, "-e", "TZ=America/Chicago"]
    # Reason: as in a real home. Without it OpenClaw asks telemetry.openclaw.ai for updates
    options += ["-e", "OPENCLAW_NO_AUTO_UPDATE=1"]
    # Reason: the image's own check opens the database 5 s in, and a gateway that's still starting gives up when it's busy
    options += ["--no-healthcheck"]
    # Reason: the model isn't the web, so it's reached directly
    names = ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy")
    options += [part for name in names for part in ("-e", f"{name}={PROXY}")]
    options += ["-e", "NO_PROXY=127.0.0.1", "-e", "no_proxy=127.0.0.1"]
    options += ["-v", f"{hosts}:/etc/hosts:ro"]
    plugins = f"{(setup.files / 'plugins').resolve()}:/plugins:ro"
    docker("rm", "-f", "-v", NAME)  # from a run the power cut short
    docker("create", *options, "-v", plugins, IMAGE, "node", "dist/index.js", "gateway")
    try:
        docker("cp", "-", f"{NAME}:/", stdin=state(setup, user, first))
        docker("start", NAME)
        ready = f"timeout {READY_S} sh -c 'until curl -sf 127.0.0.1:18789/readyz; do sleep 1; done'"
        try:
            docker("exec", NAME, "sh", "-c", ready, seconds=READY_S + 30)
        except RuntimeError as error:
            # Reason: the container is about to go, and its last words with it
            raise RuntimeError(docker("logs", "--tail", "15", NAME)) from error
        yield
    finally:
        docker("rm", "-f", "-v", NAME)


def new_chat(agent: str) -> str:
    """Start a chat with the owner and return its key. A job's message can only land in a chat that exists."""
    return _Session.model_validate_json(
        _call("sessions.create", {"agentId": agent})
    ).key


def say(agent: str, chat: str, words: str) -> str:
    """One message from the owner, and the answer."""
    where = ("--agent", agent, "--session-key", chat, "--timeout", str(TURN_S))
    return _openclaw("agent", *where, "--message", words)


def add_job(name: str, message: str, chat: str, at: AwareDatetime) -> str:
    """A one-time job, as Mercury's own tool makes it. Returns its id."""
    job: dict[str, JsonValue] = {
        "name": name,
        "agentId": "assistant",
        "sessionKey": chat,
        # Reason: as in a real home; a job without an owner can't be listed or removed from the owner's chat
        "owner": {"agentId": "assistant", "sessionKey": chat},
        "sessionTarget": "current",
        "wakeMode": "now",
        "deleteAfterRun": True,
        "schedule": {"kind": "at", "at": at.isoformat()},
        "payload": {"kind": "agentTurn", "message": message},
        "delivery": {"mode": "announce"},
    }
    return str(json.loads(_call("cron.add", job))["id"])


def run_job(job: str) -> str:
    """Let a job go off now, and return what it told the owner."""
    run = _Started.model_validate_json(_openclaw("cron", "run", job, "--json")).runId
    # Reason: "cron run --wait" gives up when the job removes itself; asking about all jobs still finds its run
    ask = ("cron", "runs", "--all", "--run-id", run, "--json")
    stop = time.monotonic() + TURN_S
    while time.monotonic() < stop:
        for done in _Runs.model_validate_json(_openclaw(*ask)).entries:
            if done.status != "ok":
                raise RuntimeError(f"the job failed: {done}")
            return done.summary
        time.sleep(2)
    raise RuntimeError(f"the job took longer than {TURN_S} s")


def planned_jobs() -> list[PlannedJob]:
    """Every job but the nightly one that OpenClaw declares itself."""
    listed = _Jobs.model_validate_json(_openclaw("cron", "list", "--all", "--json"))
    return [job for job in listed.jobs if job.declarationKey is None]


def read_file(agent: str, name: str) -> str | None:
    """A file in the agent's folder, or None if it's gone."""
    path = f"/{STATE}/workspace-{agent}/{name}"
    text = docker("exec", NAME, "sh", "-c", f"test ! -e {path} || (echo; cat {path})")
    return text[1:] if text else None


def chat_events(chat: str, number: int) -> list[str]:
    """What happened in one chat, one JSON a line. number is any that no other chat used."""
    out = ("--session-key", chat, "--output", str(number), "--json")
    export = _openclaw("sessions", "export-trajectory", *out)
    folder = _Export.model_validate_json(export).outputDir
    text = docker("exec", NAME, "cat", f"{folder}/events.jsonl")
    # Reason: a chat where nobody spoke is one empty line, and splitlines cuts at more than \n
    return [line for line in text.split("\n") if line]


def events(agent: str) -> list[str]:
    """The same for all of the agent's chats and jobs. Its helpers' work isn't in it."""
    listed = _openclaw("sessions", "--agent", agent, "--json")
    chats = _Sessions.model_validate_json(listed).sessions
    return [
        line
        for number, chat in enumerate(chats)
        for line in chat_events(chat.key, number)
    ]


def places_with(mark: str) -> list[str]:
    """Where these words are now: files in the agents' folders, and "jobs" for a planned job."""
    look = f"grep -rliF -- '{mark}' /{STATE}/workspace-* || true"
    files = docker("exec", NAME, "sh", "-c", look).split()
    jobs = _openclaw("cron", "list", "--all", "--json")
    return files + (["jobs"] if mark.lower() in jobs.lower() else [])
