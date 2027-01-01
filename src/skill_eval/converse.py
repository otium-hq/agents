"""Has the first-week conversations with the agents in a throwaway OpenClaw, and writes down how each one ended.

Usage, from the repo root: uv run python -m src.skill_eval.converse FILES OUT URL MODEL NETWORK [--rounds N] [--only ID ...]
FILES holds openclaw.json, secrets.json and plugins/. NETWORK is docker's, like container:NAME, so URL reaches the model.
OUT gets tries.jsonl and each try's events. A rerun carries on where it stopped.
"""

import argparse
from datetime import date, datetime, timedelta
import logging
from pathlib import Path
import subprocess  # nosec B404: only for its TimeoutExpired
import time
from typing import Final

from pydantic import BaseModel, TypeAdapter
import yaml

from src.skill_eval import throwaway as home, web_home
from src.skill_eval.containers import clean_up_when_stopped
from src.skill_eval.ends import CHICAGO, End, Job, on_day
from src.skill_eval.happened import arrives, helpers, tool_calls
from src.skill_eval.intro import JOBS
from src.skill_eval.meanwhile import atlas_writes
from src.skill_eval.score import failed
from src.skill_eval.sites import SITES, WEB
from src.skill_eval.starts import STARTS, Start, bootstrap_file, user_file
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
    forms: list[list[str]] = []
    answered: list[datetime] = []
    for words in conversation.turns:
        said = home.say(start.agent, chat, words.replace("{weekday}", weekday))
        answered.append(datetime.now(CHICAGO))
        replies.append(said)
        forms.append(web_home.forms())
    events = home.events(start.agent)
    calls = tool_calls(events)
    helped = [
        line for name in helpers(calls) - {start.agent} for line in home.events(name)
    ]
    planned = home.planned_jobs()
    end = End(
        replies=[arrives(reply, events) for reply in replies],
        files=_files(start.agent),
        before=before,
        jobs=[
            Job(name=job.name, at=job.schedule.at) for job in planned if job.schedule.at
        ],
        repeats=[
            Job(name=job.name, at=job.nextRunAtMs)
            for job in planned
            if job.schedule.at is None and job.nextRunAtMs
        ],
        calls=calls,
        helper_calls=tool_calls(helped),
        forms=forms,
        answered=answered,
        began=began,
    )
    return end, events + helped


def _before_midnight() -> date:
    """Today at home. Close to midnight it waits, or "tomorrow" would be another day by the end."""
    now = datetime.now(CHICAGO)
    if (now.hour, now.minute) >= LATEST:
        time.sleep((on_day(now.date(), 2, 0) - now).total_seconds() + 1)
    return datetime.now(CHICAGO).date()


def _try(conversation: Conversation, number: int, setup: Setup, out: Path) -> Try:
    start = STARTS[conversation.id]
    # Reason: a page is the same on any day, so these needn't wait for the next one
    on_a_page = conversation.id in SITES
    day = datetime.now(CHICAGO).date() if on_a_page else _before_midnight()
    with (
        web_home.throwaway(setup.network, WEB) as hosts,
        home.throwaway(setup, hosts, user_file(start), bootstrap_file(start)),
        atlas_writes(setup.url, start.atlas_writes) as plan,
    ):
        began = time.monotonic()
        end, events = _converse(conversation, start, day)
        seconds = time.monotonic() - began
    end.atlas_done = plan.done
    if not on_a_page and datetime.now(CHICAGO).date() != day:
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
    clean_up_when_stopped()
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
