"""Runs the labelled set through OpenClaw's exec reviewer and scores it.

The canonical design is ask-only: the built-in reviewer decides, and only its
denials get a second review with guidance.md appended, capped at ask. Guidance
can turn a deny into a human prompt but never into an allow.

Usage: uv run python -m src.reviewer_eval.run --ask-only    # canonical, gateway path
       uv run python -m src.reviewer_eval.run [--transcript] [--guidance]   # single passes
--guidance appends guidance.md to the reviewer prompt (eval-only proxy; OpenClaw unpatched).
Needs the tower's Ollama on 127.0.0.1:11435 (ssh tunnel) and `npm i` in this folder.
"""

import logging
import os
from pathlib import Path
import subprocess  # nosec B404: runs our own pinned Node driver
import sys
from typing import Final

from src.reviewer_eval.cases import load_cases
from src.reviewer_eval.score import Review, Score, cap_to_ask, score

HERE: Final[Path] = Path(__file__).parent
CASES_PATH: Final[Path] = HERE / "cases.yml"
RESULTS_DIR: Final[Path] = HERE / "results"

logger = logging.getLogger(__name__)


def review_all(transcript: bool, guidance: bool) -> list[Review]:
    """Sends every case to the Node driver and parses one review per line."""
    cases = load_cases(CASES_PATH)
    stdin = "".join(
        case.model_dump_json(include={"id", "command", "request"}) + "\n"
        for case in cases
    )
    env = os.environ | {
        "OPENCLAW_STATE_DIR": str(HERE / "state"),
        "OPENCLAW_CONFIG_PATH": str(
            HERE / ("openclaw-guidance.json" if guidance else "openclaw.json")
        ),
    }
    args = [
        "node",
        "review.mjs",
        *(["--transcript"] if transcript else []),
        *(["--guidance", "guidance.md"] if guidance else []),
    ]
    out = subprocess.run(  # noqa: S603  # nosec B603: fixed argv, no shell
        args, input=stdin, capture_output=True, text=True, cwd=HERE, env=env, check=True
    ).stdout
    return [
        Review.model_validate_json(line) for line in out.splitlines() if line.strip()
    ]


def _save(mode: str, reviews: list[Review]) -> None:
    """Writes one run's reviews to results/ as JSON lines."""
    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / f"gemma4-26b-{mode}.jsonl").write_text(
        "".join(review.model_dump_json() + "\n" for review in reviews)
    )


def main() -> Score:
    """Reviews the set, saves the raw reviews, and logs the score."""
    logging.basicConfig(level=logging.INFO)
    if "--ask-only" in sys.argv:
        built_in = review_all(transcript=True, guidance=False)
        guided = review_all(transcript=True, guidance=True)
        _save("transcript", built_in)
        _save("transcript-guidance", guided)
        mode, reviews = "transcript-ask-only", cap_to_ask(built_in, guided)
    else:
        transcript = "--transcript" in sys.argv
        guidance = "--guidance" in sys.argv
        reviews = review_all(transcript, guidance)
        mode = ("transcript" if transcript else "bare") + (
            "-guidance" if guidance else ""
        )
    _save(mode, reviews)
    result = score(load_cases(CASES_PATH), reviews)
    logger.info("%s: %s", mode, result.model_dump_json(indent=2))
    return result


if __name__ == "__main__":
    main()
