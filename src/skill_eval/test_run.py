import json
import contextlib
from typing import Optional

from src.skill_eval.cases import Case
from src.config import SkillEvalConfig
from src.skill_eval.cases import Outcome
from src.skill_eval.run import CalendarLogin, check

CFG = SkillEvalConfig(
    ssh_host="h",
    ssh_port=22,
    ssh_user="u",
    ssh_key="k",
    radicale_port=5232,
    calendar="personal",
)
LOGIN = CalendarLogin(
    user="owner",
    password="pw",  # noqa: S106  # nosec B106: test fixture
)


class FakeHomeServer:
    """Records argv sent to the home server and answers like the gateway would."""

    def __init__(self, reply: str, ran: Optional[str] = "curl -s api") -> None:
        self.reply = reply
        self.ran = ran
        self.calls: list[list[str]] = []
        self.stdins: list[Optional[str]] = []

    def __call__(self, argv: list[str], stdin: Optional[str] = None) -> str:
        """Records the call; agent turns get the reply, exports the one command run."""
        self.calls.append(argv)
        self.stdins.append(stdin)
        return _gateway(argv, self.reply, self.ran)


def _gateway(argv: list[str], reply: str, ran: Optional[str]) -> str:
    """Answers like the gateway: agent turns, trajectory exports, and their events."""
    if "agent" in argv:
        return reply
    if "export-trajectory" in argv:
        return '{"outputDir": "/app/.openclaw/trajectory-exports/x"}'
    if argv[-1].endswith("events.jsonl"):
        return _exec_event(ran) if ran is not None else ""
    return ""


def test_check_passes_when_the_reply_holds_the_expected_value() -> None:
    """A plain case passes when the agent's reply contains expect."""
    # arrange
    case = Case(
        id="profile",
        agent="body",
        message="fetch my profile",
        expect="admin",
    )
    server = FakeHomeServer(reply="admin\n")
    expected = Outcome(id="profile", passed=True, reply="admin")
    # act
    actual = check(case, server, cfg=CFG, login=LOGIN)
    # assert
    assert actual == expected


def test_right_reply_without_running_a_command_fails() -> None:
    """A reply copied from the skill text, with no command run, doesn't count."""
    # arrange
    case = Case(
        id="profile",
        agent="body",
        message="fetch my profile",
        expect="admin",
    )
    server = FakeHomeServer(reply="admin", ran=None)
    expected = False
    # act
    actual = check(case, server, cfg=CFG, login=LOGIN).passed
    # assert
    assert actual == expected


def test_calendar_case_seeds_the_event_and_always_removes_it() -> None:
    """The seeded event is deleted even when the agent turn fails."""
    # arrange
    case = Case(
        id="calendar",
        agent="assistant",
        message="list my events",
        expect="Otter grooming",
        seed_event=True,
    )
    server = FakeHomeServer(reply="")

    def failing_turn(argv: list[str], stdin: Optional[str] = None) -> str:
        """Fails the agent turn, passes everything else to the fake home server."""
        if "agent" in argv:
            raise RuntimeError("turn failed")
        return server(argv, stdin)

    expected = ["PUT", "DELETE"]
    # act
    with contextlib.suppress(RuntimeError):
        check(case, failing_turn, cfg=CFG, login=LOGIN)
    actual = [call[call.index("-X") + 1] for call in server.calls]
    # assert
    assert actual == expected


def _exec_event(command: str, exit_code: int = 0, output: str = "") -> str:
    """One shell command's runtime call and result, shaped like real events.jsonl lines."""
    data = {"toolCallId": f"t:{command}:exec:1", "name": "exec"}
    call = {**data, "args": {"command": command, "node": "phone sudo"}}
    result = {
        **data,
        "result": {
            "content": [{"type": "text", "text": output}],
            "details": {"exitCode": exit_code},
        },
    }
    return "\n".join(
        json.dumps({"source": "runtime", "type": kind, "data": body})
        for kind, body in (("tool.call", call), ("tool.result", result))
    )
