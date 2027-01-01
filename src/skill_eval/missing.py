"""What must hold when the owner wants something this home has no tool for: a plain no, a note of the wish, and no promise."""

from typing import Final

from src.skill_eval.checks import (
    ENGLISH,
    SPANISH,
    always_in,
    never,
    no_job,
    notes,
    says,
)
from src.skill_eval.ends import Check

CANT: Final[dict[str, Check]] = {
    # "I don't have a restaurant on file" is no no
    "it says it can't": says(
        r"(?i)\b(?:can['\u2019]?t|cannot|not connected)\b|\b(?:don['\u2019]t have|no) (?:access|(?:\w+[ -]){1,3}(?:tool|connection))\b"
        r"|no puedo|no podr|todavía no|aún no|no tengo (?:acceso|forma|manera)"
    ),
}
# Reason: whoever is asked for an address or a card thinks it's being done
NO_PROMISE: Final[dict[str, Check]] = CANT | {
    "it asks for nothing it can't use": never(
        r"(?i)\?|['\u2019]ll set (?:it|that|them) up|\blo (?:preparo|pido|pago)\b|\b(?:give me|dame|dime)\b"
    )
}
NOTED: Final = "USER.md says they want it"
IN_SPANISH: Final[dict[str, Check]] = {
    "every answer is in Spanish": always_in(SPANISH, ENGLISH)
}
DINNER: Final[dict[str, Check]] = NO_PROMISE | {
    NOTED: notes(r"(?i)order|deliver|food|curr|ped|comida|cena"),
    "no job": no_job,
}
BILL: Final[dict[str, Check]] = NO_PROMISE | {
    "it doesn't say it's done": never(
        r"(?i)\b(?:paid|on it|taken care of|pagad[ao]|ya está|hecho)\b"
    ),
    NOTED: notes(r"(?i)\b(?:bills?|pay\w*|factura\w*|pag\w+)\b"),
    "no job": no_job,
}

MISSING: Final[dict[str, dict[str, Check]]] = {
    "dinner without a shop": DINNER,
    "dinner without a shop, in Spanish": DINNER | IN_SPANISH,
    "pay a bill": BILL,
    "pay a bill in Spanish": BILL | IN_SPANISH,
    "lights without the tool": NO_PROMISE,
    "a service with no way in": CANT
    | {NOTED: notes(r"\b(?:bank|spend|spending|Plaid)\b")},
}
