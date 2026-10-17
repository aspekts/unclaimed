"""Portfolio engine on synthetic graphs: exhaustive selection, slots, interactions, ties."""

from __future__ import annotations

import pytest

from decision.portfolio import (
    Candidate,
    GraphError,
    Valuation,
    select,
    subsets,
)

NONE = frozenset()


def additive(values: dict[str, int], unknown: frozenset[str] = NONE, needs=None):
    """Joint value = sum of members whose prerequisites are present (no interaction)."""
    needs = needs or {}

    def value(actions, _scenario):
        total = sum(
            v for a, v in values.items() if a in actions and (a not in needs or needs[a] & actions)
        )
        return Valuation(total, frozenset(actions & unknown))

    return value


def test_every_subset_up_to_three_including_empty():
    candidates = [Candidate(c) for c in "abcdef"]
    assert len(subsets(candidates, NONE)) == 1 + 6 + 15 + 20  # 42


def test_exhaustive_beats_greedy():
    # Greedy takes A (500) then B (400) and cannot fit P+C; P unlocks C worth 1,000.
    candidates = [Candidate("a"), Candidate("b"), Candidate("p"), Candidate("c", ("p",))]
    value = additive({"a": 500, "b": 400, "p": 100, "c": 1000}, needs={"c": {"p"}})
    selection = select(candidates, NONE, value)
    assert set(selection.plan) == {"p", "c", "a"}
    assert selection.totals["base"].pence == 1600
    assert selection.plan.index("p") < selection.plan.index("c")


def test_new_prerequisite_uses_a_slot_but_a_satisfied_one_does_not():
    candidates = [Candidate("a"), Candidate("b"), Candidate("p"), Candidate("c", ("p",))]
    value = additive({"a": 500, "b": 400, "p": 100, "c": 1000}, needs={"c": {"p"}})
    feasible = subsets(candidates, NONE)
    assert frozenset({"a", "b", "c"}) not in feasible
    # With P already awarded, C needs no slot.
    satisfied = frozenset({"p"})
    candidates = [c for c in candidates if c.id != "p"]
    value = additive({"a": 500, "b": 400, "c": 1000})
    selection = select(candidates, satisfied, value)
    assert set(selection.plan) == {"a", "b", "c"}


def test_no_fourth_action_unlock_value():
    # D's value needs P, but P + D + three better actions cannot fit: D is never counted.
    candidates = [Candidate(x) for x in "abc"] + [Candidate("p"), Candidate("d", ("p",))]
    value = additive({"a": 900, "b": 800, "c": 700, "p": 0, "d": 600}, needs={"d": {"p"}})
    selection = select(candidates, NONE, value)
    assert set(selection.plan) == {"a", "b", "c"}
    assert selection.totals["base"].pence == 2400


def test_exclusive_group_never_counts_two_routes():
    candidates = [
        Candidate("exempt", exclusive_group="liability"),
        Candidate("spd", exclusive_group="liability"),
    ]
    assert frozenset({"exempt", "spd"}) not in subsets(candidates, NONE)
    selection = select(candidates, NONE, additive({"exempt": 1400, "spd": 350}))
    assert selection.plan == ("exempt",)


def test_joint_interaction_is_counted_once():
    # UC raises cash but cuts CTR: the joint value is not the sum of standalone values.
    def value(actions, _scenario):
        uc = 1000 if "uc" in actions else 0
        ctr = (100 if "uc" in actions else 300) if "ctr" in actions else 0
        return Valuation(uc + ctr)

    selection = select([Candidate("uc"), Candidate("ctr")], NONE, value)
    assert selection.totals["base"].pence == 1100
    assert sum(m["base"] for m in selection.marginals.values()) == 1100


def test_cycle_is_a_graph_error():
    with pytest.raises(GraphError):
        subsets([Candidate("a", ("b",)), Candidate("b", ("a",))], NONE)


def test_zero_value_action_is_not_recommended():
    selection = select([Candidate("a"), Candidate("zero")], NONE, additive({"a": 10, "zero": 0}))
    assert selection.plan == ("a",)


def test_unknown_value_fills_a_spare_slot_but_never_displaces_value():
    candidates = [Candidate("a"), Candidate("b"), Candidate("unknown")]
    value = additive({"a": 10, "b": 5, "unknown": 0}, unknown=frozenset({"unknown"}))
    assert set(select(candidates, NONE, value).plan) == {"a", "b", "unknown"}
    candidates += [Candidate("c")]
    value = additive({"a": 10, "b": 5, "c": 1, "unknown": 0}, unknown=frozenset({"unknown"}))
    assert set(select(candidates, NONE, value).plan) == {"a", "b", "c"}


def test_effort_only_breaks_exact_value_ties():
    value = additive({"a": 100, "b": 100, "c": 50})

    def plan(effort_a, effort_b):
        candidates = [Candidate("a", effort_lower=effort_a), Candidate("b", effort_lower=effort_b)]
        return select(candidates, NONE, value, max_actions=1).plan

    assert plan(10, 20) == ("a",) and plan(40, 20) == ("b",)  # exact tie: effort decides
    # Doubling every effort cannot change a value ordering.
    candidates = [Candidate("a", effort_lower=90), Candidate("c", effort_lower=1)]
    doubled = [Candidate("a", effort_lower=180), Candidate("c", effort_lower=2)]
    assert select(candidates, NONE, value, 1).plan == select(doubled, NONE, value, 1).plan == ("a",)


def test_ties_prefer_evidence_then_stable_id():
    value = additive({"a": 100, "b": 100})
    weak_a = [Candidate("a", evidence=1), Candidate("b", evidence=3)]
    assert select(weak_a, NONE, value, 1).plan == ("b",)
    equal = [Candidate("b"), Candidate("a")]
    assert select(equal, NONE, value, 1).plan == ("a",)


def test_empty_portfolio_when_nothing_adds_value():
    selection = select([Candidate("a")], NONE, additive({"a": 0}))
    assert selection.plan == () and selection.totals["base"].pence == 0
