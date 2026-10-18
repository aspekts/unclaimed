"""Portfolio engine on synthetic graphs: exhaustive selection, slots, interactions, ties."""

from __future__ import annotations

import pytest

from decision.portfolio import (
    Candidate,
    GraphError,
    Valuation,
    select,
    subsets,
    valuation_bound,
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


@pytest.mark.parametrize(
    ("candidates", "values", "unknown", "entitlement", "reason", "difference"),
    [
        (
            [Candidate("exempt", exclusive_group="tax"), Candidate("spd", exclusive_group="tax")],
            {"exempt": 1400, "spd": 350},
            NONE,
            "spd",
            "exclusive_route",
            1050,
        ),
        (
            [Candidate(a) for a in "abc"] + [Candidate("p"), Candidate("d", ("p",))],
            {"a": 900, "b": 800, "c": 700, "p": 0, "d": 600},
            NONE,
            "d",
            "prerequisite_slot",
            900,
        ),
        (
            [Candidate(a) for a in "abcd"],
            {"a": 40, "b": 30, "c": 20, "d": 10},
            NONE,
            "d",
            "lower_value",
            10,
        ),
        (
            [Candidate("a"), Candidate("zero")],
            {"a": 10, "zero": 0},
            NONE,
            "zero",
            "adds_nothing",
            None,
        ),
        (
            [Candidate(a) for a in "abc"] + [Candidate("unknown")],
            {"a": 30, "b": 20, "c": 10},
            frozenset({"unknown"}),
            "unknown",
            "unknown_value",
            None,
        ),
    ],
)
def test_trade_off_reasons(candidates, values, unknown, entitlement, reason, difference):
    selection = select(candidates, NONE, additive(values, unknown))
    alternative = selection.alternatives[entitlement]
    assert alternative.reason == reason
    assert alternative.difference == difference
    assert set(alternative.versus) <= set(selection.plan)
    assert entitlement not in selection.plan
    if alternative.plan is not None:
        assert entitlement in alternative.plan
        assert frozenset(alternative.plan) in subsets(candidates, NONE)


def test_prerequisite_closure_over_three_slots_has_no_alternative():
    candidates = [
        Candidate("a"),
        Candidate("b", ("a",)),
        Candidate("c", ("b",)),
        Candidate("d", ("c",)),
    ]
    selection = select(candidates, NONE, additive(dict.fromkeys("abcd", 10)))
    alternative = selection.alternatives["d"]
    assert alternative.reason == "prerequisite_slot"
    assert alternative.plan is None and alternative.difference is None


def test_satisfied_prerequisite_does_not_explain_a_loss_as_a_slot():
    candidates = [Candidate(a) for a in "abc"] + [Candidate("d", ("awarded",))]
    selection = select(
        candidates,
        frozenset({"awarded"}),
        additive(dict(zip("abcd", [40, 30, 20, 10], strict=True))),
    )
    assert selection.alternatives["d"].reason == "lower_value"


def test_losing_interaction_uses_joint_values_and_the_same_cache():
    calls = []

    def value(actions, scenario):
        assert (actions, scenario) not in calls
        calls.append((actions, scenario))
        values = {"uc": 1000, "ctr": 300, "a": 200, "b": 150}
        total = sum(values[a] for a in actions)
        return Valuation(total - (250 if {"uc", "ctr"} <= actions else 0))

    selection = select([Candidate(a) for a in ["uc", "ctr", "a", "b"]], NONE, value)
    alternative = selection.alternatives["ctr"]
    assert selection.plan == ("uc", "a", "b")
    assert alternative.reason == "lower_value"
    assert alternative.plan == ("uc", "a", "ctr")
    assert alternative.difference == 100


def test_alternatives_keep_tie_breaks_and_zero_difference():
    candidates = [Candidate("a", evidence=3), Candidate("b"), Candidate("c", evidence=2)]
    selection = select(candidates, NONE, additive(dict.fromkeys("abc", 100)), max_actions=1)
    assert selection.plan == ("a",)
    assert selection.alternatives["b"].plan == ("b",)
    assert selection.alternatives["b"].difference == 0


def test_unknown_selected_side_makes_difference_null():
    # Unknown actions only fill spare slots; make it necessary to a valued action instead.
    candidates = [Candidate("a", ("unknown",)), Candidate("b"), Candidate("unknown")]
    selection = select(candidates, NONE, additive({"a": 20, "b": 10}, frozenset({"unknown"})), 2)
    assert set(selection.plan) == {"unknown", "a"}
    assert selection.alternatives["b"].difference is None


def test_adds_nothing_means_on_top_of_the_selected_plan():
    def value(actions, _scenario):
        total = sum({"a": 100, "b": 90, "c": 80}[a] for a in actions - {"d"})
        return Valuation(total + (30 if "d" in actions and "a" not in actions else 0))

    selection = select([Candidate(a) for a in "abcd"], NONE, value)
    assert selection.plan == ("a", "b", "c")
    assert selection.alternatives["d"].reason == "adds_nothing"
    assert selection.alternatives["d"].difference == 70


def test_zero_prerequisite_that_unlocks_value_is_not_adds_nothing():
    candidates = [Candidate(a) for a in "abc"] + [Candidate("p"), Candidate("d", ("p",))]
    selection = select(
        candidates, NONE, additive(dict(zip("abcdp", [100, 90, 80, 10, 0], strict=True)))
    )
    assert selection.alternatives["p"].reason == "lower_value"


# Each reason code drives its own user-facing template, so pin the branch and the order in
# which reasons are tried: exclusive, unknown, adds nothing, prerequisite slot, lower value.
@pytest.mark.parametrize(
    ("candidates", "values", "unknown", "satisfied", "entitlement", "reason"),
    [
        pytest.param(
            [Candidate("a", exclusive_group="g"), Candidate("u", exclusive_group="g")],
            {"a": 10},
            frozenset({"u"}),
            NONE,
            "u",
            "exclusive_route",
            id="exclusive-beats-unknown",
        ),
        pytest.param(
            [Candidate(a) for a in "abc"] + [Candidate("u")],
            {"a": 30, "b": 20, "c": 10, "u": 0},
            frozenset({"u"}),
            NONE,
            "u",
            "unknown_value",
            id="unknown-beats-adds-nothing",
        ),
        pytest.param(
            [Candidate("a"), Candidate("p"), Candidate("d", ("p",))],
            {"a": 10, "p": 0, "d": 0},
            NONE,
            NONE,
            "d",
            "adds_nothing",
            id="adds-nothing-wherever-it-fits-beats-prerequisite-slot",
        ),
        pytest.param(
            [Candidate("a"), Candidate("d", ("awarded",))],
            {"a": 10, "d": 0},
            NONE,
            frozenset({"awarded"}),
            "d",
            "adds_nothing",
            id="adds-nothing-on-top-with-a-satisfied-prerequisite",
        ),
        pytest.param(
            [Candidate("a"), Candidate("b"), Candidate("p"), Candidate("d", ("p",))],
            {"a": 30, "b": 20, "p": 0, "d": 15},
            NONE,
            NONE,
            "d",
            "prerequisite_slot",
            id="prerequisite-costs-a-slot-worth-more",
        ),
        pytest.param(
            [
                Candidate("a"),
                Candidate("b"),
                Candidate("c"),
                Candidate("p"),
                Candidate("d", ("p",)),
            ],
            {"a": 10, "b": 10, "c": 10, "p": 10, "d": 10},
            NONE,
            NONE,
            "d",
            "lower_value",
            id="prerequisite-tie-is-lower-value-not-a-slot",
        ),
    ],
)
def test_reason_precedence(candidates, values, unknown, satisfied, entitlement, reason):
    selection = select(candidates, satisfied, additive(values, unknown, {"d": {"p"}}), 3)
    assert entitlement not in selection.plan
    assert selection.alternatives[entitlement].reason == reason


def test_adds_nothing_wherever_it_fits_has_no_plan_or_versus():
    candidates = [Candidate("a"), Candidate("p"), Candidate("d", ("p",))]
    alternative = select(candidates, NONE, additive({"a": 10, "p": 0, "d": 0})).alternatives["d"]
    # Before, a prerequisite with no contributing plan read as "no sequence fits".
    assert alternative.reason == "adds_nothing"
    assert alternative.plan is None and alternative.versus == ()


def test_prerequisite_slot_with_no_feasible_plan_only_when_the_closure_is_too_long():
    candidates = [Candidate("a"), Candidate("b", ("a",)), Candidate("c", ("b",))]
    values = additive(dict.fromkeys("abc", 10))
    assert select(candidates, NONE, values, 2).alternatives["c"].reason == "prerequisite_slot"
    assert select(candidates, NONE, values, 2).alternatives["c"].plan is None
    assert select(candidates, NONE, values, 3).plan == ("a", "b", "c")


def counting(value):
    calls = set()

    def counted(actions, scenario):
        calls.add((actions, scenario))
        return value(actions, scenario)

    return counted, calls


@pytest.mark.parametrize("max_actions", [1, 2, 3, 4])
@pytest.mark.parametrize("n", [0, 1, 4, 6, 8])
def test_valuations_stay_within_the_documented_bound(n, max_actions):
    # A prerequisite chain plus a free action exercises both explanation subsets.
    ids = [f"a{i}" for i in range(n)]
    candidates = [Candidate(a, (ids[i - 1],) if 0 < i < n - 1 else ()) for i, a in enumerate(ids)]
    value, calls = counting(additive({a: 10 * (i + 1) for i, a in enumerate(ids)}))
    select(candidates, NONE, value, max_actions)
    assert len(calls) <= valuation_bound(n, max_actions)


def test_six_independent_actions_with_three_slots_value_each_subset_once_per_scenario():
    candidates = [Candidate(c) for c in "abcdef"]
    value, calls = counting(additive(dict(zip("abcdef", range(10, 70, 10), strict=True))))
    select(candidates, NONE, value)
    # 42 feasible subsets in 3 scenarios. Each of the three left out adds one on-top
    # subset, valued only in the low scenario because it already adds value there.
    assert len(calls) == 3 * 42 + 3
    assert valuation_bound(6) == 162


@pytest.mark.parametrize(
    ("max_actions", "plan", "reason"),
    [
        (3, ("x", "a", "b"), "prerequisite_slot"),  # the chain needs four slots
        (4, ("a", "b", "c", "d"), "lower_value"),  # x now loses on value alone
    ],
)
def test_slot_limit_changes_the_plan_and_the_reason(max_actions, plan, reason):
    candidates = [
        Candidate("a"),
        Candidate("b", ("a",)),
        Candidate("c", ("b",)),
        Candidate("d", ("c",)),
        Candidate("x"),
    ]
    value = additive(
        {"a": 1, "b": 1, "c": 1, "d": 100, "x": 50},
        needs={"b": {"a"}, "c": {"b"}, "d": {"c"}},
    )
    selection = select(candidates, NONE, value, max_actions)
    assert selection.plan == plan
    left_out = "d" if max_actions == 3 else "x"
    alternative = selection.alternatives[left_out]
    assert alternative.reason == reason
    if alternative.plan is not None:
        assert len(alternative.plan) <= max_actions
