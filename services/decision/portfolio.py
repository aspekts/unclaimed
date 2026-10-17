"""Exhaustive portfolio selection over at most three actions (docs/decision-engine.md).

Pure and provider-agnostic: callers supply candidates and a joint value function, so the
same engine is unit-tested on synthetic graphs. Every subset of at most three candidates,
including the empty set, is checked for feasibility and valued jointly. Values are never
summed across actions, so interactions and shared savings are counted once.

Ordering objective: highest base-scenario value. Exact ties then prefer more contributing
actions (so unknown-valued actions fill spare slots without displacing valued ones),
stronger evidence, lower effort and finally stable entitlement IDs. Effort never scales
value, so doubling or halving it can only change the outcome of an exact value tie.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from itertools import combinations
from typing import Literal

MAX_ACTIONS = 3
Scenario = Literal["low", "base", "high"]
SCENARIOS: tuple[Scenario, ...] = ("low", "base", "high")


class GraphError(ValueError):
    """The prerequisite graph is cyclic: a rule-pack defect, never a household outcome."""


@dataclass(frozen=True)
class Candidate:
    id: str
    prerequisite_ids: tuple[str, ...] = ()  # any one, awarded or earlier in the plan
    exclusive_group: str | None = None
    evidence: int = 1  # 3 certain, 2 likely, 1 possible: tie-break order only
    effort_lower: int = 1


@dataclass(frozen=True)
class Valuation:
    pence: int  # joint first-year delta against the baseline, counted once
    unknown: frozenset[str] = frozenset()  # actions in the subset with no numeric value


ValueFn = Callable[[frozenset[str], Scenario], Valuation]


@dataclass(frozen=True)
class Selection:
    plan: tuple[str, ...]  # prerequisite-first order
    totals: Mapping[Scenario, Valuation]
    marginals: Mapping[str, Mapping[Scenario, int]]  # in plan order, interactions included
    feasible_count: int


def validate_graph(candidates: Iterable[Candidate]) -> None:
    edges = {c.id: set(c.prerequisite_ids) for c in candidates}
    state: dict[str, int] = {}  # 1 visiting, 2 done

    def visit(node: str) -> None:
        if state.get(node) == 1:
            raise GraphError("prerequisite cycle")
        if state.get(node) == 2:
            return
        state[node] = 1
        for prerequisite in edges.get(node, ()):
            visit(prerequisite)
        state[node] = 2

    for node in edges:
        visit(node)


def feasible(subset: frozenset[str], by_id: Mapping[str, Candidate], satisfied: frozenset[str]):
    groups = [by_id[a].exclusive_group for a in subset if by_id[a].exclusive_group]
    if len(groups) != len(set(groups)):
        return False
    return all(
        not by_id[a].prerequisite_ids
        or any(p in satisfied or p in subset for p in by_id[a].prerequisite_ids)
        for a in subset
    )


def subsets(
    candidates: Iterable[Candidate], satisfied: frozenset[str], max_actions: int = MAX_ACTIONS
) -> list[frozenset[str]]:
    """Every feasible subset of at most `max_actions` candidates, including the empty set.

    A prerequisite that is not already satisfied must be inside the subset, using a slot.
    """
    by_id = {c.id: c for c in candidates}
    validate_graph(by_id.values())
    ids = sorted(by_id)
    return [
        frozenset(combo)
        for size in range(max_actions + 1)
        for combo in combinations(ids, size)
        if feasible(frozenset(combo), by_id, satisfied)
    ]


def select(
    candidates: Iterable[Candidate],
    satisfied: frozenset[str],
    value: ValueFn,
    max_actions: int = MAX_ACTIONS,
) -> Selection:
    by_id = {c.id: c for c in candidates}
    cache: dict[tuple[frozenset[str], Scenario], Valuation] = {}

    def valued(subset: frozenset[str], scenario: Scenario) -> Valuation:
        key = (subset, scenario)
        if key not in cache:
            cache[key] = value(subset, scenario)
        return cache[key]

    options = []
    for subset in subsets(by_id.values(), satisfied, max_actions):
        plan, marginals = _order(subset, by_id, satisfied, valued)
        if not _all_contribute(plan, by_id, marginals, valued(subset, "high").unknown):
            continue
        options.append((subset, plan, marginals))

    def rank(option):
        subset, plan, _ = option
        evidence = sorted((by_id[a].evidence for a in subset), reverse=True)
        return (
            -valued(subset, "base").pence,
            -len(subset),
            tuple(-e for e in evidence),
            sum(by_id[a].effort_lower for a in subset),
            plan,
        )

    best, plan, marginals = min(options, key=rank)
    return Selection(
        plan=plan,
        totals={s: valued(best, s) for s in SCENARIOS},
        marginals=marginals,
        feasible_count=len(options),
    )


def _order(subset, by_id, satisfied, valued):
    """Topological order; among available actions, highest marginal base value first."""
    placed: list[str] = []
    marginals: dict[str, dict[Scenario, int]] = {}
    remaining = set(subset)
    while remaining:
        available = [
            a
            for a in remaining
            if not by_id[a].prerequisite_ids
            or any(p in satisfied or p in placed for p in by_id[a].prerequisite_ids)
        ]
        before = frozenset(placed)

        def gain(action: str, scenario: Scenario, before: frozenset[str] = before) -> int:
            return valued(before | {action}, scenario).pence - valued(before, scenario).pence

        choice = min(
            available,
            key=lambda a: (-gain(a, "base"), -by_id[a].evidence, by_id[a].effort_lower, a),
        )
        marginals[choice] = {s: gain(choice, s) for s in SCENARIOS}
        placed.append(choice)
        remaining.remove(choice)
    return tuple(placed), marginals


def _all_contribute(plan, by_id, marginals, unknown) -> bool:
    """Reject portfolios carrying an action that adds nothing in any scenario.

    An action contributes if it can add value, has an unknown value, or is the only route
    to a later action's prerequisite in the same plan.
    """
    for index, action in enumerate(plan):
        if action in unknown or marginals[action]["high"] > 0:
            continue
        unlocks = any(action in by_id[later].prerequisite_ids for later in plan[index + 1 :])
        if not unlocks:
            return False
    return True
