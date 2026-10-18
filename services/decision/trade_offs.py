"""Trade-off explanation templates and response order (ADR 0012).

Deterministic plain-English templates over `decision.portfolio.Alternative`: no AI, and
nothing from the household except entitlement names and pence differences. Estimates only.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from decision.portfolio import Alternative, TieBreak

# Why the selected plan beat an equal-value plan, by the rank component that settled it.
TIE_BREAK_TEXT: dict[TieBreak, str] = {
    "more_actions": "it includes more actions",
    "evidence": "the evidence for its actions is stronger",
    "effort": "its actions need less effort",
    "id_order": "everything else is equal, so a fixed order of entitlement IDs decides",
}
ZERO_LIABILITY = (
    "{name} adds no estimated saving because the exemption leaves no council tax payable."
)


def order(row: dict[str, Any]) -> tuple[bool, int, str]:
    """Response order: known base differences ascending, unknown last, then entitlement ID."""
    difference = row["base_difference_first_year_pence"]
    return (difference is None, difference or 0, row["entitlement_id"])


def explanation(alternative: Alternative, name: str, versus: Sequence[str]) -> str:
    """Template for one left-out candidate; `versus` are the selected actions' names."""
    against = ", ".join(versus)
    comparison = _comparison(alternative)
    if alternative.reason == "exclusive_route":
        return f"{name} can't be combined with {against}." + comparison
    if alternative.reason == "prerequisite_slot":
        if alternative.plan is None:
            return (
                f"{name} needs a prerequisite action first. No feasible prerequisite sequence "
                "fits in the three-action plan."
            )
        return (
            f"{name} needs a prerequisite action first. Fitting both would displace {against}."
            + comparison
        )
    if alternative.reason == "unknown_value":
        return f"{name} has an unknown value and did not get a slot in this plan."
    if alternative.reason == "adds_nothing":
        if alternative.plan is None:
            return f"No plan of up to three actions gains any estimated saving from {name}."
        return (
            f"{name} adds no estimated saving on top of the selected plan in any scenario, "
            "and no other action needs it." + comparison
        )
    if alternative.difference == 0:
        return f"The best plan including {name} has the same estimated base value." + comparison
    return f"The best plan including {name} loses out to {against}." + comparison


def _comparison(alternative: Alternative) -> str:
    difference = alternative.difference
    if difference is None:
        return " The first-year difference cannot be estimated."
    if difference == 0 and alternative.tie_break is not None:
        return f" The selected plan wins because {TIE_BREAK_TEXT[alternative.tie_break]}."
    money = f"£{difference // 100:,}.{difference % 100:02d}"
    return f" The selected plan is estimated to be worth {money} more in the first year."
