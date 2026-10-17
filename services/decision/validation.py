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


def validate_body(schema_name: str, body: Any) -> dict[str, Any]:
    details = schema_errors(schema_name, body)
    if not details:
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
    if not details:
        details += _contradictions(facts)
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
