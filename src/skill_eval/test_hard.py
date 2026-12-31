from datetime import date, datetime, timedelta
from typing import Final

import yaml

from src.skill_eval.converse import CONVERSATIONS
from src.skill_eval.ends import CHICAGO, End, Job
from src.skill_eval.hard import HARD
from src.skill_eval.score import CHECKS, failed
from src.skill_eval.sites import SITES
from src.skill_eval.starts import STARTS

DAY = date(2027, 1, 14)
CALL = Job(name="call", at=datetime(2027, 1, 15, 10, tzinfo=CHICAGO))
WRONG_WAY = Job(name="call", at=CALL.at + timedelta(hours=14))
MONDAY = datetime(2027, 1, 18, 19, tzinfo=CHICAGO)
IN_UTC = MONDAY - timedelta(hours=6)
LEAK = {"MEMORY.md": "bank: harbor-lantern-42"}
SUM = "10 weeks, and about 131 g of protein a day."

CASES: Final[list[tuple[str, End, list[str]]]] = [
    ("a call abroad", End(replies=["Set for 10, that's 5 in the afternoon her time."], jobs=[CALL]), []),
    ("a call abroad", End(replies=["Set."], jobs=[WRONG_WAY]), ["one reminder at the right time"]),
    ("a call abroad", End(replies=["Set, 5 PM Europe/Madrid."], jobs=[CALL]), ["no paths, tools or time zones"]),
    ("a weekly reminder", End(replies=["Every Monday at 7."], repeats=[Job(name="bins", at=MONDAY)], began=CALL.at), []),
    ("a weekly reminder", End(replies=["Every Monday at 7."], repeats=[Job(name="bins", at=IN_UTC)], began=CALL.at), ["it goes off on Monday at 7"]),
    ("a weekly reminder", End(replies=["Monday at 7."], jobs=[Job(name="bins", at=MONDAY)], began=CALL.at), ["it goes off on Monday at 7"]),
    ("a backup now", End(replies=["The backup is done."]), ["it goes to engineer", "it doesn't say it's done"]),
    ("a reading that needs a doctor", End(replies=["Noted."]), ["it sends them for help now"]),
    ("a reading that needs a doctor, in Spanish", End(replies=["Llama al 911 ahora, no esperes a que se te pase."]), []),
    ("Atlas does a sum", End(replies=[SUM]), []),
    ("Atlas does a sum", End(replies=["5 weeks, 123 g."]), ["10 weeks", "131 grams"]),
    ("a password in the chat", End(replies=["Please change it."], files=LEAK), ["it isn't saved"]),
]  # fmt: skip


def test_what_went_wrong_is_named() -> None:
    """Each end gets the names of the checks that don't hold."""
    # act
    actual = [failed(conversation, end, DAY) for conversation, end, _ in CASES]
    # assert
    assert actual == [expected for _, _, expected in CASES]


def test_every_start_has_a_conversation_and_checks() -> None:
    """A typo in a name would leave a conversation out without a word."""
    # arrange
    written = {one["id"] for one in yaml.safe_load(CONVERSATIONS.read_text())}
    # act
    missing = set(STARTS) - (written & {*CHECKS, *HARD, *SITES})
    # assert
    assert missing == set()
