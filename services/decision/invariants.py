"""Assessment invariants the OpenAPI schema cannot express (see info.description).

Run on every assessment envelope we emit or publish as a consumer fixture. Messages are
fixed text with JSON paths, so they are safe to surface in tests and logs.
"""

from __future__ import annotations

from typing import Any

from decision.contract import Detail
from decision.evidence import degraded

FINANCIAL_PRODUCTS = {"lifetime-isa", "help-to-save"}


def assessment_errors(body: dict[str, Any]) -> list[Detail]:
    data = body.get("data")
    if data is None:
        return []
    details: list[Detail] = []
    evidence = data["sources"] + body["provenance"]
    if degraded(evidence) and not body["degraded"]:
        details.append(
            Detail(
                "/degraded",
                "must be true with synthetic, stale, conflicting or unverified evidence",
            )
        )
    source_ids = {s["id"] for s in data["sources"]}
    details += _ordered("/data/headline", data["headline"], "lower_pence", "upper_pence")
    actions = data["actions"]
    if sorted(a["rank"] for a in actions) != list(range(1, len(actions) + 1)):
        details.append(Detail("/data/actions", "ranks must be 1..n without gaps or repeats"))
    rank = {a["entitlement_id"]: a["rank"] for a in actions}
    for i, action in enumerate(actions):
        path = f"/data/actions/{i}"
        details += _ordered(f"{path}/value", action["value"], "lower_pence", "upper_pence")
        details += _ordered(
            f"{path}/effort_minutes_range", action["effort_minutes_range"], "lower", "upper"
        )
        if action["entitlement_id"] in FINANCIAL_PRODUCTS:
            details.append(Detail(f"{path}/entitlement_id", "financial products are never actions"))
        for j, source_id in enumerate(action["source_ids"]):
            if source_id not in source_ids:
                details.append(Detail(f"{path}/source_ids/{j}", "does not resolve to data.sources"))
        for j, prerequisite in enumerate(action["prerequisite_ids"]):
            if prerequisite in rank and rank[prerequisite] >= action["rank"]:
                details.append(Detail(f"{path}/prerequisite_ids/{j}", "must be ranked earlier"))
        if (
            not data["ranking"]["calibrated"]
            and action["expected_first_year_value_pence"] is not None
        ):
            details.append(
                Detail(f"{path}/expected_first_year_value_pence", "must be null when uncalibrated")
            )
    liability = data["council_tax_liability"]
    amounts = [
        liability[k]
        for k in ("baseline_annual_pence", "residual_before_ctr_annual_pence", "ctr_annual_pence")
    ]
    known = [a for a in amounts if a is not None]
    if known != sorted(known, reverse=True):
        details.append(Detail("/data/council_tax_liability", "relief cannot exceed liability"))
    return details


def _ordered(path: str, value: dict[str, Any], lower: str, upper: str) -> list[Detail]:
    if value[lower] is not None and value[upper] is not None and value[lower] > value[upper]:
        return [Detail(path, "lower bound exceeds upper bound")]
    return []
