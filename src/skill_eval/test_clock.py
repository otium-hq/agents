from collections.abc import Generator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread
import time
from urllib.request import Request, urlopen

from src.skill_eval.clock import Asked, clock

PAUSE_S = 0.2
DELTAS = [{"reasoning_content": "Hm"}, {"content": "Six"}, {"content": " minutes"}]
got: list[dict[str, object]] = []


class Model(BaseHTTPRequestHandler):
    """Plays the model: thinks, then answers, slowly."""

    def do_POST(self) -> None:
        """Answer the way llama.cpp streams."""
        got.append(json.loads(self.rfile.read(int(self.headers["content-length"]))))
        self.send_response(200)
        self.end_headers()
        for delta in DELTAS:
            time.sleep(PAUSE_S)
            chunk = {"choices": [{"delta": delta}]}
            self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
        usage = {
            "prompt_tokens": 900,
            "completion_tokens": 40,
            "prompt_tokens_details": {"cached_tokens": 850},
        }
        end = {"choices": [], "usage": usage}
        self.wfile.write(f"data: {json.dumps(end)}\n\ndata: [DONE]\n\n".encode())

    def log_message(self, format: str, *args: object) -> None:
        """Stay quiet."""


@contextmanager
def _running(server: HTTPServer) -> Generator[str]:
    Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    server.server_close()


def _ask(level: str, notes: Path) -> tuple[str, Asked]:
    body = {
        "messages": [{"role": "user", "content": "How long for an egg?"}],
        "reasoning_effort": "xhigh",
        "stream": True,
    }
    with (
        _running(ThreadingHTTPServer(("127.0.0.1", 0), Model)) as model,
        _running(clock(0, model, level, notes)) as url,
    ):
        where = f"{url}/v1/chat/completions"
        asked = Request(where, json.dumps(body).encode())  # noqa: S310
        answer = urlopen(asked, timeout=10).read().decode()  # noqa: S310  # nosec B310
        deadline = time.monotonic() + 5
        while not notes.exists() and time.monotonic() < deadline:
            time.sleep(0.01)
    return answer, Asked.model_validate_json(notes.read_text())


def test_first_words_are_not_the_first_thought(tmp_path: Path) -> None:
    """The person only hears the answer."""
    # act
    answer, asked = _ask("low", tmp_path / "times.jsonl")
    # assert
    assert "Six" in answer and answer.endswith("data: [DONE]\n\n")
    assert asked.first_thought is not None and asked.first_words is not None
    assert asked.first_words - asked.first_thought >= PAUSE_S * 0.9
    assert asked.end - asked.first_words >= PAUSE_S * 0.9
    assert (asked.read, asked.cached, asked.wrote) == (900, 850, 40)
    assert asked.words == "How long for an egg?"


def test_the_level_is_the_one_we_measure(tmp_path: Path) -> None:
    """OpenClaw leaves "off" out, and then the model thinks the most it can."""
    # act
    _ask("low", tmp_path / "low.jsonl")
    _ask("none", tmp_path / "none.jsonl")
    # assert
    low, none = got[-2:]
    assert low["reasoning_effort"] == "low"
    assert (none["reasoning_effort"], none["reasoning_budget_tokens"]) == ("none", 0)
