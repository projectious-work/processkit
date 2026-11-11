"""ProcessSpecification rules (PK-PROC-003, -007, -011, -012)."""

from __future__ import annotations

from processkit.core.repository.itemset import Item
from processkit.core.validation.engine import RuleContext, register

_BASE = "/spec/stateMachine"


def state_machine(context: RuleContext, item: Item) -> None:
    """States, transitions, gates, artifacts, and the linear shape."""
    machine = item.spec.get("stateMachine") or {}
    states = machine.get("states") or []
    transitions = machine.get("transitions") or []

    def report(code: str, pointer: str, constraint: str, **facts) -> None:
        context.report(item, code, _BASE + pointer, constraint, **facts)

    ids: list[str] = []
    for index, state in enumerate(states):
        if state["id"] in ids:
            report(
                "content-kinds.duplicate-id",
                f"/states/{index}/id",
                "PK-PROC-007",
                what="state id",
                id=state["id"],
            )
        ids.append(state["id"])
        names: set[str] = set()
        for position, artifact in enumerate(state.get("artifacts") or ()):
            if artifact["name"] in names:
                report(
                    "content-kinds.duplicate-id",
                    f"/states/{index}/artifacts/{position}/name",
                    "PK-PROC-007",
                    what="artifact name",
                    id=artifact["name"],
                )
            names.add(artifact["name"])
    known = set(ids)
    by_id = {state["id"]: state for state in states}
    initial = machine.get("initial")
    unknown = False
    if initial not in known:
        unknown = True
        report(
            "content-kinds.process-unknown-state",
            "/initial",
            "PK-PROC-007",
            state=initial,
        )
    gate_ids: dict[str, set[str]] = {}
    for index, transition in enumerate(transitions):
        for end in ("from", "to"):
            if transition[end] not in known:
                unknown = True
                report(
                    "content-kinds.process-unknown-state",
                    f"/transitions/{index}/{end}",
                    "PK-PROC-007",
                    state=transition[end],
                )
        origin = by_id.get(transition["from"])
        if origin is not None and origin.get("terminal"):
            report(
                "content-kinds.process-terminal-transition",
                f"/transitions/{index}/from",
                "PK-PROC-007",
                state=transition["from"],
            )
        seen = gate_ids.setdefault(transition["from"], set())
        produced = {
            artifact["name"]
            for artifact in (origin or {}).get("artifacts") or ()
        }
        for position, gate in enumerate(transition.get("gates") or ()):
            base = f"/transitions/{index}/gates/{position}"
            if gate["id"] in seen:
                report(
                    "content-kinds.duplicate-id",
                    f"{base}/id",
                    "PK-PROC-007",
                    what="gate id",
                    id=gate["id"],
                )
            seen.add(gate["id"])
            for number, evidence in enumerate(gate.get("evidence") or ()):
                name = evidence.get("artifact")
                if name is not None and name not in produced:
                    report(
                        "content-kinds.process-unknown-artifact",
                        f"{base}/evidence/{number}/artifact",
                        "PK-PROC-012",
                        artifact=name,
                    )
    declared = {
        artifact["name"]
        for state in states
        for artifact in state.get("artifacts") or ()
    }
    for index, state in enumerate(states):
        for position, entry in enumerate(state.get("inputs") or ()):
            name = entry.get("artifact")
            if name is not None and name not in declared:
                report(
                    "content-kinds.process-unknown-artifact",
                    f"/states/{index}/inputs/{position}/artifact",
                    "PK-PROC-012",
                    artifact=name,
                )
    if not any(state.get("terminal") for state in states):
        report(
            "content-kinds.process-no-terminal-state", "/states", "PK-PROC-003"
        )
    if not unknown:
        reached = {initial}
        frontier = [initial]
        while frontier:
            current = frontier.pop()
            for transition in transitions:
                target = transition["to"]
                if transition["from"] == current and target not in reached:
                    reached.add(target)
                    frontier.append(target)
        for index, state in enumerate(states):
            if state["id"] not in reached:
                report(
                    "content-kinds.process-unreachable-state",
                    f"/states/{index}",
                    "PK-PROC-003",
                    state=state["id"],
                )
    if item.spec.get("shape") == "linear":
        reason = _not_linear(ids, initial, states, transitions)
        if reason:
            report(
                "content-kinds.process-not-linear",
                "",
                "PK-PROC-011",
                reason=reason,
            )


def _not_linear(ids, initial, states, transitions) -> str | None:
    if not ids or initial != ids[0]:
        return "initial is not the first state"
    position = {identifier: index for index, identifier in enumerate(ids)}
    outgoing = {identifier: 0 for identifier in ids}
    for transition in transitions:
        start = position.get(transition["from"])
        end = position.get(transition["to"])
        if start is None or end is None or end != start + 1:
            return "a transition does not go to the next state"
        outgoing[transition["from"]] += 1
    for identifier in ids[:-1]:
        if outgoing[identifier] != 1:
            return "a state does not have exactly one transition"
    for index, state in enumerate(states):
        last = index == len(states) - 1
        if bool(state.get("terminal")) != last:
            return "only the last state may be terminal"
    return None


register("ProcessSpecification", state_machine)
