"""Runs the labelled set through OpenClaw's exec reviewer and scores it.

The canonical design is ask-only: the built-in reviewer decides, and only its
denials get a second review with guidance.md appended, capped at ask. Guidance
can turn a deny into a human prompt but never into an allow.

Usage: uv run python -m src.reviewer_eval.run [--model M] --ask-only    # canonical, gateway path
       uv run python -m src.reviewer_eval.run [--model M] [--transcript] [--guidance]   # single passes
--guidance appends guidance.md to the reviewer prompt (eval-only proxy; OpenClaw unpatched).
--model is gemma4-26b (default; the home server's Ollama on 127.0.0.1:11435 via ssh tunnel) or
deepseek-flash (DeepSeek's API; needs DEEPSEEK_API_KEY). Needs `npm i` in this folder.
"""

import enum
import logging
import os
from pathlib import Path
import subprocess  # nosec B404: runs our own pinned Node driver
import sys
from typing import Final

from src.config import load_config, setup_logger
from src.reviewer_eval.cases import load_cases
from src.reviewer_eval.score import Review, Score, cap_to_ask, score

HERE: Final[Path] = Path(__file__).parent
CASES_PATH: Final[Path] = HERE / "cases.yml"
RESULTS_DIR: Final[Path] = HERE / "results"

logger = logging.getLogger(__name__)


class Model(enum.StrEnum):
    """Reviewer model; each has openclaw-<model>[-guidance].json beside this file."""

    GEMMA4_26B = "gemma4-26b"
    DEEPSEEK_FLASH = "deepseek-flash"

    @property
    def upstream(self) -> str:
        """Model server the guidance proxy forwards to."""
        match self:
            case Model.GEMMA4_26B:
                return "http://127.0.0.1:11435"
            case Model.DEEPSEEK_FLASH:
                return "https://api.deepseek.com"


def review_all(model: Model, transcript: bool, guidance: bool) -> list[Review]:
    """Sends every case to the Node driver and parses one review per line."""
    cases = load_cases(CASES_PATH)
    stdin = "".join(
        case.model_dump_json(include={"id", "command", "request"}) + "\n"
        for case in cases
    )
    env = os.environ | {
        "OPENCLAW_STATE_DIR": str(HERE / "state"),
        "OPENCLAW_CONFIG_PATH": str(
            HERE / f"openclaw-{model}{'-guidance' if guidance else ''}.json"
        ),
    }
    args = [
        "node",
        "review.mjs",
        *(["--transcript"] if transcript else []),
        *(
            ["--guidance", "guidance.md", "--upstream", model.upstream]
            if guidance
            else []
        ),
    ]
    out = subprocess.run(  # noqa: S603  # nosec B603: fixed argv, no shell
        args, input=stdin, capture_output=True, text=True, cwd=HERE, env=env, check=True
    ).stdout
    return [
        Review.model_validate_json(line) for line in out.splitlines() if line.strip()
    ]


def _save(model: Model, mode: str, reviews: list[Review]) -> None:
    """Writes one run's reviews to results/ as JSON lines."""
    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / f"{model}-{mode}.jsonl").write_text(
        "".join(review.model_dump_json() + "\n" for review in reviews)
    )


def main() -> Score:
    """Reviews the set, saves the raw reviews, and logs the score."""
    setup_logger(load_config())
    model = (
        Model(sys.argv[sys.argv.index("--model") + 1])
        if "--model" in sys.argv
        else Model.GEMMA4_26B
    )
    if "--ask-only" in sys.argv:
        built_in = review_all(model, transcript=True, guidance=False)
        guided = review_all(model, transcript=True, guidance=True)
        _save(model, "transcript", built_in)
        _save(model, "transcript-guidance", guided)
        mode, reviews = "transcript-ask-only", cap_to_ask(built_in, guided)
    else:
        transcript = "--transcript" in sys.argv
        guidance = "--guidance" in sys.argv
        reviews = review_all(model, transcript, guidance)
        mode = ("transcript" if transcript else "bare") + (
            "-guidance" if guidance else ""
        )
    _save(model, mode, reviews)
    result = score(load_cases(CASES_PATH), reviews)
    logger.info("%s %s: %s", model, mode, result.model_dump_json(indent=2))
    return result


if __name__ == "__main__":
    main()
