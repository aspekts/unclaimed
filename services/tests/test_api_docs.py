"""Interactive docs use the canonical contract and work behind the web API proxy."""

from copy import deepcopy
from urllib.parse import urljoin

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from openapi_spec_validator import validate

from decision import contract


def test_schema_serves_canonical_contract_without_mutating_it(client):
    original = deepcopy(contract.spec())
    response = client.get("/openapi.json")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    document = response.json()
    assert document == {**original, "servers": [{"url": ".", "description": "Current API"}]}
    validate(document)
    assert contract.spec() == original
    assert client.app.openapi() == document


@pytest.mark.parametrize("prefix", ["", "/api"])
@pytest.mark.parametrize("page", ["docs", "redoc"])
def test_documentation_resolves_schema_and_try_it_requests(client, prefix, page):
    app = FastAPI(openapi_url=None, docs_url=None, redoc_url=None)
    app.mount(prefix or "/", client.app)
    with TestClient(app) as browser:
        response = browser.get(f"{prefix}/{page}")
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/html")
        assert response.headers["cache-control"] == "no-store"
        assert "openapi.json" in response.text
        assert "http://localhost:8000" not in response.text
        schema_url = urljoin(str(response.url), "openapi.json")
        schema = browser.get(schema_url)
        assert schema.status_code == 200
        api_base = urljoin(schema_url, schema.json()["servers"][0]["url"])
        operation_url = f"{api_base.rstrip('/')}/v1/entitlements"
        result = browser.get(operation_url)
        assert result.status_code == 200
        assert result.json()["data"]
