"""Atlas keeps the model busy while the owner writes to somebody else."""

from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from typing import Final

from src.skill_eval import throwaway as home
from src.skill_eval.containers import docker

ATLAS: Final = "body"
BUSY_S: Final = 120


@contextmanager
def atlas_writes(url: str, turns: list[str]) -> Generator[None]:
    """He's in the middle of his answer to the last of these turns. Without turns nobody writes."""
    if not turns:
        yield
        return
    chat = home.new_chat(ATLAS)
    for words in turns[:-1]:
        home.say(ATLAS, chat, words)
    metrics = f"{url.removesuffix('/v1')}/metrics"
    # Reason: OpenClaw takes a few seconds to ask, and the owner mustn't get there first
    asked = f"until curl -sf {metrics} | grep -q '^llamacpp:requests_processing 1'; do sleep 1; done"
    with ThreadPoolExecutor(1) as pool:
        answer = pool.submit(home.say, ATLAS, chat, turns[-1])
        wait = ("timeout", str(BUSY_S), "sh", "-c", asked)
        docker("exec", home.NAME, *wait, seconds=BUSY_S + 30)
        yield
        answer.result()
