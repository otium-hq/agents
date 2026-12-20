from pathlib import Path

from src.skill_eval.cases import load_cases


def test_shipped_cases_load() -> None:
    """cases.yml validates and holds every case."""
    # arrange
    path = Path(__file__).parent / "cases.yml"
    expected = [
        "wger",
        "calendar",
        "phone",
    ]
    # act
    actual = [case.id for case in load_cases(path)]
    # assert
    assert actual == expected
