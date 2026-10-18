"""Assessments enforce the same relevance as questions, including for direct API callers."""

from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from decision import profiles
from decision.app import create_app
from integration.policyengine import make_provider


def assess(request):
    with TestClient(create_app(make_provider("off"))) as client:
        response = client.post("/v1/assessments", json=request)
    assert response.status_code == 200
    return response.json()["data"]


def test_stale_adult_count_cannot_override_an_exemption():
    request = profiles.request("alex-all-student-flat", "live")
    request["facts"]["people"][1].pop("full_time_student")
    request["facts"]["answers"] += [
        {"question_id": "all-occupants-full-time-students", "value": True},
        {"question_id": "non-disregarded-adult-count", "value": 2},
    ]
    clean = deepcopy(request)
    clean["facts"]["answers"] = [
        a for a in clean["facts"]["answers"] if a["question_id"] != "non-disregarded-adult-count"
    ]
    stale, expected = assess(request), assess(clean)
    assert stale["council_tax_liability"] == expected["council_tax_liability"]
    assert stale["council_tax_liability"]["residual_before_ctr_annual_pence"] == 0
    assert any("no longer apply" in note for note in stale["ranking"]["assumptions"])


@pytest.mark.parametrize("supplied", [0, 120_000, 140_000])
def test_explicit_bill_wins_over_a_stale_band(supplied):
    request = profiles.request("jamie-band-b-2026-27", "live")
    request["facts"]["council_tax_annual_pence"] = supplied
    data = assess(request)
    assert data["council_tax_liability"]["baseline_annual_pence"] == supplied
    assert any("no longer apply" in note for note in data["ranking"]["assumptions"])
