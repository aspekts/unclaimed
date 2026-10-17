"""The contract document itself: OpenAPI 3.1 validity, examples and envelope shape."""

from __future__ import annotations

import pytest
from openapi_spec_validator import validate

from decision import contract

ENVELOPE_FIELDS = {"data", "errors", "degraded", "provenance", "engine_version", "snapshot_id"}


def _messages():
    for path, operations in contract.spec()["paths"].items():
        for method, operation in operations.items():
            if "requestBody" in operation:
                yield path, method, "request", operation["requestBody"]
            for status, response in operation["responses"].items():
                yield path, method, status, response


def _examples():
    for path, method, status, message in _messages():
        content = message["content"]["application/json"]
        schema = content["schema"]["$ref"].rsplit("/", 1)[1]
        examples = [("example", content["example"])] if "example" in content else []
        examples += [(name, e["value"]) for name, e in content.get("examples", {}).items()]
        for name, value in examples:
            yield pytest.param(schema, value, id=f"{method} {path} {status} {name}")


def test_openapi_document_is_valid():
    validate(contract.spec())


@pytest.mark.parametrize(("schema", "example"), list(_examples()))
def test_every_embedded_example_validates(schema, example):
    assert contract.schema_errors(schema, example) == []


def test_example_count_is_stable():
    # 45 at contract 0.3.0 (Q1 resolveCouncil added 10); update deliberately.
    assert len(list(_examples())) == 45


def test_every_response_uses_the_six_field_envelope():
    schemas = contract.spec()["components"]["schemas"]
    for path, method, status, message in _messages():
        if status == "request":
            continue
        envelope = schemas[contract.response_schema_name(path, method, int(status))]
        assert set(envelope["required"]) == ENVELOPE_FIELDS, (path, status)
        assert set(envelope["properties"]) == ENVELOPE_FIELDS, (path, status)
        assert "Cache-Control" in message["headers"], (path, status)


def test_every_internal_reference_resolves():
    def walk(value):
        if isinstance(value, dict):
            for key, child in value.items():
                if key == "$ref":
                    target = contract.spec()
                    for segment in child.removeprefix("#/").split("/"):
                        target = target[segment]
                else:
                    walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)

    walk(contract.spec())
