"""Request parsing and validation: transport (400/413/415) then schema and cross-field (422).

Every message is fixed text; paths point into the request but never carry its values.
"""

from __future__ import annotations

import json
from typing import Any

from fastapi import Request

from decision.answers import REGISTRY
from decision.catalogue import ENTITLEMENT_IDS
from decision.contract import MAX_DETAILS, Detail, schema_errors
from decision.envelope import ApiError, Code

MAX_BODY_BYTES = 64 * 1024
ADULT_AGE = 16


async def read_json(request: Request) -> Any:
    media_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if media_type != "application/json":
        raise ApiError(415, Code.UNSUPPORTED_MEDIA_TYPE)
    declared = request.headers.get("content-length")
    if declared is not None and not declared.isdigit():
        raise ApiError(400, Code.INVALID_REQUEST)
    if declared is not None and int(declared) > MAX_BODY_BYTES:
        raise ApiError(413, Code.PAYLOAD_TOO_LARGE)
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > MAX_BODY_BYTES:
            raise ApiError(413, Code.PAYLOAD_TOO_LARGE)
    try:
        return json.loads(body, object_pairs_hook=_reject_duplicate_keys, parse_constant=_reject)
    except (ValueError, RecursionError):
        raise ApiError(400, Code.INVALID_REQUEST) from None


def _reject_duplicate_keys(pairs):
    keys = [k for k, _ in pairs]
    if len(keys) != len(set(keys)):
        raise ValueError("duplicate key")
    return dict(pairs)


def _reject(_constant):
    raise ValueError("NaN and Infinity are not JSON")


def reject_query(request: Request) -> None:
    """GET routes accept no parameters, so household facts cannot leak into URLs or logs."""
    if request.url.query:
        raise ApiError(400, Code.INVALID_REQUEST)


def validate_body(schema_name: str, body: Any, cross_field: bool = True) -> dict[str, Any]:
    """Schema then, for fact-carrying requests, cross-field validation."""
    details = schema_errors(schema_name, body)
    if not details and cross_field:
        details = sorted(set(_cross_field(body)), key=lambda d: (d.path, d.message))[:MAX_DETAILS]
    if details:
        raise ApiError(422, Code.INVALID_REQUEST, details)
    return body


def _cross_field(body: dict[str, Any]) -> list[Detail]:
    facts = body["facts"]
    details: list[Detail] = []
    details += _people(facts["people"])
    details += _unique_known(
        facts.get("already_claimed_ids", []),
        "/facts/already_claimed_ids",
        ENTITLEMENT_IDS,
        "is not a known entitlement",
    )
    answers = facts.get("answers", [])
    details += _answers(answers)
    answered = {a["question_id"] for a in answers}
    skipped = body.get("skipped_question_ids", [])
    details += _unique_known(skipped, "/skipped_question_ids", REGISTRY, "is not a known question")
    details += [
        Detail(f"/skipped_question_ids/{i}", "was also answered")
        for i, qid in enumerate(skipped)
        if qid in answered
    ]
    details += _benefit_awards(facts)
    details += _council_tax(facts)
    details += _bus_travel(facts)
    if not details:
        details += _contradictions(facts)
        details += _legacy_conflicts(facts)
    if "earnings_scenarios_annual_pence" in body:
        # Stretch capability (B5). Unsupported requests are rejected, never ignored.
        details.append(Detail("/earnings_scenarios_annual_pence", "is not supported yet"))
    return details


def _people(people: list[dict[str, Any]]) -> list[Detail]:
    details: list[Detail] = []
    seen: set[str] = set()
    for i, person in enumerate(people):
        if person["id"] in seen:
            details.append(Detail(f"/facts/people/{i}/id", "duplicates another person"))
        seen.add(person["id"])
        relationship = person["relationship_to_applicant"]
        if relationship in {"self", "partner"} and person["age"] < ADULT_AGE:
            details.append(Detail(f"/facts/people/{i}/age", "is inconsistent with relationship"))
    selves = sum(p["relationship_to_applicant"] == "self" for p in people)
    if selves != 1:
        details.append(Detail("/facts/people", "must contain exactly one self"))
    if sum(p["relationship_to_applicant"] == "partner" for p in people) > 1:
        details.append(Detail("/facts/people", "must contain at most one partner"))
    return details


def _unique_known(ids: list[str], path: str, known, unknown_message: str) -> list[Detail]:
    details: list[Detail] = []
    seen: set[str] = set()
    for i, item in enumerate(ids):
        if item in seen:
            details.append(Detail(f"{path}/{i}", "is a duplicate"))
        elif item not in known:
            details.append(Detail(f"{path}/{i}", unknown_message))
        seen.add(item)
    return details


def _answers(answers: list[dict[str, Any]]) -> list[Detail]:
    details = _unique_known(
        [a["question_id"] for a in answers], "/facts/answers", REGISTRY, "is not a known question"
    )
    for i, answer in enumerate(answers):
        answer_type = REGISTRY.get(answer["question_id"])
        if answer_type and not answer_type.accepts(answer["value"]):
            details.append(Detail(f"/facts/answers/{i}/value", "has the wrong type or range"))
    return details


def _ordered_dates(path: str, body: dict[str, Any], start: str, end: str) -> list[Detail]:
    # ISO calendar dates compare correctly as strings once the schema has checked the format.
    if body.get(start) and body.get(end) and body[start] > body[end]:
        return [Detail(f"{path}/{end}", "is before the start date")]
    return []


def _benefit_awards(facts: dict[str, Any]) -> list[Detail]:
    """Q5 award records (docs/prd/facts-contract.md#benefit-specific-awards)."""
    relationships = {p["id"]: p["relationship_to_applicant"] for p in facts["people"]}
    claimed = set(facts.get("already_claimed_ids", []))
    details: list[Detail] = []
    seen: set[tuple[str, str | None]] = set()
    for i, award in enumerate(facts.get("benefit_awards", [])):
        path = f"/facts/benefit_awards/{i}"
        entitlement, person = award["entitlement_id"], award.get("person_id")
        if (entitlement, person) in seen:
            details.append(Detail(path, "is a duplicate"))
        seen.add((entitlement, person))
        if entitlement == "scottish-child-payment":
            if person is None:
                details.append(Detail(f"{path}/person_id", "is required"))
            elif relationships.get(person) != "child":
                details.append(Detail(f"{path}/person_id", "must reference a child"))
        elif person is not None:
            details.append(Detail(f"{path}/person_id", "is not allowed for this entitlement"))
        if award.get("current_annual_pence") and award["status"] != "awarded":
            details.append(Detail(f"{path}/current_annual_pence", "requires status awarded"))
        details += _ordered_dates(path, award, "effective_from", "effective_to")
        if award["status"] == "not_awarded" and entitlement in claimed:
            details.append(Detail(f"{path}/status", "contradicts already_claimed_ids"))
    return details


def _council_tax(facts: dict[str, Any]) -> list[Detail]:
    council_tax = facts.get("council_tax") or {}
    path = "/facts/council_tax"
    details = _ordered_dates(path, council_tax, "liability_from", "liability_to")
    gross = facts.get("council_tax_annual_pence")
    for name in ("current_bill_annual_pence", "current_ctr_annual_pence"):
        value = council_tax.get(name)
        if value is not None and gross is not None and value > gross:
            details.append(Detail(f"{path}/{name}", "exceeds council_tax_annual_pence"))
    if council_tax.get("existing_route") == "exempt" and council_tax.get(
        "current_bill_annual_pence"
    ):
        details.append(Detail(f"{path}/current_bill_annual_pence", "contradicts an exemption"))
    if council_tax.get("liable") is False and council_tax.get("current_bill_annual_pence"):
        details.append(Detail(f"{path}/current_bill_annual_pence", "contradicts liable"))
    ctr = council_tax.get("current_ctr_annual_pence")
    for i, award in enumerate(facts.get("benefit_awards", [])):
        amount = award.get("current_annual_pence")
        is_ctr = award["entitlement_id"] == "council-tax-reduction"
        if is_ctr and None not in (ctr, amount) and amount != ctr:
            details.append(
                Detail(
                    f"/facts/benefit_awards/{i}/current_annual_pence",
                    "contradicts facts.council_tax",
                )
            )
    return details


def _bus_travel(facts: dict[str, Any]) -> list[Detail]:
    people = {p["id"] for p in facts["people"]}
    details: list[Detail] = []
    seen: set[str] = set()
    for i, entry in enumerate(facts.get("bus_travel", [])):
        if entry["person_id"] in seen:
            details.append(Detail(f"/facts/bus_travel/{i}/person_id", "is a duplicate"))
        elif entry["person_id"] not in people:
            details.append(
                Detail(f"/facts/bus_travel/{i}/person_id", "does not reference a person")
            )
        seen.add(entry["person_id"])
    for i, award in enumerate(facts.get("benefit_awards", [])):
        if award.get("person_id") is not None and award["person_id"] not in people:
            details.append(
                Detail(f"/facts/benefit_awards/{i}/person_id", "does not reference a person")
            )
    return details


# Legacy registry answers and the Q5 objects describe the same facts. Both may be sent only
# when they agree; there is one source of truth per fact.
_BROADBAND_LEGACY = {
    "broadband-current-monthly-pence": "current_monthly_pence",
    "broadband-exit-cost-pence": "exit_cost_pence",
    "broadband-provider-id": "provider_id",
}


def _legacy_conflicts(facts: dict[str, Any]) -> list[Detail]:
    answers = {a["question_id"]: (i, a["value"]) for i, a in enumerate(facts.get("answers", []))}
    details: list[Detail] = []
    broadband = facts.get("broadband") or {}
    for question_id, field in _BROADBAND_LEGACY.items():
        index, value = answers.get(question_id, (None, None))
        if None not in (value, broadband.get(field)) and value != broadband[field]:
            details.append(Detail(f"/facts/answers/{index}/value", "contradicts facts.broadband"))
    index, spend = answers.get("bus-eligible-spend-annual-pence", (None, None))
    if spend is not None and any(
        e.get("eligible_spend_annual_pence") is not None for e in facts.get("bus_travel", [])
    ):
        # A household figure cannot be split between people without inventing an allocation.
        details.append(Detail(f"/facts/answers/{index}/value", "contradicts facts.bus_travel"))
    awards = {a["entitlement_id"]: a["status"] for a in facts.get("benefit_awards", [])}
    _, awarded = answers.get("qualifying-benefit-awarded", (None, None))
    index, benefit = answers.get("qualifying-benefit-id", (None, None))
    if benefit in awards and awarded is not None and awarded != (awards[benefit] == "awarded"):
        details.append(Detail(f"/facts/answers/{index}/value", "contradicts facts.benefit_awards"))
    return details


def _contradictions(facts: dict[str, Any]) -> list[Detail]:
    answers = {a["question_id"]: (i, a["value"]) for i, a in enumerate(facts.get("answers", []))}
    people = facts["people"]
    details: list[Detail] = []
    index, all_students = answers.get("all-occupants-full-time-students", (None, None))
    if all_students is True and any(p.get("full_time_student") is False for p in people):
        details.append(Detail(f"/facts/answers/{index}/value", "contradicts facts.people"))
    index, counted = answers.get("non-disregarded-adult-count", (None, None))
    adults = sum(p["age"] >= 18 for p in people)
    if counted is not None and counted > adults:
        details.append(Detail(f"/facts/answers/{index}/value", "exceeds the number of adults"))
    return details
