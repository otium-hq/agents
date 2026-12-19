"""Phone cases: change a setting through Mercury, check the phone, and put it back."""

from pydantic import BaseModel

from src.skill_eval.cases import Case, Outcome, Restore
from src.skill_eval.tower import GATEWAY, Tower, agent_turn
from src.skill_eval.trajectory import export_runs


class _Node(BaseModel):
    displayName: str  # noqa: N815  # the gateway's field name
    connected: bool


class _NodeStatus(BaseModel):
    nodes: list[_Node]


def check_with_restore(case: Case, tower: Tower) -> Outcome:
    """Passes if the phone's setting reads case.expect after the case turn.

    Skipped, with no turn, while restore.node isn't connected. The setting is read
    before the case and always set back afterwards, even if the case turn failed. Which command Mercury used doesn't matter, only the phone's state.

    Raises:
        RuntimeError: If a read didn't run cleanly, or the setting doesn't read its
            original value after the restore.
    """
    if case.restore is None:
        raise ValueError(f"{case.id}: check_with_restore needs case.restore")
    restore = case.restore
    if not _connected(restore.node, tower):
        reply = f"{restore.node} isn't connected to the gateway"
        return Outcome(id=case.id, passed=False, reply=reply, skipped=True)
    original = _read(case, restore, tower, "before")
    try:
        agent_turn(tower, case.agent, case.id, case.message)
        after = _read(case, restore, tower, "after")
        return Outcome(id=case.id, passed=after == case.expect, reply=after)
    finally:
        _restore(case, restore, original, tower)


def _connected(node: str, tower: Tower) -> bool:
    """Whether the gateway has node connected right now."""
    status = _NodeStatus.model_validate_json(
        tower([*GATEWAY, "nodes", "status", "--json"], None)
    )
    return any(n.displayName == node and n.connected for n in status.nodes)


def _read(case: Case, restore: Restore, tower: Tower, when: str) -> str:
    """The setting's value, from the read command's own output, not the reply."""
    command = f"settings get {restore.setting}"
    message = f"Use your phone skill to run `{command}` and reply with only its output."
    label = f"{case.id}-read-{when}"
    turn = agent_turn(tower, case.agent, label, message)
    runs = export_runs(case.agent, turn.session, tower)
    match = next(
        (run for run in runs if run.command.startswith(command) and run.exit_code == 0),
        None,
    )
    if match is None:
        raise RuntimeError(f"{label}: expected `{command}` to run cleanly, got {runs}")
    return match.output.strip()


def _restore(case: Case, restore: Restore, original: str, tower: Tower) -> None:
    """Asks Mercury to set the original value back, then checks the phone has it."""
    message = (
        f"Use your phone skill to set the Android setting "
        f"`{restore.setting}` back to {original}."
    )
    agent_turn(tower, case.agent, f"{case.id}-restore", message)
    now = _read(case, restore, tower, "restored")
    if now != original:
        raise RuntimeError(
            f"{case.id}: {restore.setting} reads {now} after the restore, "
            f"not {original}; set it back by hand"
        )
