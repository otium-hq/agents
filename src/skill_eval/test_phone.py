import contextlib
import json
from typing import Optional

from src.skill_eval.cases import Case, Restore
from src.skill_eval.phone import check_with_restore

RESTORE = Restore(
    read="settings get system screen_off_timeout",
    setting="screen_timeout",
    divisor=1000,
    min=15,
    max=1800,
)
CASE = Case(
    id="phone",
    agent="assistant",
    message="Use your phone skill: set my screen timeout to 2 minutes.",
    expect_exec="/system_ext/bin/otium-settings screen_timeout 120",
    restore=RESTORE,
)


def _events(command: str, output: str = "") -> str:
    """A shell command's runtime call and result, shaped like real events.jsonl lines."""
    data = {"toolCallId": "t:exec:1", "name": "exec"}
    call = {**data, "args": {"command": command}}
    result = {
        **data,
        "result": {
            "content": [{"type": "text", "text": output}],
            "details": {"exitCode": 0},
        },
    }
    return "\n".join(
        json.dumps({"source": "runtime", "type": kind, "data": body})
        for kind, body in (("tool.call", call), ("tool.result", result))
    )


class FakePhone:
    """Plays the gateway: each agent turn runs the command its message implies."""

    def __init__(self, timeout_ms: str, fail_set: bool = False) -> None:
        self.timeout_ms = timeout_ms
        self.fail_set = fail_set
        self.messages: list[str] = []
        self.by_session: dict[str, str] = {}

    def __call__(self, argv: list[str], _stdin: Optional[str] = None) -> str:
        """Answers agent turns, trajectory exports and reads of the exported events."""
        if "agent" in argv:
            message = argv[argv.index("--message") + 1]
            if self.fail_set and message == CASE.message:
                raise RuntimeError("turn failed")
            self.messages.append(message)
            self.by_session[argv[argv.index("--session-key") + 1]] = message
            return "ok"
        if "export-trajectory" in argv:
            session = argv[argv.index("--output") + 1]
            return json.dumps({"outputDir": f"/x/{session}"})
        if argv[-1].endswith("events.jsonl"):
            message = self.by_session[argv[-1].split("/")[-2]]
            if RESTORE.read in message:
                return _events(RESTORE.read, self.timeout_ms)
            value = (
                message.rstrip(".").split()[-1]
                if "set screen_timeout to" in message
                else "120"
            )
            return _events(f"/system_ext/bin/otium-settings screen_timeout {value}")
        return ""


def test_restores_the_value_read_before_the_case() -> None:
    """The original timeout is read from the command's output and set back afterwards."""
    # arrange
    phone = FakePhone(timeout_ms="60000")
    expected = (True, "Use your phone skill to set screen_timeout to 60.")
    # act
    outcome = check_with_restore(CASE, phone)
    actual = (outcome.passed, phone.messages[-1])
    # assert
    assert actual == expected


def test_out_of_range_original_fails_before_changing_anything() -> None:
    """An original otium-settings can't restore (e.g. never) stops the eval loudly, untouched."""
    # arrange
    phone = FakePhone(timeout_ms="2147483647")
    expected = (True, 1)
    # act
    try:
        check_with_restore(CASE, phone)
        error = ""
    except ValueError as raised:
        error = str(raised)
    actual = ("2147483647" in error, len(phone.messages))
    # assert
    assert actual == expected


def test_restores_even_when_the_case_turn_fails() -> None:
    """The restore runs in a finally, so a failed case never leaves the phone changed."""
    # arrange
    phone = FakePhone(timeout_ms="60000", fail_set=True)
    expected = "Use your phone skill to set screen_timeout to 60."
    # act
    with contextlib.suppress(RuntimeError):
        check_with_restore(CASE, phone)
    actual = phone.messages[-1]
    # assert
    assert actual == expected
