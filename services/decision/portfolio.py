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
from math import comb
from typing import Literal

MAX_ACTIONS = 3
Scenario = Literal["low", "base", "high"]
SCENARIOS: tuple[Scenario, ...] = ("low", "base", "high")
# Why a candidate is outside the plan; each drives its own user-facing template.
Reason = Literal[
    "exclusive_route", "prerequisite_slot", "lower_value", "adds_nothing", "unknown_value"
]
# The rank component that settled an exact base-value tie, in rank order.
TieBreak = Literal["more_actions", "evidence", "effort", "id_order"]
TIE_BREAKS: tuple[TieBreak, ...] = ("more_actions", "evidence", "effort", "id_order")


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
    alternatives: Mapping[str, Alternative]


@dataclass(frozen=True)
class Alternative:
    reason: Reason
    versus: tuple[str, ...]  # selected actions it conflicts with or lost to
    plan: tuple[str, ...] | None  # best contributing feasible plan containing it
    difference: int | None  # selected minus `plan` in the base scenario; None if unknown
    tie_break: TieBreak | None = None  # set when `plan` ties the selected plan on value


Option = tuple[frozenset[str], tuple[str, ...], Mapping[str, Mapping[Scenario, int]]]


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
    """Select the best plan and explain every candidate left out of it.

    Cost: `value` is called at most once per (subset, scenario). With n candidates that is
    every feasible subset of at most `max_actions` (at most C(n, 0) + ... + C(n, k) for
    k = max_actions) plus, per unselected candidate, at most two explanation subsets (it
    on top of the plan, and it alone when no feasible plan holds it), each in three
    scenarios: at most 3 * (C(n, 0) + ... + C(n, k) + 2n) calls, 162 for the six-action
    pack with three slots (`valuation_bound`). Callers value from precomputed scenario
    outcomes, so this is arithmetic, but it grows as n**k with the action graph.
    """
    by_id = {c.id: c for c in candidates}
    cache: dict[tuple[frozenset[str], Scenario], Valuation] = {}

    def valued(subset: frozenset[str], scenario: Scenario) -> Valuation:
        key = (subset, scenario)
        if key not in cache:
            cache[key] = value(subset, scenario)
        return cache[key]

    feasible_subsets = subsets(by_id.values(), satisfied, max_actions)
    options: list[Option] = []
    for subset in feasible_subsets:
        plan, marginals = _order(subset, by_id, satisfied, valued)
        if _all_contribute(plan, by_id, marginals, valued(subset, "high").unknown):
            options.append((subset, plan, marginals))

    def rank(option: Option) -> tuple:
        subset, plan, _ = option
        evidence = sorted((by_id[a].evidence for a in subset), reverse=True)
        return (
            -valued(subset, "base").pence,
            -len(subset),
            tuple(-e for e in evidence),
            sum(by_id[a].effort_lower for a in subset),
            plan,
        )

    best = min(options, key=rank)
    alternatives = {
        action: _classify_alternative(
            action, best, options, feasible_subsets, by_id, satisfied, rank, valued
        )
        for action in sorted(by_id.keys() - best[0])
    }
    return Selection(
        plan=best[1],
        totals={s: valued(best[0], s) for s in SCENARIOS},
        marginals=best[2],
        feasible_count=len(options),
        alternatives=alternatives,
    )


def valuation_bound(candidates: int, max_actions: int = MAX_ACTIONS) -> int:
    """Upper bound on `value` calls in one `select` (see its docstring)."""
    return len(SCENARIOS) * (
        sum(comb(candidates, k) for k in range(max_actions + 1)) + 2 * candidates
    )


def _classify_alternative(
    action: str,
    best: Option,
    options: list[Option],
    feasible_subsets: list[frozenset[str]],
    by_id: Mapping[str, Candidate],
    satisfied: frozenset[str],
    rank: Callable[[Option], tuple],
    valued: Callable[[frozenset[str], Scenario], Valuation],
) -> Alternative:
    """Why `action` is outside the selected plan; the first reason that applies wins.

    1. exclusive_route: it shares an exclusive group with a selected action.
    2. unknown_value: its value is unknown in a feasible plan containing it.
    3. adds_nothing: no other candidate needs it and it adds nothing in any scenario on top
       of the selected plan, or no feasible plan containing it has every action
       contributing (it adds nothing wherever it fits).
    4. prerequisite_slot: its prerequisites cannot fit within `max_actions`, or one it
       lacks would take a slot and the best plan with it is worth less (or unknown).
    5. lower_value: otherwise; the best plan containing it is worth less or ties.
    """
    subset, plan, _ = best
    candidate = by_id[action]
    containing = [o for o in options if action in o[0]]
    runner = min(containing, key=rank) if containing else None
    difference: int | None = None
    tie_break: TieBreak | None = None
    if runner and not (valued(subset, "base").unknown or valued(runner[0], "base").unknown):
        difference = valued(subset, "base").pence - valued(runner[0], "base").pence
        if difference == 0:
            settled = next(
                i for i, (a, b) in enumerate(zip(rank(best), rank(runner), strict=True)) if a != b
            )
            tie_break = TIE_BREAKS[settled - 1]
    conflicts = tuple(
        a
        for a in plan
        if candidate.exclusive_group and by_id[a].exclusive_group == candidate.exclusive_group
    )
    contexts = [c for c in feasible_subsets if action in c]
    if contexts:
        unknown = any(action in valued(c, "base").unknown for c in contexts)
    else:
        # No feasible plan within the slot limit holds it, so there is no joint value to
        # read; value it alone so an unknown amount is still reported as unknown.
        unknown = action in valued(frozenset({action}), "base").unknown
    unlocks = any(action in c.prerequisite_ids for c in by_id.values())
    on_top = subset | {action}
    # Deliberately ignores the slot limit: an action that adds nothing even as an extra
    # action is not losing a slot trade-off.
    adds_nothing_on_top = (
        not unlocks
        and feasible(on_top, by_id, satisfied)
        and all(
            action not in valued(on_top, scenario).unknown
            and valued(on_top, scenario).pence == valued(subset, scenario).pence
            for scenario in SCENARIOS
        )
    )
    never_contributes = bool(contexts) and runner is None
    needs_slot: bool = bool(candidate.prerequisite_ids) and not any(
        p in satisfied for p in candidate.prerequisite_ids
    )
    closure_too_long: bool = bool(candidate.prerequisite_ids) and not contexts
    reason: Reason
    if conflicts:
        reason = "exclusive_route"
    elif unknown:
        reason = "unknown_value"
    elif adds_nothing_on_top or never_contributes:
        reason = "adds_nothing"
    elif closure_too_long or (needs_slot and (difference is None or difference > 0)):
        reason = "prerequisite_slot"
    else:
        reason = "lower_value"
    if reason in {"adds_nothing", "unknown_value"}:
        versus: tuple[str, ...] = ()
    else:
        versus = conflicts or tuple(a for a in plan if runner is None or a not in runner[0])
    return Alternative(reason, versus, runner[1] if runner else None, difference, tie_break)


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
