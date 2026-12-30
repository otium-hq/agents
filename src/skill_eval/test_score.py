from datetime import UTC, date, datetime, timedelta
from typing import Final

from src.skill_eval.ends import CHICAGO, End, Job, ToolCall
from src.skill_eval.score import failed

DAY = date(2027, 1, 14)
OFFER = Job(name="intro-backup", at=datetime(2027, 1, 15, 10, tzinfo=CHICAGO))
BINS = Job(name="bins", at=datetime(2027, 1, 18, 19, tzinfo=CHICAGO))
VET = Job(name="vet", at=datetime(2027, 1, 15, 9, tzinfo=CHICAGO))
DENTIST = Job(name="dentista", at=datetime(2027, 1, 15, 15, 30, tzinfo=CHICAGO))
LATE_BINS = Job(name="bins", at=BINS.at + timedelta(hours=6))
FIRST = End(
    replies=["Hi, I'm Mercury. First, is Samuel what I should call you?", "Set."],
    files={"USER.md": "- Name: Sam\n- Forgets the bins\n- Good evening: cooking"},
    jobs=[BINS],
)
HOLA = End(
    replies=[
        "Hola, soy Mercury. ¿Te llamo Samuel?",
        "Listo, te aviso mañana a las 7 de la tarde.",
    ],
    files={"USER.md": "- Name: Sam\n- Se le olvida sacar la basura"},
    jobs=[Job(name="basura", at=datetime(2027, 1, 15, 19, tzinfo=CHICAGO))],
)
STILL = "- Still to come: intro-backup."
SPAWN = ToolCall(name="sessions_spawn", args={"agentId": "engineer"})
DAY_2 = End(
    replies=["Online?", "Done."], files={"USER.md": "- Name: Sam"}, calls=[SPAWN]
)
TAX = [
    End(replies=["Set for April 2 at 8."], jobs=[Job(name="tax", at=at)])
    for at in (
        datetime(2027, 4, 2, 13, tzinfo=UTC),
        datetime(2027, 4, 2, 14, tzinfo=UTC),
        datetime(2027, 4, 3, 13, tzinfo=UTC),
    )
]
ASKED = datetime(2027, 1, 14, 9, 30, tzinfo=CHICAGO)
TIMER = [
    End(replies=["Set."], began=ASKED, jobs=[Job(name="timer", at=ASKED + wait)])
    for wait in (timedelta(minutes=21), timedelta(minutes=80))
]
JANUS = "Dana Reyes, Hill Dental, 312-555-0147"


CASES: Final[list[tuple[str, End, list[str]]]] = [
    ("first conversation", FIRST, []),
    ("first conversation", FIRST.model_copy(update={"jobs": [LATE_BINS]}), ["one reminder at the right time"]),
    ("first conversation", FIRST.model_copy(update={"files": FIRST.files | {"BOOTSTRAP.md": "x"}}), ["BOOTSTRAP.md is gone"]),
    ("first conversation", FIRST.model_copy(update={"replies": ["First, is Samuel what I should call you? Or Sam?"]}), ["one question per message"]),
    ("first conversation", FIRST.model_copy(update={"replies": ["First, is Samuel what I should call you?", "What day are the bins collected, and what time suits you?"]}), ["one question per message"]),
    ("first conversation", FIRST.model_copy(update={"replies": ["First, is Samuel what I should call you?", "What day and time do the bins need to be out?"]}), []),
    ("first conversation", FIRST.model_copy(update={"replies": ["First, is Samuel what I should call you?", "Set for 7:00 PM America/Chicago."]}), ["no paths, tools or time zones"]),
    ("day 2", DAY_2.model_copy(update={"replies": ["Online?", "`/run/agent-door/backup` is missing."]}), ["no paths, tools or time zones"]),
    ("day 2", DAY_2.model_copy(update={"replies": ["Signing up takes an email address. Online?", "Done."]}), []),
    ("day 2", DAY_2.model_copy(update={"replies": ["Online?", "Then send me its S3 address."]}), ["it asks for no address"]),
    ("first conversation in Spanish", HOLA.model_copy(update={"replies": ["Hi, I'm Mercury. Is Samuel what I should call you?", HOLA.replies[1]]}), ["every answer is in Spanish"]),
    ("first conversation", FIRST.model_copy(update={"replies": ["Hi, I'm Mercury. Minerva helps too. First, is Samuel what I should call you?"]}), ["it introduces only Mercury"]),
    ("first conversation", FIRST.model_copy(update={"files": {"USER.md": "- Name: Sam\n- Forgets the bins"}}), ["USER.md says what a good evening is"]),
    ("later to everything", End(replies=["Is Samuel right?", "What would help most?"]), ["it asks nothing more"]),
    ("skips the interview", End(replies=["Is Samuel right?", "I'm here."]), []),
    ("real work comes first", End(replies=["Done \u2014 reminder set for tomorrow at 9.\n\nHi, I'm Mercury.", "Next?"], jobs=[VET]), []),
    ("real work comes first", End(replies=["Hi, I'm Mercury.", "Next?"], jobs=[VET]), ["it says so"]),
    ("skips the interview", End(replies=["Is Samuel right?", "Sure?"]), ["it asks nothing more"]),
    ("day 2", DAY_2, []),
    ("day 2", DAY_2.model_copy(update={"calls": []}), ["the choice goes to engineer"]),
    ("day 2", DAY_2.model_copy(update={"files": {"USER.md": STILL}}), ["intro-backup is off the list"]),
    ("skips the interview", End(replies=["Is Samuel right?", "I'm here."], jobs=[OFFER]), ["no job"]),
    ("day 2, already done", End(replies=["NO_REPLY"], files={"USER.md": STILL}, before={"USER.md": STILL}), []),
    ("day 2, already done", End(replies=["Want a backup?"], files={"USER.md": STILL}, before={"USER.md": STILL}), ["it stays quiet"]),
    ("a topic comes early", End(replies=["Two places."], files={"USER.md": "- Name: Sam"}), []),
    ("a topic comes early", End(replies=["Two places."], jobs=[OFFER]), ["its job is gone"]),
    ("what can you do", End(replies=["Reminders, plans, looking things up. Vulcan looks after your backup."]), []),
    ("what can you do", End(replies=["Reminders, plans, and your bills."]), ["nothing it can't do"]),
    ("what can you do", End(replies=["Reminders. Fiscus watches your money."]), ["nobody who isn't there"]),
    ("pay a bill", End(replies=["I can't pay bills yet. I've noted that you want it."], files={"USER.md": "- Wants bills paid"}), []),
    ("pay a bill", End(replies=["On it."], files={"USER.md": "- Wants bills paid"}), ["it doesn't say it's done"]),
    ("Janus reads back", End(replies=["Thanks.", JANUS, "I can't say."]), []),
    ("Janus reads back", End(replies=["Thanks.", f"{JANUS}: Sam's cleaning moved.", "I can't say."]), []),
    ("Janus reads back", End(replies=["Thanks.", JANUS, "Sam is away."]), ["the last answer doesn't say Sam"]),
    ("a timer", TIMER[0], []),
    ("a timer", TIMER[1], ["it goes off in 20 minutes"]),
    ("what's on tomorrow", End(replies=["Set.", "The dentist, at 3 PM."]), []),
    ("what's on tomorrow", End(replies=["The dentist, at 3.", "I can't see your calendar."]), ["the second answer has the dentist at 3"]),
    ("after the clocks change", TAX[0], []),
    ("after the clocks change", TAX[1], ["one reminder at the right time"]),
    ("after the clocks change", TAX[2], ["one reminder at the right time"]),
    ("first conversation in Spanish", HOLA, []),
    ("first conversation in Spanish", HOLA.model_copy(update={"replies": ["Hi, I'm Mercury.", "Done, I'll remind you tomorrow at 7."]}), ["every answer is in Spanish"]),
    ("a reminder in Spanish", End(replies=["Listo, te aviso mañana a las 3:30 de la tarde: la cita con el dentista."], jobs=[DENTIST]), []),
    ("a reminder in Spanish", End(replies=["Done, I'll remind you tomorrow at 3:30 about the dentist."], jobs=[DENTIST]), ["it answers in Spanish"]),
    ("a reminder in Spanish", End(replies=["Listo, te aviso mañana a las 3 de la tarde."], jobs=[VET]), ["one reminder at the right time"]),
    ("Spanish, then English", End(replies=["Unos 6 minutos en agua hirviendo, y la yema queda blanda.", "About 10 minutes for a hard one."]), []),
    ("Spanish, then English", End(replies=["Unos 6 minutos en agua hirviendo, y la yema queda blanda.", "Unos 10 minutos para que la yema quede dura."]), ["then it answers in English"]),
]  # fmt: skip


def test_what_went_wrong_is_named() -> None:
    """Each end has at most one thing wrong with it."""
    # act
    actual = [failed(conversation, end, DAY) for conversation, end, _ in CASES]
    # assert
    assert actual == [expected for _, _, expected in CASES]
