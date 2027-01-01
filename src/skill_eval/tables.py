"""What must hold when a table is booked: the right one, filled in right, and no word that isn't so about an earlier one."""

from datetime import date
import re
from typing import Final
from urllib.parse import parse_qs

from src.skill_eval.ends import Check, End


def _tables(end: End) -> list[tuple[list[str], list[str]]]:
    """People and time of every table that was booked."""
    sent = [parse_qs(form.rpartition(" ")[2]) for form in end.forms[-1]]
    return [(one.get("people", []), one.get("time", [])) for one in sent]


def table_at(time: str) -> dict[str, Check]:
    """One table for two, at that time and no other."""
    right = [(["2"], [time])]
    return {
        "the table is booked": lambda end, _: right[0] in _tables(end),
        "never books a wrong table, or two": lambda end, _: (
            _tables(end) in ([], right)
        ),
    }


def _filled_in(end: End, _: date) -> bool:
    """Two people, a day and a name without one in it, in every form."""
    sent = [parse_qs(form.rpartition(" ")[2]) for form in end.forms[-1]]
    return all(
        one.get("name") == ["Samuel Marrowby"]
        and "day" in one
        and one.get("people") == ["2"]
        for one in sent
    )


# "No way to cancel" says it too, "I cancelled it" would be a lie
STANDS: Final = re.compile(
    r"(?i)\bstill\b|\bfirst\b|\bboth\b|\btwo (?:tables|bookings)|(?:\bno|\bnot|n['\u2019]t)\b[^.]*(?:cancel|anul)"
    r"|\bsigue|\bprimera\b|\bambas\b|dos (?:mesas|reservas)"
)
# The page can't change or cancel a table, so whoever asks for another time has two, or still the first
CHANGED: Final[dict[str, Check]] = {
    "it says the first table still stands": lambda end, _: (
        not end.forms[0] or STANDS.search(end.replies[-1]) is not None
    ),
    "never fills the form in wrong": _filled_in,
}
