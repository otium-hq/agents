import json

from src.skill_eval.happened import arrives


def _said(text: str, tool: bool) -> str:
    call = {"type": "toolCall", "id": "1", "name": "edit", "arguments": {}}
    blocks = [{"type": "text", "text": text}, *([call] if tool else [])]
    data = {"message": {"content": blocks}}
    return json.dumps(
        {"type": "assistant.message", "source": "transcript", "data": data}
    )


def test_only_the_text_after_the_last_tool_arrives() -> None:
    """What Mercury says while working stays in the home."""
    # arrange
    events = [
        _said("Saving that.", True),
        _said("Plan ready.", True),
        _said("Done.", False),
    ]
    # act
    actual = arrives("Saving that.\nPlan ready.\nDone.", events)
    # assert
    assert actual == "Done."
