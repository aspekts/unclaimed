"""Opt-in local model parity (needs the policyengine extra; ~20s cold start).

uv run --extra policyengine pytest -m policyengine
"""

from __future__ import annotations

import json
import socket

import pytest

from integration.policyengine import LocalProvider, load_manifest, load_snapshot
from integration.policyengine.metadata import DATA_DIR
from integration.policyengine.providers import fixture_request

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
