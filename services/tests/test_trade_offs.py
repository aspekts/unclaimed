"""Trade-off explanation templates (ADR 0012): exact wording per reason and tie-break."""

from __future__ import annotations

import pytest

from decision.portfolio import Alternative, Candidate, Valuation, select
from decision.trade_offs import explanation, order

NONE = frozenset()


@pytest.mark.parametrize(
    ("alternative", "text"),
    [
        (
            Alternative("exclusive_route", ("x",), ("y",), 1_050),
            "Y can't be combined with X. "
            "The selected plan is estimated to be worth £10.50 more in the first year.",
        ),
        (
            Alternative("prerequisite_slot", ("x",), ("p", "y"), 123_456),
            "Y needs a prerequisite action first. Fitting both would displace X. "
            "The selected plan is estimated to be worth £1,234.56 more in the first year.",
        ),
        (
            Alternative("prerequisite_slot", ("x",), None, None),
            "Y needs a prerequisite action first. "
            "No feasible prerequisite sequence fits in the three-action plan.",
        ),
        (
            Alternative("unknown_value", (), ("y",), None),
            "Y has an unknown value and did not get a slot in this plan.",
        ),
        (
            Alternative("adds_nothing", (), ("y",), 70),
            "Y adds no estimated saving on top of the selected plan in any scenario, and no "
            "other action needs it. "
            "The selected plan is estimated to be worth £0.70 more in the first year.",
        ),
        (
            Alternative("adds_nothing", (), None, None),
            "No plan of up to three actions gains any estimated saving from Y.",
        ),
        (
            Alternative("lower_value", ("x",), ("y",), 10),
            "The best plan including Y loses out to X. "
            "The selected plan is estimated to be worth £0.10 more in the first year.",
        ),
        (
            Alternative("lower_value", ("x",), ("y",), None),
            "The best plan including Y loses out to X. "
            "The first-year difference cannot be estimated.",
        ),
    ],
)
def test_templates(alternative, text):
    assert explanation(alternative, "Y", [v.upper() for v in alternative.versus]) == text


def values(pence):
    def value(actions, _scenario):
        return Valuation(sum(pence[a] for a in actions))

    return value


@pytest.mark.parametrize(
    ("candidates", "tie_break", "because"),
    [
        (
            [Candidate("a", evidence=3), Candidate("b")],
            "evidence",
            "the evidence for its actions is stronger",
        ),
        (
            [Candidate("a", effort_lower=1), Candidate("b", effort_lower=5)],
            "effort",
            "its actions need less effort",
        ),
        (
            [Candidate("a"), Candidate("b")],
            "id_order",
            "everything else is equal, so a fixed order of entitlement IDs decides",
        ),
    ],
)
def test_a_value_tie_names_the_rank_component_that_settled_it(candidates, tie_break, because):
    selection = select(candidates, NONE, values({"a": 100, "b": 100}), max_actions=1)
    alternative = selection.alternatives["b"]
    assert (alternative.reason, alternative.difference) == ("lower_value", 0)
    assert alternative.tie_break == tie_break
    assert explanation(alternative, "B", ["A"]) == (
        f"The best plan including B has the same estimated base value. "
        f"The selected plan wins because {because}."
    )


def test_a_tie_won_by_more_actions_says_so():
    # u adds nothing in the base scenario but can in the high one, so it fills a slot at no
    # base cost; x overlaps a fully and shares u's group, so its best plan is x alone.
    def value(actions, scenario):
        return Valuation(
            (10 if actions & {"a", "x"} else 0)
            + (5 if "u" in actions and scenario == "high" else 0)
        )

    candidates = [
        Candidate("a"),
        Candidate("x", exclusive_group="g"),
        Candidate("u", exclusive_group="g"),
    ]
    selection = select(candidates, NONE, value, max_actions=2)
    alternative = selection.alternatives["x"]
    assert set(selection.plan) == {"a", "u"} and alternative.plan == ("x",)
    assert (alternative.difference, alternative.tie_break) == (0, "more_actions")
    assert explanation(alternative, "X", ["U"]) == (
        "X can't be combined with U. The selected plan wins because it includes more actions."
    )


def test_order_puts_unknown_differences_last_then_ids():
    rows = [
        {"entitlement_id": "c", "base_difference_first_year_pence": None},
        {"entitlement_id": "b", "base_difference_first_year_pence": 5},
        {"entitlement_id": "a", "base_difference_first_year_pence": 5},
        {"entitlement_id": "d", "base_difference_first_year_pence": 0},
    ]
    assert [r["entitlement_id"] for r in sorted(rows, key=order)] == ["d", "a", "b", "c"]
