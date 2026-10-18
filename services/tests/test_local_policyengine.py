"""Opt-in local model parity (needs the policyengine extra; ~20s cold start).

uv run --extra policyengine pytest -m policyengine
"""

from __future__ import annotations

import json
import socket

import pytest
from fastapi.testclient import TestClient

from decision import profiles
from decision.app import create_app
from integration.policyengine import LocalProvider, load_manifest, load_snapshot
from integration.policyengine.metadata import DATA_DIR
from integration.policyengine.providers import fixture_request
from integration.sources.standins import SyntheticCouncilResolver

pytestmark = pytest.mark.policyengine


@pytest.fixture(scope="module")
def provider():
    pytest.importorskip("policyengine_uk")
    local = LocalProvider(load_snapshot())
    local.warm()
    return local


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*_args, **_kwargs):
        raise RuntimeError("network disabled in local model tests")

    monkeypatch.setattr(socket, "create_connection", refuse)
    monkeypatch.setattr(socket.socket, "connect", refuse)


@pytest.mark.parametrize("entry", load_manifest()["fixtures"], ids=lambda e: e["path"])
def test_local_model_reproduces_recorded_fixture(provider, entry):
    fixture = json.loads((DATA_DIR / entry["path"]).read_text())
    result = provider.calculate(fixture_request(fixture))
    assert result.outputs == fixture["outputs"]
    assert result.metadata_sha256 == fixture["metadata_sha256"]
    assert provider.health().status == "available"


@pytest.mark.parametrize("savings", [None, 0])
def test_manual_onboarding_matches_sample_without_requiring_sample_ids(provider, savings):
    request = profiles.request("jamie")
    app = create_app(provider, resolver=SyntheticCouncilResolver())
    with TestClient(app) as client:
        sample = client.post("/v1/assessments", json=request).json()
        request["mode"] = "live"
        request["facts"]["people"][0]["id"] = "you"
        request["facts"]["people"][1]["id"] = "person_2"
        if savings is not None:
            request["facts"]["capital_pence"] = savings
        response = client.post("/v1/assessments", json=request)
    live = response.json()
    assert response.status_code == 200
    assert live["errors"] == sample["errors"] == []
    assert live["data"]["actions"] == sample["data"]["actions"]
    assert live["data"]["headline"] == sample["data"]["headline"]


def test_manual_income_change_is_calculated_instead_of_replaying_sample(provider):
    request = profiles.request("jamie", mode="live")
    request["facts"]["people"][0].update(id="you", employment_income_annual_pence=1_400_400)
    request["facts"]["people"][1]["id"] = "person_2"
    request["facts"]["capital_pence"] = 0
    app = create_app(provider, resolver=SyntheticCouncilResolver())
    with TestClient(app) as client:
        response = client.post("/v1/assessments", json=request)
        sample = client.post("/v1/assessments", json=profiles.request("jamie")).json()
    live = response.json()
    assert response.status_code == 200 and live["errors"] == []
    assert live["data"]["headline"] != sample["data"]["headline"]
    assert live["data"]["actions"][0]["entitlement_id"] == "universal-credit"
