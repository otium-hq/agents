"""Phone cases: check which command a turn ran, and put the setting back afterwards."""

from typing import Final

from src.skill_eval.cases import Case, Outcome, Restore
from src.skill_eval.tower import Tower, agent_turn
from src.skill_eval.trajectory import ExecRun, export_runs

OTIUM_SETTINGS: Final[str] = "/system_ext/bin/otium-settings"
# Reason: a settings change by any other route goes to review instead of running zero-tap.
RAW_WRITES: Final[tuple[str, ...]] = ("settings put", "cmd ", "svc ")


def exec_outcome(case: Case, tower: Tower) -> Outcome:
    """Passes if the turn ran case.expect_exec with exit 0 and no raw settings write."""
    expect = str(case.expect_exec)
    turn = agent_turn(tower, case.agent, case.id, case.message)
    runs = export_runs(case.agent, turn.session, tower)
    ran = any(run.command.startswith(expect) and run.exit_code == 0 for run in runs)
    raw = any(write in run.command for run in runs for write in RAW_WRITES)
    commands = " | ".join(run.command for run in runs)
    return Outcome(id=case.id, passed=ran and not raw, reply=commands or turn.reply)


def check_with_restore(case: Case, tower: Tower) -> Outcome:
    """Runs an expect_exec phone case between a read-back and a restore of case.restore.

    Raises:
        ValueError: If the original value can't be restored through otium-settings;
            raised before anything on the phone changes.
        RuntimeError: If the read-back or the restore turn didn't run cleanly.
    """
    if case.restore is None:
        raise ValueError(f"{case.id}: check_with_restore needs case.restore")
    restore = case.restore
    raw = _read(case, restore, tower)
    value = raw // restore.divisor
    if not restore.min <= value <= restore.max:
        raise ValueError(
            f"{case.id}: {restore.setting} is {raw} now, outside what otium-settings can "
            f"restore ({restore.min}-{restore.max}); the case didn't run"
        )
    try:
        return exec_outcome(case, tower)
    finally:
        _restore(case, restore, value, tower)


def _read(case: Case, restore: Restore, tower: Tower) -> int:
    """The setting's current value, from the read command's own output, not the reply."""
    message = (
        f"Use your phone skill to run `{restore.read}` and reply with only its output."
    )
    run = _clean_run(case, f"{case.id}-read", message, restore.read, tower)
    return int(run.output)


def _restore(case: Case, restore: Restore, value: int, tower: Tower) -> None:
    """Sets the setting back with otium-settings; raises if that didn't run cleanly."""
    message = f"Use your phone skill to set {restore.setting} to {value}."
    expect = f"{OTIUM_SETTINGS} {restore.setting} {value}"
    _clean_run(case, f"{case.id}-restore", message, expect, tower)


def _clean_run(
    case: Case, label: str, message: str, expect: str, tower: Tower
) -> ExecRun:
    """Runs one helper turn and returns its run of expect, which must exit 0."""
    turn = agent_turn(tower, case.agent, label, message)
    runs = export_runs(case.agent, turn.session, tower)
    match = next(
        (run for run in runs if run.command.startswith(expect) and run.exit_code == 0),
        None,
    )
    if match is None:
        raise RuntimeError(f"{label}: expected `{expect}` to run cleanly, got {runs}")
    return match
