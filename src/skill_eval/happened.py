"""Reads what an agent did from its events, one JSON a line."""

import json

from pydantic import BaseModel, JsonValue

from src.skill_eval.ends import ToolCall


class _Block(BaseModel):
    type: str
    text: str = ""


class _Message(BaseModel):
    content: list[_Block] = []


class _Data(BaseModel):
    name: str = ""
    args: dict[str, JsonValue] = {}
    message: _Message = _Message()


class _Event(BaseModel):
    type: str
    source: str
    data: _Data


def _of(events: list[str], kind: str, source: str) -> list[_Data]:
    # Reason: other events hold other things under the same names, so only these are read
    raw = [json.loads(line) for line in events]
    return [
        _Event.model_validate(event).data
        for event in raw
        if (event["type"], event["source"]) == (kind, source)
    ]


def tool_calls(events: list[str]) -> list[ToolCall]:
    """The tools an agent used, in order."""
    # Reason: every call is in there twice, once as it ran and once in the transcript
    ran = _of(events, "tool.call", "runtime")
    return [ToolCall(name=call.name, args=call.args) for call in ran]


def helpers(calls: list[ToolCall]) -> set[str]:
    """Who got a job from the agent."""
    asked = [
        call.args.get("agentId") for call in calls if call.name == "sessions_spawn"
    ]
    return {name for name in asked if isinstance(name, str)}


def arrives(reply: str, events: list[str]) -> str:
    """The reply as a chat gets it: OpenClaw sends only what comes after the last tool call."""
    for said in _of(events, "assistant.message", "transcript"):
        blocks = said.message.content
        if any(block.type == "toolCall" for block in blocks):
            for text in [block.text.strip() for block in blocks if block.text]:
                reply = reply.removeprefix(text).lstrip("\n")
    return reply
