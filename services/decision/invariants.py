"""Assessment invariants the OpenAPI schema cannot express (see info.description).

A test-time gate, not a request-time check: the golden cases, the six persona groups and
every consumer fixture must pass it, and no route calls it. The engine builds responses to
satisfy these rules (every unselected candidate gets an alternative from
`decision.portfolio.select`), so a violation is an engine defect caught in CI, never a
household outcome to degrade at runtime. Messages are fixed text with JSON paths, so they
are safe to surface in tests and logs.
"""

from __future__ import annotations

import json
from functools import cache
from pathlib import Path
from typing import Any

from decision.contract import Detail
from decision.evidence import degraded
from decision.rules.loader import RULES_DIR

FINANCIAL_PRODUCTS = {"lifetime-isa", "help-to-save"}


@cache
def action_graph_ids(rule_pack_version: str, rules_dir: Path = RULES_DIR) -> frozenset[str]:
    """Entitlement IDs in the named pack's action graph; empty if the pack is not listed.

    Read from the pack data, so adding an entitlement to a pack extends the graph here too.
    """
    manifest = json.loads((rules_dir / "manifest.json").read_text())
    entry = next((p for p in manifest["packs"] if p["version"] == rule_pack_version), None)
    if entry is None:
        return frozenset()
    pack = json.loads((rules_dir / entry["path"]).read_text())
    return frozenset(e["id"] for e in pack["entitlements"])


def assessment_errors(body: dict[str, Any], candidate_ids: set[str] | None = None) -> list[Detail]:
    """Invariant violations in an assessment envelope.

    `candidate_ids` are the pre-selection candidates, which the response does not carry;
    tests pass them to check that every unselected candidate is disclosed exactly once.
    """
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
    omitted = data["omitted_entitlement_ids"]
    trade_offs = data["trade_offs"]
    losing = [t["entitlement_id"] for t in trade_offs]
    if (
        len(losing) != len(set(losing))
        or len(omitted) != len(set(omitted))
        or set(losing) & (set(omitted) | set(rank))
        or set(omitted) & set(rank)
    ):
        details.append(
            Detail("/data/trade_offs", "plan, trade-offs and omissions must be disjoint")
        )
    if candidate_ids is not None and candidate_ids - set(rank) != (
        (set(losing) | set(omitted)) & candidate_ids
    ):
        details.append(Detail("/data/trade_offs", "every unselected candidate must be disclosed"))
    graph = action_graph_ids(data["rule_pack_version"]) if trade_offs else frozenset()
    for i, trade_off in enumerate(trade_offs):
        path = f"/data/trade_offs/{i}"
        if trade_off["entitlement_id"] not in graph:
            details.append(Detail(f"{path}/entitlement_id", "must be in the action graph"))
        if not set(trade_off["versus_entitlement_ids"]) <= set(rank):
            details.append(Detail(f"{path}/versus_entitlement_ids", "must be selected actions"))
        alternative = trade_off["best_plan_with_it"]
        difference = trade_off["base_difference_first_year_pence"]
        if difference is not None and (difference < 0 or alternative is None):
            details.append(Detail(f"{path}/base_difference_first_year_pence", "invalid difference"))
        if alternative is not None and (
            trade_off["entitlement_id"] not in alternative
            or len(alternative) > 3
            or len(alternative) != len(set(alternative))
            or not set(alternative) <= graph
        ):
            details.append(Detail(f"{path}/best_plan_with_it", "invalid alternative plan"))
    ordered = sorted(
        trade_offs,
        key=lambda t: (
            t["base_difference_first_year_pence"] is None,
            t["base_difference_first_year_pence"] or 0,
            t["entitlement_id"],
        ),
    )
    if ordered != trade_offs:
        details.append(
            Detail("/data/trade_offs", "must be ordered by difference then entitlement ID")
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
