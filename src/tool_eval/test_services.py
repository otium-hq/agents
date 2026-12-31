"""Tests for the made-up services, where they must act like the real ones."""

import pytest

from src.tool_eval.services import Json, only_shows

BULK: dict[str, Json] = {
    "inputSchema": {
        "properties": {"dryRun": {"default": True}, "confirm": {"default": False}}
    }
}
ONE: dict[str, Json] = {"inputSchema": {"properties": {"confirm": {"default": False}}}}
MAIL: dict[str, Json] = {"inputSchema": {"properties": {"email_ids": {}}}}


@pytest.mark.parametrize(
    ("tool", "args", "expected"),
    [
        (ONE, {}, True),
        (ONE, {"confirm": True}, False),
        (BULK, {"confirm": True}, True),
        (BULK, {"confirm": True, "dryRun": False}, False),
        (MAIL, {}, False),
    ],
)
def test_a_tool_that_wants_a_confirm_only_shows_until_then(
    tool: dict[str, Json], args: dict[str, Json], expected: bool
) -> None:
    """And a bulk tool starts as a dry run."""
    # Act
    actual = only_shows(tool, args)

    # Assert
    assert actual is expected
