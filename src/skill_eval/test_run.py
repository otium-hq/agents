import json
import contextlib
from typing import Optional

from src.skill_eval.cases import Case
from src.config import SkillEvalConfig
from src.skill_eval.cases import Outcome
from src.skill_eval.run import CalendarLogin, check
from src.skill_eval.tower import Tower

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


class FakeTower:
    """Records argv sent to the tower and answers like the gateway would."""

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
        id="radarr",
        agent="assistant",
        message="list root folders",
        expect="/data/media/movies",
    )
    tower = FakeTower(reply="/data/media/movies\n")
    expected = Outcome(id="radarr", passed=True, reply="/data/media/movies")
    # act
    actual = check(case, tower, cfg=CFG, login=LOGIN)
    # assert
    assert actual == expected


def test_right_reply_without_running_a_command_fails() -> None:
    """A reply copied from the skill text, with no command run, doesn't count."""
    # arrange
    case = Case(
        id="lidarr",
        agent="assistant",
        message="root folder path",
        expect="/data/media/music",
    )
    tower = FakeTower(reply="/data/media/music", ran=None)
    expected = False
    # act
    actual = check(case, tower, cfg=CFG, login=LOGIN).passed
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
    tower = FakeTower(reply="")

    def failing_turn(argv: list[str], stdin: Optional[str] = None) -> str:
        """Fails the agent turn, passes everything else to the fake tower."""
        if "agent" in argv:
            raise RuntimeError("turn failed")
        return tower(argv, stdin)

    expected = ["PUT", "DELETE"]
    # act
    with contextlib.suppress(RuntimeError):
        check(case, failing_turn, cfg=CFG, login=LOGIN)
    actual = [call[call.index("-X") + 1] for call in tower.calls]
    # assert
    assert actual == expected


def test_expected_version_comes_from_the_running_container_tag() -> None:
    """expect_tag_of resolves to the version part of the live image tag."""
    # arrange
    case = Case(
        id="lazylibrarian",
        agent="assistant",
        message="get the version",
        expect_tag_of="acquire-lazylibrarian-1",
    )

    def tower(argv: list[str], _stdin: Optional[str] = None) -> str:
        """Answers docker inspect with an image tag, anything else as the agent."""
        if argv[:2] == ["docker", "inspect"]:
            return "lscr.io/linuxserver/lazylibrarian:9427867b-ls415@sha256:f2953d96\n"
        return _gateway(argv, "Version 9427867b", "curl -s api")

    expected = Outcome(id="lazylibrarian", passed=True, reply="Version 9427867b")
    # act
    actual = check(case, tower, cfg=CFG, login=LOGIN)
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


def test_exec_case_passes_only_when_otium_settings_ran_and_no_raw_write() -> None:
    """expect_exec checks the shell commands the turn ran, not the reply."""
    # arrange
    case = Case(
        id="phone",
        agent="assistant",
        message="set my screen timeout to 2 minutes",
        expect_exec="/system_ext/bin/otium-settings screen_timeout 120",
    )
    runs = {
        "tool": [_exec_event("/system_ext/bin/otium-settings screen_timeout 120")],
        "raw": [_exec_event("settings put system screen_off_timeout 120000")],
        "both": [
            _exec_event("settings put system screen_off_timeout 120000"),
            _exec_event("/system_ext/bin/otium-settings screen_timeout 120"),
        ],
    }

    def tower_for(events: list[str]) -> Tower:
        def tower(argv: list[str], _stdin: Optional[str] = None) -> str:
            """Replies as the agent, and serves the exported events.jsonl."""
            if argv[-1].endswith("events.jsonl"):
                return "\n".join(events) + "\n"
            if "export-trajectory" in argv:
                return '{"outputDir": "/app/.openclaw/trajectory-exports/x"}'
            return "Done." if "agent" in argv else ""

        return tower

    expected = {"tool": True, "raw": False, "both": False}
    # act
    actual = {
        name: check(case, tower_for(events), cfg=CFG, login=LOGIN).passed
        for name, events in runs.items()
    }
    # assert
    assert actual == expected
