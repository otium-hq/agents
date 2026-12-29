"""Has the first-week conversations with the agents in a throwaway OpenClaw, and writes down how each one ended.

Usage, from the repo root: uv run python -m src.skill_eval.converse FILES OUT URL MODEL NETWORK [--rounds N] [--only ID ...]
FILES holds openclaw.json, secrets.json and plugins/. NETWORK is docker's, like container:NAME, so URL reaches the model.
OUT gets tries.jsonl and each try's events. A rerun carries on where it stopped.
"""

import argparse
from datetime import date, datetime, timedelta
import json
import logging
from pathlib import Path
import signal
import subprocess  # nosec B404: only for its TimeoutExpired
import sys
import time
from typing import Final

from pydantic import BaseModel, JsonValue, TypeAdapter
import yaml

from src.skill_eval import throwaway as home
from src.skill_eval.ends import CHICAGO, End, Job, ToolCall, on_day
from src.skill_eval.intro import JOBS
from src.skill_eval.score import failed
from src.skill_eval.starts import STARTS, Start, user_file
from src.skill_eval.state import Setup

CONVERSATIONS: Final = Path(__file__).with_name("conversations.yml")
# Hour and minute; no conversation starts later
LATEST: Final = (23, 45)
FILES: Final = ("USER.md", "MEMORY.md", "BOOTSTRAP.md")


class Conversation(BaseModel):
    """One entry of conversations.yml."""

    id: str
    turns: list[str]


class Try(BaseModel):
    """How one try went. The wording still needs a reader."""

    id: str
    number: int
    day: date
    seconds: float
    failed: list[str]
    end: End


class _Data(BaseModel):
    name: str = ""
    args: dict[str, JsonValue] = {}


class _Event(BaseModel):
    type: str
    source: str
    data: _Data


class Given(argparse.Namespace):
    """The command line."""

    files: Path
    out: Path
    url: str
    model: str
    network: str
    rounds: int
    only: list[str]


def _files(agent: str) -> dict[str, str]:
    found = {name: home.read_file(agent, name) for name in FILES}
    return {name: text for name, text in found.items() if text is not None}


def tool_calls(events: list[str]) -> list[ToolCall]:
    """The tools an agent used, in order."""
    # Reason: every call is in there twice, once as it ran and once in the transcript
    ran = [
        e
        for e in map(json.loads, events)
        if (e["type"], e["source"]) == ("tool.call", "runtime")
    ]
    data = [_Event.model_validate(event).data for event in ran]
    return [ToolCall(name=call.name, args=call.args) for call in data]


def _converse(
    conversation: Conversation, start: Start, day: date
) -> tuple[End, list[str]]:
    """The whole conversation, in a home that's ready, and how it ended."""
    before = _files(start.agent)
    chat = home.new_chat(start.agent)
    jobs = {
        name: home.add_job(
            name,
            JOBS[name].message,
            chat,
            on_day(day, JOBS[name].day, JOBS[name].time.hour),
        )
        for name in start.jobs
    }
    replies = [home.run_job(jobs[start.runs])] if start.runs is not None else []
    began = datetime.now(CHICAGO)
    weekday = f"{day + timedelta(days=4):%A}"
    replies += [
        home.say(start.agent, chat, words.replace("{weekday}", weekday))
        for words in conversation.turns
    ]
    events = home.events(start.agent)
    planned = home.one_time_jobs()
    end = End(
        replies=replies,
        files=_files(start.agent),
        before=before,
        jobs=[
            Job(name=job.name, at=job.schedule.at) for job in planned if job.schedule.at
        ],
        calls=tool_calls(events),
        began=began,
    )
    return end, events


def _before_midnight() -> date:
    """Today at home. Close to midnight it waits, or "tomorrow" would be another day by the end."""
    now = datetime.now(CHICAGO)
    if (now.hour, now.minute) >= LATEST:
        time.sleep((on_day(now.date(), 2, 0) - now).total_seconds() + 1)
    return datetime.now(CHICAGO).date()


def _try(conversation: Conversation, number: int, setup: Setup, out: Path) -> Try:
    start = STARTS[conversation.id]
    day = _before_midnight()
    with home.throwaway(setup, user_file(start), start.first_time):
        began = time.monotonic()
        end, events = _converse(conversation, start, day)
        seconds = time.monotonic() - began
    if datetime.now(CHICAGO).date() != day:
        raise RuntimeError("it went past midnight")
    (out / f"{conversation.id} {number}.events.jsonl").write_text("\n".join(events))
    wrong = failed(conversation.id, end, day)
    return Try(
        id=conversation.id,
        number=number,
        day=day,
        seconds=round(seconds),
        failed=wrong,
        end=end,
    )


def main() -> None:
    """Have every conversation that has a start here and isn't done yet."""
    # Reason: a stopped run still has to delete its container
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path)
    parser.add_argument("out", type=Path)
    for name in ("url", "model", "network"):
        parser.add_argument(name)
    parser.add_argument("--rounds", type=int, default=1)
    parser.add_argument("--only", nargs="+", default=list(STARTS))
    given = parser.parse_args(namespace=Given())
    given.out.mkdir(parents=True, exist_ok=True)
    tries = given.out / "tries.jsonl"
    lines = tries.read_text().split("\n") if tries.exists() else []
    done = {(t.id, t.number) for t in map(Try.model_validate_json, filter(None, lines))}
    setup = Setup(
        files=given.files, url=given.url, model=given.model, network=given.network
    )
    everything = TypeAdapter(list[Conversation]).validate_python(
        yaml.safe_load(CONVERSATIONS.read_text())
    )
    for number in range(1, given.rounds + 1):
        for conversation in everything:
            if conversation.id not in given.only or (conversation.id, number) in done:
                continue
            try:
                result = _try(conversation, number, setup, given.out)
            except RuntimeError, subprocess.TimeoutExpired:
                # Reason: one broken try says nothing about the model, and a rerun repeats only that one
                logging.exception("%s %s broke", conversation.id, number)
                continue
            with tries.open("a") as file:
                file.write(result.model_dump_json() + "\n")
            logging.info(
                "%s %s: %.0f s, failed: %s",
                *[result.id, number, result.seconds, result.failed],
            )


if __name__ == "__main__":
    main()
