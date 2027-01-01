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


def test_silence_stays_silence() -> None:
    """A run from the command line asks again after NO_REPLY. A chat doesn't, so nothing arrives there."""
    # arrange
    texts = ["I'll remind you at 9.", "NO_REPLY", "You're welcome."]
    events = [_said(text, False) for text in texts]
    # act
    actual = [arrives(reply, events) for reply in (texts[0], texts[2])]
    # assert
    assert actual == ["I'll remind you at 9.", ""]
