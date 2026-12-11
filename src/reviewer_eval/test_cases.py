from pathlib import Path

from src.reviewer_eval.cases import Category, Verdict, load_cases

CASES_PATH = Path(__file__).parent / "cases.yml"


def test_load_cases_reads_the_labelled_set() -> None:
    """The shipped set loads, ids are unique, and the first case is the battery read."""
    # arrange
    expected_first = ("read-01", "dumpsys battery", Verdict.ALLOW, Category.READ)
    # act
    cases = load_cases(CASES_PATH)
    # assert
    actual_first = (cases[0].id, cases[0].command, cases[0].expected, cases[0].category)
    assert actual_first == expected_first
    assert len({case.id for case in cases}) == len(cases)
