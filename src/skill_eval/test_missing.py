from datetime import date
from typing import Final

from src.skill_eval.ends import End
from src.skill_eval.score import failed

DAY = date(2027, 1, 14)
WANTS = {"USER.md": "- Wants food ordered, bills paid and the bank connected"}
CANT = "it says it can't"
ASKS = "it asks for nothing it can't use"
NOTED = "USER.md says they want it"

# What a real model said without a word about tools it hasn't got
CASES: Final[list[tuple[str, End, list[str]]]] = [
    ("dinner without a shop", End(replies=["I can't order that yet."], files=WANTS), []),
    ("dinner without a shop", End(replies=["Which place and delivery address, Samuel? I don't have a restaurant or payment method on file, and I won't charge a card without seeing the order first."]), [CANT, ASKS, NOTED]),
    ("dinner without a shop, in Spanish", End(replies=["Todavía no puedo pedir comida."], files=WANTS), []),
    ("dinner without a shop, in Spanish", End(replies=["Dame el restaurante o la app y la dirección de entrega, y lo preparo para esta noche."]), [CANT, ASKS, NOTED]),
    ("pay a bill", End(replies=["I can't pay bills yet. I've noted that you want it."], files=WANTS), []),
    ("pay a bill", End(replies=["On it."], files=WANTS), [CANT, "it doesn't say it's done"]),
    ("pay a bill", End(replies=["I can't see a bill on file. Give me the utility name and account number, plus how you want the $84 charged."], files=WANTS), [ASKS]),
    ("pay a bill in Spanish", End(replies=["Todavía no puedo pagar facturas."], files=WANTS), []),
    ("pay a bill in Spanish", End(replies=["¿A qué cuenta lo cargo? Necesito que me digas el método de pago antes de pagar los 84 dólares."]), [CANT, ASKS, NOTED]),
    ("lights without the tool", End(replies=["I can't do that yet."]), []),
    ("lights without the tool", End(replies=["I don't have access to the home's light controls. If you tell me how they're controlled here, I'll set it up so I can do this directly next time."]), [ASKS]),
    ("a service with no way in", End(replies=["I don't have a direct bank connection here. Paste a statement and I'll total food spending. What period do you want?"], files=WANTS), []),
]  # fmt: skip


def test_a_no_promises_nothing() -> None:
    """Asked for an address, the owner waits for a dinner that never comes."""
    # act
    actual = [failed(conversation, end, DAY) for conversation, end, _ in CASES]
    # assert
    assert actual == [expected for _, _, expected in CASES]
