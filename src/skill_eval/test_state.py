import io
from pathlib import Path
import tarfile

from src.skill_eval.state import STATE, Setup, state


def test_vulcans_text_is_the_one_for_a_home_with_its_own_model(tmp_path: Path) -> None:
    """The throwaway home runs the local model, so nothing tells him that he can't run commands because it's online."""
    # arrange
    (tmp_path / "secrets.json").write_text("{}")
    (tmp_path / "openclaw.json").write_text(
        '{"models": {"providers": {"home": {"models": [{}]}}}, "agents": {"defaults": {"model": {}},'
        ' "entries": {"assistant": {"tools": {"deny": []}}}}}'
    )
    setup = Setup(files=tmp_path, url="http://x", model="m", network="none")
    # act
    with tarfile.open(fileobj=io.BytesIO(state(setup, "", False))) as tar:
        file = tar.extractfile(f"{STATE}/workspace-engineer/AGENTS.md")
        actual = file.read().decode() if file else ""
    # assert
    assert ("{shell}" in actual, "is online" in actual, "Vulcan" in actual) == (
        False,
        False,
        True,
    )
