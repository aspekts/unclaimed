"""Labelled synthetic households: the offline-demo allowlist and the golden PE cases.

Jamie is the OpenAPI request example. The others exercise the mandatory student and
liability cases. None of them is a real person, and recorded outputs for them are model
estimates, not award oracles. The £1,400 bill is illustrative, not official band B.
"""

from __future__ import annotations

import copy
from typing import Any

from decision import contract
from decision.answers import NO_CTR_EXCEPTION

BILL = 140_000  # illustrative band B, council-tax component only


def _no(*question_ids: str) -> list[dict[str, Any]]:
    return [{"question_id": q, "value": False} for q in question_ids]


PROFILES: dict[str, dict[str, Any]] = {
    "jamie": contract.request_example("/v1/assessments", "post")["facts"],
    # All-student flat: both excluded from UC and CTR, home exempt from council tax.
    "alex-all-student-flat": {
        "council": "GLASGOW_CITY",
        "people": [
            {
                "id": "alex",
                "age": 20,
                "full_time_student": True,
                "employment_income_annual_pence": 600_000,
                "relationship_to_applicant": "self",
            },
            {
                "id": "sam",
                "age": 20,
                "full_time_student": True,
                "relationship_to_applicant": "other",
            },
        ],
        "rent_annual_pence": 540_000,
        "council_tax_annual_pence": BILL,
        "answers": _no(
            "student-dependent-child",
            "student-disability-exception",
            "other-student-uc-exception",
        )
        + [{"question_id": "student-ctr-other-exception", "value": NO_CTR_EXCEPTION}],
    },
    # Jamie with the official 2026/27 Glasgow band B charge instead of the illustrative bill.
    "jamie-band-b-2026-27": {
        "council": "GLASGOW_CITY",
        "people": [
            {
                "id": "jamie",
                "age": 24,
                "full_time_student": False,
                "employment_income_annual_pence": 1_400_000,
                "relationship_to_applicant": "self",
            },
            {"id": "child", "age": 3, "relationship_to_applicant": "child"},
        ],
        "rent_annual_pence": 720_000,
        "answers": [{"question_id": "council-tax-band", "value": "B"}],
    },
    # Alex before answering the exception questions: both worlds are modelled, nothing excluded.
    "alex-exceptions-unanswered": {
        "council": "GLASGOW_CITY",
        "people": [
            {
                "id": "alex",
                "age": 20,
                "full_time_student": True,
                "employment_income_annual_pence": 600_000,
                "relationship_to_applicant": "self",
            },
        ],
        "rent_annual_pence": 540_000,
        "council_tax_annual_pence": BILL,
    },
    # Student lone parent: exception gates pass; the home is still exempt, so CTR is zero.
    "morgan-student-lone-parent": {
        "council": "GLASGOW_CITY",
        "people": [
            {
                "id": "morgan",
                "age": 22,
                "full_time_student": True,
                "employment_income_annual_pence": 0,
                "relationship_to_applicant": "self",
            },
            {"id": "robin", "age": 2, "relationship_to_applicant": "child"},
        ],
        "rent_annual_pence": 600_000,
        "council_tax_annual_pence": BILL,
        "answers": [
            {"question_id": "student-dependent-child", "value": True},
            {"question_id": "student-funding-annual-pence", "value": 0},
        ],
    },
    # Mixed household: the student is disregarded, one counted adult gets the 25% discount,
    # and CTR is calculated only on the residual bill.
    "riley-mixed-household": {
        "council": "GLASGOW_CITY",
        "people": [
            {
                "id": "riley",
                "age": 30,
                "full_time_student": False,
                "employment_income_annual_pence": 1_000_000,
                "relationship_to_applicant": "self",
            },
            {
                "id": "casey",
                "age": 21,
                "full_time_student": True,
                "relationship_to_applicant": "other",
            },
        ],
        "rent_annual_pence": 600_000,
        "council_tax_annual_pence": BILL,
    },
}


def bundled_facts() -> list[dict[str, Any]]:
    return [copy.deepcopy(f) for f in PROFILES.values()]


def request(name: str, mode: str = "offline_demo") -> dict[str, Any]:
    return {
        "assessment_date": "2026-10-17",
        "mode": mode,
        "facts": copy.deepcopy(PROFILES[name]),
        "consent_hosted_calculation": False,
    }
