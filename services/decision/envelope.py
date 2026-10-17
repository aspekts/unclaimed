"""The six-field response envelope and the declared error mapping."""

from __future__ import annotations

from enum import StrEnum
from importlib.metadata import PackageNotFoundError, version
from typing import Any

from fastapi.responses import JSONResponse

from decision.contract import Detail

NO_STORE = {"Cache-Control": "no-store"}
GENERIC_MESSAGE = "Request could not be completed."


def engine_version() -> str | None:
    try:
        return version("unclaimed-services")
    except PackageNotFoundError:
        # Running from source without an installed project (uv package = false).
        return "0.1.0"


class Code(StrEnum):
    INVALID_REQUEST = "INVALID_REQUEST"
    NOT_FOUND = "NOT_FOUND"
    UNSUPPORTED_MEDIA_TYPE = "UNSUPPORTED_MEDIA_TYPE"
    PAYLOAD_TOO_LARGE = "PAYLOAD_TOO_LARGE"
    RATE_LIMITED = "RATE_LIMITED"
    UNAVAILABLE = "UNAVAILABLE"
    INTERNAL_ERROR = "INTERNAL_ERROR"
    ADAPTER_ERROR = "ADAPTER_ERROR"
    SOURCE_UNAVAILABLE = "SOURCE_UNAVAILABLE"
    RULE_CONFLICT = "RULE_CONFLICT"


class ApiError(Exception):
    """A fatal request failure rendered as an ErrorEnvelope with data=null."""

    def __init__(
        self,
        status: int,
        code: Code,
        details: list[Detail] | None = None,
        headers: dict[str, str] | None = None,
    ):
        super().__init__(code.value)
        self.status = status
        self.code = code
        self.details = details or []
        self.headers = headers or {}


def error(code: Code, message: str = GENERIC_MESSAGE, details=()) -> dict[str, Any]:
    return {"code": code.value, "message": message, "details": [d.as_dict() for d in details]}


def envelope(
    data: Any,
    *,
    errors: list[dict[str, Any]] | None = None,
    degraded: bool,
    provenance: list[dict[str, Any]] | None = None,
    snapshot_id: str | None = None,
) -> dict[str, Any]:
    errors = errors or []
    if errors and not degraded:
        raise ValueError("errors require degraded=true (OpenAPI envelope invariant)")
    return {
        "data": data,
        "errors": errors,
        "degraded": degraded,
        "provenance": provenance or [],
        "engine_version": engine_version(),
        "snapshot_id": snapshot_id,
    }


def respond(body: dict[str, Any], status: int = 200, headers=None) -> JSONResponse:
    return JSONResponse(body, status_code=status, headers={**NO_STORE, **(headers or {})})


def error_response(exc: ApiError) -> JSONResponse:
    # Only unavailability is degraded; a rejected request says nothing about evidence.
    body = {
        "data": None,
        "errors": [error(exc.code, details=exc.details)],
        "degraded": exc.status == 503,
        "provenance": [],
        "engine_version": engine_version(),
        "snapshot_id": None,
    }
    return respond(body, exc.status, exc.headers)
