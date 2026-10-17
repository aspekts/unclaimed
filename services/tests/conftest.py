from __future__ import annotations

import copy

import pytest
from fastapi.testclient import TestClient

from decision import contract
from decision.app import create_app
from integration.policyengine import make_provider

ROUTES = {
    "/v1/assessments": "post",
    "/v1/questions/next": "post",
    "/v1/entitlements": "get",
    "/v1/rules/{id}": "get",
    "/v1/sources/health": "get",
    "/v1/councils/resolve": "post",
}


@pytest.fixture
def client():
    with TestClient(create_app(make_provider("fixture")), raise_server_exceptions=False) as c:
        yield c


@pytest.fixture
def jamie_request():
    return copy.deepcopy(contract.request_example("/v1/assessments", "post"))


def assert_contract(response, template: str):
    """The status is declared for the route and the body matches its declared schema."""
    method = ROUTES[template]
    declared = contract.operation(template, method)["responses"]
    assert str(response.status_code) in declared, response.status_code
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["content-type"] == "application/json"
    schema = contract.response_schema_name(template, method, response.status_code)
    body = response.json()
    assert contract.schema_errors(schema, body) == []
    return body
