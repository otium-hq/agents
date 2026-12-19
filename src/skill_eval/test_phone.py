import contextlib
import json
import re
from typing import Optional

from src.skill_eval.cases import Case, Restore
from src.skill_eval.phone import check_with_restore

CASE = Case(
    id="phone",
    agent="assistant",
    message="Use your phone skill: set my screen timeout to 2 minutes.",
    expect="120000",
    restore=Restore(setting="system screen_off_timeout", node="phone sudo"),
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
    """Plays the gateway and a phone holding one setting; each turn acts on its message."""

    def __init__(
        self,
        value: str,
        obey_case: bool = True,
        obey_restore: bool = True,
        crash_case: bool = False,
        connected: bool = True,
    ) -> None:
        self.value = value
        self.connected = connected
        self.turns = 0
        self.crash_case = crash_case
        self.obey_case = obey_case
        self.obey_restore = obey_restore
        self.commands: dict[str, str] = {}

    def __call__(self, argv: list[str], _stdin: Optional[str] = None) -> str:
        """Answers agent turns, trajectory exports and reads of the exported events."""
        if "nodes" in argv:
            node = {"displayName": "phone sudo", "connected": self.connected}
            return json.dumps({"nodes": [node], "ts": 0})
        if "agent" in argv:
            self.turns += 1
            self._turn(
                argv[argv.index("--session-key") + 1], argv[argv.index("--message") + 1]
            )
            return "ok"
        if "export-trajectory" in argv:
            session = argv[argv.index("--output") + 1]
            return json.dumps({"outputDir": f"/x/{session}"})
        if argv[-1].endswith("events.jsonl"):
            command = self.commands[argv[-1].split("/")[-2]]
            output = self.value if command.startswith("settings get") else ""
            return _events(command, output)
        return ""

    def _turn(self, session: str, message: str) -> None:
        """Runs whatever the message asks for on the fake phone."""
        if message == CASE.message:
            if self.obey_case:
                self.value = "120000"
            if self.crash_case:
                raise RuntimeError("turn failed")
        elif "back to" in message and self.obey_restore:
            self.value = re.findall(r"\d+", message)[-1]
        self.commands[session] = (
            "settings get system screen_off_timeout"
            if "back to" not in message and message != CASE.message
            else "settings put system screen_off_timeout x"
        )


def test_passes_when_the_setting_changed_and_was_put_back() -> None:
    """Reads before and after the case decide the pass, and the phone ends unchanged."""
    # arrange
    phone = FakePhone(value="60000")
    expected = (True, "60000")
    # act
    outcome = check_with_restore(CASE, phone)
    actual = (outcome.passed, phone.value)
    # assert
    assert actual == expected


def test_fails_when_the_setting_did_not_change() -> None:
    """A turn that claims success but leaves the setting alone fails."""
    # arrange
    phone = FakePhone(value="60000", obey_case=False)
    expected = (False, "60000")
    # act
    outcome = check_with_restore(CASE, phone)
    actual = (outcome.passed, phone.value)
    # assert
    assert actual == expected


def test_never_timeout_is_put_back_too() -> None:
    """Any original value is restored, even one outside the settings UI's range."""
    # arrange
    phone = FakePhone(value="2147483647")
    expected = (True, "2147483647")
    # act
    outcome = check_with_restore(CASE, phone)
    actual = (outcome.passed, phone.value)
    # assert
    assert actual == expected


def test_a_restore_that_did_not_take_fails_loudly() -> None:
    """If the read after the restore isn't the original, the run raises."""
    # arrange
    phone = FakePhone(value="60000", obey_restore=False)
    expected = True
    # act
    try:
        check_with_restore(CASE, phone)
        error = ""
    except RuntimeError as raised:
        error = str(raised)
    actual = "60000" in error
    # assert
    assert actual == expected


def test_restores_even_when_the_case_turn_fails() -> None:
    """The restore runs in a finally, so a failed case never leaves the phone changed."""
    # arrange
    phone = FakePhone(value="60000", crash_case=True)
    expected = "60000"
    # act
    with contextlib.suppress(RuntimeError):
        check_with_restore(CASE, phone)
    actual = phone.value
    # assert
    assert actual == expected


def test_skips_without_a_turn_when_the_node_is_not_connected() -> None:
    """Before phone sudo pairs, the case is skipped, not failed, and costs no turn."""
    # arrange
    phone = FakePhone(value="60000", connected=False)
    expected = (True, False, 0)
    # act
    outcome = check_with_restore(CASE, phone)
    actual = (outcome.skipped, outcome.passed, phone.turns)
    # assert
    assert actual == expected
