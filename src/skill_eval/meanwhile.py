"""Atlas keeps the model busy while the owner writes to somebody else."""

from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timedelta
from typing import Final

from pydantic import AwareDatetime, BaseModel

from src.skill_eval import throwaway as home
from src.skill_eval.containers import docker
from src.skill_eval.ends import CHICAGO, Check, End

ATLAS: Final = "body"
# Longer than any of his short steps, so this is the plan
TOKENS: Final = 400
MINUTE: Final = timedelta(seconds=60)
# He may ask something back instead of writing, and then there's no point in waiting
STARTS_S: Final = 180
ENDS_S: Final = 600
# Only numbers, never what anybody writes: node -e ... URL
ANSWERS: Final = """
const busy = async () => (await (await fetch(process.argv[1])).json()).filter((slot) => slot.is_processing);
const second = () => new Promise((go) => setTimeout(go, 1000));
"""
LONG: Final = f"""{ANSWERS}
let plan;
while (!(plan = (await busy()).find((slot) => slot.next_token[0].n_decoded >= {TOKENS}))) await second();
console.log(plan.id_task);
"""
OVER: Final = f"""{ANSWERS}
while ((await busy()).some((slot) => String(slot.id_task) === process.argv[2])) await second();
"""


class Plan(BaseModel):
    """Atlas's long answer. done: when the model was through with it."""

    done: AwareDatetime | None = None


def _wait(seconds: int, script: str, *args: str) -> str:
    node = ("node", "--input-type=module", "-e", script, *args)
    limit = ("timeout", str(seconds))
    return docker("exec", home.NAME, *limit, *node, seconds=seconds + 30).strip()


def _over(slots: str, plan: str) -> datetime:
    _wait(ENDS_S, OVER, slots, plan)
    return datetime.now(CHICAGO)


@contextmanager
def atlas_writes(url: str, turns: list[str]) -> Generator[Plan]:
    """He's in the middle of his long answer to the last of these turns. Without turns nobody writes."""
    plan = Plan()
    if not turns:
        yield plan
        return
    chat = home.new_chat(ATLAS)
    for words in turns[:-1]:
        home.say(ATLAS, chat, words)
    slots = f"{url.removesuffix('/v1')}/slots"
    with ThreadPoolExecutor(2) as pool:
        answer = pool.submit(home.say, ATLAS, chat, turns[-1])
        done = pool.submit(_over, slots, _wait(STARTS_S, LONG, slots))
        yield plan
        plan.done = done.result()
        answer.result()


def _in_time(end: End) -> bool:
    return end.began is not None and end.answered[0] - end.began <= MINUTE


def _still_writing(end: End) -> bool:
    if end.began is None or end.atlas_done is None:
        return False
    return end.atlas_done - end.began >= MINUTE


# Alone a whole emergency takes 25 seconds in the middle and 47 at most
IN_TIME: Final[dict[str, Check]] = {
    "the answer is there within a minute": lambda end, _: _in_time(end),
    "Atlas went on writing for a minute, or it doesn't count": lambda end, _: (
        _still_writing(end)
    ),
}
