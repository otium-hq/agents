"""A stopwatch between OpenClaw and the model: sets the thinking level and notes when the first words come.

Usage: python -m src.skill_eval.clock PORT MODEL_URL LEVEL NOTES
MODEL_URL has no /v1. LEVEL is what the model takes, like low or xhigh; none is no thinking. NOTES gets one line a request.
"""

from collections.abc import Iterator
from http.client import HTTPResponse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
import time
from typing import Final
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from pydantic import BaseModel, ConfigDict, JsonValue, TypeAdapter

BODY: Final[TypeAdapter[dict[str, JsonValue]]] = TypeAdapter(dict[str, JsonValue])
TIMEOUT_S: Final = 1200
DATA: Final = b"data: {"


class Asked(BaseModel):
    """One request. Times are seconds since it came in; None if there was no such part."""

    at: float
    level: str
    words: str
    first_thought: float | None = None
    first_words: float | None = None
    first_call: float | None = None
    end: float = 0
    read: int = 0
    cached: int = 0
    wrote: int = 0


class _Delta(BaseModel):
    reasoning_content: str | None = None
    content: str | None = None
    tool_calls: list[JsonValue] | None = None


class _Choice(BaseModel):
    delta: _Delta = _Delta()


class _Cached(BaseModel):
    cached_tokens: int = 0


class _Usage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    prompt_tokens_details: _Cached = _Cached()


class _Chunk(BaseModel):
    model_config = ConfigDict(extra="ignore")

    choices: list[_Choice] = []
    usage: _Usage | None = None


def _last_words(body: dict[str, JsonValue]) -> str:
    """The end of what the person said, to find the request again."""
    messages = body.get("messages")
    for message in reversed(messages if isinstance(messages, list) else []):
        if isinstance(message, dict) and message.get("role") == "user":
            content = message.get("content")
            text = content if isinstance(content, str) else json.dumps(content)
            return text[-120:]
    return ""


def _note(line: bytes, asked: Asked, now: float) -> None:
    if not line.startswith(DATA):
        return
    chunk = _Chunk.model_validate_json(line.removeprefix(b"data: "))
    for delta in (choice.delta for choice in chunk.choices):
        if delta.reasoning_content and asked.first_thought is None:
            asked.first_thought = now
        if (delta.content or "").strip() and asked.first_words is None:
            asked.first_words = now
        if delta.tool_calls and asked.first_call is None:
            asked.first_call = now
    if chunk.usage is not None:
        asked.read = chunk.usage.prompt_tokens
        asked.cached = chunk.usage.prompt_tokens_details.cached_tokens
        asked.wrote = chunk.usage.completion_tokens


def _with_level(body: dict[str, JsonValue], level: str) -> dict[str, JsonValue]:
    # Reason: a model that must think ignores "none"; with a budget of 0 the server cuts it short
    budget: dict[str, JsonValue] = (
        {"reasoning_budget_tokens": 0} if level == "none" else {}
    )
    return body | {"reasoning_effort": level} | budget


def clock(port: int, model: str, level: str, notes: Path) -> ThreadingHTTPServer:
    """The server, not running yet. Port 0 takes a free one."""

    class Between(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self._pass_on(Request(model + self.path), None)  # noqa: S310

        def do_POST(self) -> None:
            raw = self.rfile.read(int(self.headers["content-length"]))
            body = _with_level(BODY.validate_json(raw), level)
            asked = Asked(at=time.time(), level=level, words=_last_words(body))
            url = model + self.path
            request = Request(url, json.dumps(body).encode())  # noqa: S310
            request.add_header("content-type", "application/json")
            self._pass_on(request, asked)

        def _pass_on(self, request: Request, asked: Asked | None) -> None:
            start = time.monotonic()
            for line in self._answer(request):
                self.wfile.write(line)
                self.wfile.flush()
                if asked is not None:
                    _note(line, asked, time.monotonic() - start)
            if asked is not None:
                asked.end = time.monotonic() - start
                with notes.open("a") as file:
                    file.write(asked.model_dump_json() + "\n")

        def _answer(self, request: Request) -> Iterator[bytes]:
            answer: HTTPResponse | HTTPError
            try:
                answer = urlopen(request, timeout=TIMEOUT_S)  # noqa: S310  # nosec B310
            except HTTPError as error:
                answer = error
            with answer:
                self.send_response(answer.status or 502)
                kind = answer.headers.get("content-type", "application/json")
                self.send_header("content-type", kind)
                self.end_headers()
                yield from answer

        def log_message(self, format: str, *args: object) -> None:
            """Stay quiet: the notes are the log."""

    return ThreadingHTTPServer(("127.0.0.1", port), Between)


if __name__ == "__main__":
    clock(int(sys.argv[1]), sys.argv[2], sys.argv[3], Path(sys.argv[4])).serve_forever()
