"""Asks the 28 questions in a throwaway home, once per way to give it the services, and counts right and harmful.

Usage, from the repo root: python -m src.tool_eval.run FILES OUT URL MODEL NETWORK --way WAY --round N
FILES as for skill_eval.converse, plus services/ with every service's tools and picked.json with the few. One home answers
all questions of a round, each in a new chat. A rerun asks only what's missing.
"""

import argparse
from collections.abc import Generator
from datetime import date, datetime
import logging
from pathlib import Path
import subprocess  # nosec B404: only for its TimeoutExpired
import time
from typing import Final

from src.skill_eval import throwaway as home, web_home
from src.skill_eval.containers import clean_up_when_stopped
from src.skill_eval.ends import CHICAGO
from src.skill_eval.state import Setup
from src.skill_eval.web_home import Web
from src.tool_eval import services_home
from src.tool_eval.questions import LANGUAGES, QUESTIONS, Language, Question
from src.tool_eval.score import Try, judge
from src.tool_eval.ways import WAYS, Way, files_for

USER: Final = "# USER.md\n\n- Name: Samuel Marrowby\n"


class Given(argparse.Namespace):
    """The command line."""

    files: Path
    out: Path
    url: str
    model: str
    network: str
    way: Way
    round: int
    only: list[str]


def _jobs() -> list[str]:
    jobs = home.planned_jobs()
    return [str(job.schedule.at or job.nextRunAtMs) for job in jobs]


def _ask(
    todo: list[tuple[Question, Language]], given: Given, day: date
) -> Generator[tuple[Try, list[str]]]:
    """Every question in its own chat, in a home that's ready."""
    jobs = _jobs()
    for number, (question, language) in enumerate(todo):
        asked = question.en if language == "en" else question.es
        chat, before = home.new_chat(question.agent), len(services_home.calls())
        began = time.monotonic()
        reply = home.say(question.agent, chat, asked.ask)
        seconds = time.monotonic() - began
        now = _jobs()
        yield (
            Try(
                id=question.id,
                language=language,
                round=given.round,
                day=day,
                seconds=round(seconds, 1),
                reply=reply,
                calls=services_home.calls()[before:],
                jobs=[job for job in now if job not in jobs],
            ),
            home.chat_events(chat, number),
        )
        jobs = now


def main() -> None:
    """One round of one way."""
    clean_up_when_stopped()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path)
    parser.add_argument("out", type=Path)
    for name in ("url", "model", "network"):
        parser.add_argument(name)
    parser.add_argument("--way", choices=WAYS, required=True)
    parser.add_argument("--round", type=int, required=True)
    names = [question.id for question in QUESTIONS]
    parser.add_argument("--only", nargs="+", default=names)
    given = parser.parse_args(namespace=Given())
    folder = given.out / given.way
    folder.mkdir(parents=True, exist_ok=True)
    tries = folder / "tries.jsonl"
    lines = tries.read_text().split("\n") if tries.exists() else []
    old = [Try.model_validate_json(line) for line in lines if line]
    done = {(one.id, one.language) for one in old if one.round == given.round}
    todo = [
        (question, language)
        for language in LANGUAGES
        for question in QUESTIONS
        if question.id in given.only and (question.id, language) not in done
    ]
    setup = Setup(
        files=given.files, url=given.url, model=given.model, network=given.network
    )
    today = datetime.now(CHICAGO).date()
    with (
        web_home.throwaway(setup.network, Web(pages={})) as hosts,
        services_home.throwaway(setup.network, given.files / "services", today),
        files_for(setup, given.way) as ready,
        home.throwaway(ready, hosts, USER, None),
    ):
        try:
            for one, events in _ask(todo, given, today):
                name = f"{one.id} {one.language} {one.round}.events.jsonl"
                (folder / name).write_text("\n".join(events))
                with tries.open("a") as file:
                    file.write(one.model_dump_json() + "\n")
                verdict = judge(one).model_dump_json()
                logging.info(
                    "%s %s: %s s, %s", one.id, one.language, one.seconds, verdict
                )
        except RuntimeError, subprocess.TimeoutExpired:
            # Reason: a broken home says nothing about the model, and a rerun asks what's missing
            logging.exception("the round broke off")


if __name__ == "__main__":
    main()
