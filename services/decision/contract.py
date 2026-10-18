"""Load api/openapi.yaml and validate payloads against its component schemas.

The OpenAPI document is the single source of truth: no parallel Pydantic models.
Validation messages are generated here, never copied from jsonschema, because
jsonschema messages echo the offending instance (a household value).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import ValidationError
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

CONTRACT_PATH = Path(__file__).resolve().parents[2] / "api" / "openapi.yaml"
_URI = "urn:unclaimed:openapi"
MAX_DETAILS = 20

# Fixed, value-free messages per failing keyword.
_MESSAGES = {
    "additionalProperties": "contains a property that is not allowed",
    "required": "is missing a required property",
    "type": "has the wrong type",
    "enum": "is not one of the allowed values",
    "const": "is not the allowed value",
    "pattern": "does not match the required format",
    "format": "does not match the required format",
    "minimum": "is below the minimum",
    "maximum": "is above the maximum",
    "minItems": "has too few items",
    "maxItems": "has too many items",
    "maxLength": "is too long",
    "minLength": "is too short",
    "oneOf": "has the wrong type",
}


@dataclass(frozen=True)
class Detail:
    path: str
    message: str

    def as_dict(self) -> dict[str, str]:
        return {"path": self.path, "message": self.message}


@cache
def spec() -> dict[str, Any]:
    # The contract is JSON-formatted YAML 1.2, so the stdlib parser suffices.
    return json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))


@cache
def _registry() -> Registry:
    return Registry().with_resource(_URI, Resource.from_contents(spec(), DRAFT202012))


@cache
def validator(schema_name: str) -> Draft202012Validator:
    if schema_name not in spec()["components"]["schemas"]:
        raise KeyError(schema_name)
    return Draft202012Validator(
        {"$ref": f"{_URI}#/components/schemas/{schema_name}"},
        registry=_registry(),
        format_checker=FormatChecker(),
    )


def json_pointer(parts) -> str:
    return "/" + "/".join(str(p) for p in parts) if parts else "/"


def _detail(error: ValidationError) -> Detail:
    path = list(error.absolute_path)
    if error.validator == "required":
        # The missing name comes from the schema, not the request, so it is safe to name.
        missing = [n for n in error.validator_value if n not in (error.instance or {})]
        if missing:
            path.append(missing[0])
            return Detail(json_pointer(path), "is required")
    return Detail(json_pointer(path), _MESSAGES.get(error.validator, "is invalid"))


def schema_errors(schema_name: str, instance: Any) -> list[Detail]:
    """Return sorted, de-duplicated, redacted details; empty when valid."""
    details = {_detail(e) for e in validator(schema_name).iter_errors(instance)}
    return sorted(details, key=lambda d: (d.path, d.message))[:MAX_DETAILS]


def operation(path: str, method: str) -> dict[str, Any]:
    return spec()["paths"][path][method]


def response_example(path: str, method: str, status: int, name: str | None = None) -> Any:
    content = operation(path, method)["responses"][str(status)]["content"]["application/json"]
    if name is not None:
        return content["examples"][name]["value"]
    return content["example"]


def request_example(path: str, method: str) -> Any:
    return operation(path, method)["requestBody"]["content"]["application/json"]["example"]


def response_schema_name(path: str, method: str, status: int) -> str:
    content = operation(path, method)["responses"][str(status)]["content"]["application/json"]
    return content["schema"]["$ref"].rsplit("/", 1)[1]


def contract_version() -> str:
    return spec()["info"]["version"]
