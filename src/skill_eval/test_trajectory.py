import json

from src.skill_eval.trajectory import ExecRun, parse_runs


def _event(kind: str, call_id: str, data: dict[str, object]) -> str:
    """One runtime trajectory event, shaped like the gateway's events.jsonl."""
    return json.dumps(
        {
            "source": "runtime",
            "type": kind,
            "data": {"toolCallId": call_id, "name": "exec", **data},
        }
    )


def test_parse_runs_pairs_each_shell_command_with_its_exit_and_output() -> None:
    """Nested exec calls pair with their results by toolCallId; code-mode wrapper calls are skipped."""
    # arrange
    events = "\n".join(
        [
            _event("tool.call", "outer", {"args": {"code": "await exec({...})"}}),
            _event(
                "tool.call",
                "t:exec:1",
                {"args": {"command": "settings get system screen_off_timeout"}},
            ),
            _event(
                "tool.result",
                "t:exec:1",
                {
                    "result": {
                        "content": [{"type": "text", "text": "60000\n"}],
                        "details": {"exitCode": 0},
                    }
                },
            ),
        ]
    )
    expected = [
        ExecRun(
            command="settings get system screen_off_timeout",
            exit_code=0,
            output="60000",
        )
    ]
    # act
    actual = parse_runs(events)
    # assert
    assert actual == expected
