"""B1 deterministic responses for frontend integration. Honest by construction.

No calculation runs yet (B2). Every response is degraded, carries no invented money and
either copies a synthetic OpenAPI example or reports the request's own baseline as unknown.
"""

from __future__ import annotations

import copy
from typing import Any

from decision import contract
from decision.catalogue import CORE_ENTITLEMENT_IDS
from decision.contract import Detail
from decision.envelope import ApiError, Code, envelope

ASSESS = ("/v1/assessments", "post")
QUESTIONS = ("/v1/questions/next", "post")
ENTITLEMENTS = ("/v1/entitlements", "get")
RULE = ("/v1/rules/{id}", "get")
B1_ASSUMPTION = (
    "Mock response (B1 skeleton): no calculations, reviewed snapshots or probability "
    "calibration exist yet, so no amounts or actions are shown."
)


def _example(operation: tuple[str, str], status: int = 200, name: str | None = None) -> dict:
    return copy.deepcopy(contract.response_example(*operation, status, name))


def _restamp(example: dict[str, Any]) -> dict[str, Any]:
    """Keep the example's data/evidence; set this build's engine version."""
    return envelope(
        example["data"],
        errors=example["errors"],
        degraded=example["degraded"],
        provenance=example["provenance"],
        snapshot_id=example["snapshot_id"],
    )


def bundled_profiles() -> list[dict[str, Any]]:
    """Labelled synthetic offline profiles: currently the OpenAPI Jamie example only."""
    return [contract.request_example(*ASSESS)["facts"]]


def assess(request: dict[str, Any]) -> dict[str, Any]:
    if request["mode"] == "offline_demo":
        if request["facts"] not in bundled_profiles():
            raise ApiError(
                422, Code.INVALID_REQUEST, [Detail("/facts", "is not a bundled offline profile")]
            )
        return _restamp(_example(ASSESS, name="jamie_design_only"))
    template = _example(ASSESS, name="jamie_design_only")["data"]
    data = {
        **template,
        "sources": [],
        "omitted_entitlement_ids": sorted(CORE_ENTITLEMENT_IDS),
        "ranking": {**template["ranking"], "assumptions": [B1_ASSUMPTION]},
        "council_tax_liability": {
            "baseline_annual_pence": request["facts"].get("council_tax_annual_pence"),
            "route": "unknown",
            "residual_before_ctr_annual_pence": None,
            "ctr_annual_pence": None,
        },
    }
    return envelope(data, degraded=True)


def next_question(request: dict[str, Any]) -> dict[str, Any]:
    example = _example(QUESTIONS)
    asked = example["data"]["question"]["id"]
    settled = {a["question_id"] for a in request["facts"].get("answers", [])}
    settled |= set(request.get("skipped_question_ids", []))
    if asked in settled:
        # Complete only for this mock's single question; real selection is B2.
        return envelope({"complete": True, "question": None}, degraded=True)
    return _restamp(example)


def entitlements() -> dict[str, Any]:
    return _restamp(_example(ENTITLEMENTS))


def rule(rule_id: str) -> dict[str, Any]:
    example = _example(RULE)
    if example["data"]["id"] != rule_id:
        raise ApiError(404, Code.NOT_FOUND)
    return _restamp(example)
