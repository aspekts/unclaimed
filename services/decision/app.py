"""Public HTTP API. Run from services/: uv run uvicorn decision.app:app --port 8000

Routes, statuses and bodies follow api/openapi.yaml; FastAPI's generated schema and
docs are disabled so the hand-written contract stays the only description.
"""

from __future__ import annotations

import re
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, Request
from starlette.exceptions import HTTPException

from decision import mocks
from decision.envelope import ApiError, Code, envelope, error_response, respond
from decision.validation import read_json, reject_query, validate_body
from integration.policyengine import AdapterError, CalculationProvider, make_provider

RULE_ID = re.compile(r"[a-z0-9-]{1,80}")


def create_app(provider: CalculationProvider | None = None) -> FastAPI:
    provider = provider or make_provider()

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        # Preload the local model (~20s cold) so the first request stays within budget.
        # A failure leaves the API up; health reports the provider as unavailable/stale.
        if hasattr(provider, "warm"):
            with suppress(AdapterError):
                provider.warm()
        yield

    app = FastAPI(
        title="Unclaimed API", openapi_url=None, docs_url=None, redoc_url=None, lifespan=lifespan
    )
    app.state.provider = provider

    @app.exception_handler(ApiError)
    async def api_error(_request: Request, exc: ApiError):
        return error_response(exc)

    @app.exception_handler(HTTPException)
    async def http_error(_request: Request, exc: HTTPException):
        # Unknown paths and methods still get the envelope and no-store.
        if exc.status_code == 404:
            return error_response(ApiError(404, Code.NOT_FOUND))
        return error_response(ApiError(exc.status_code, Code.INVALID_REQUEST))

    @app.exception_handler(Exception)
    async def unexpected(_request: Request, _exc: Exception):
        # Never expose stack traces or provider text.
        return error_response(ApiError(500, Code.INTERNAL_ERROR))

    @app.post("/v1/assessments")
    async def assess(request: Request):
        body = validate_body("AssessmentRequest", await read_json(request))
        return respond(mocks.assess(body))

    @app.post("/v1/questions/next")
    async def next_question(request: Request):
        body = validate_body("QuestionRequest", await read_json(request))
        return respond(mocks.next_question(body))

    @app.get("/v1/entitlements")
    async def list_entitlements(request: Request):
        reject_query(request)
        return respond(mocks.entitlements())

    @app.get("/v1/rules/{rule_id}")
    async def get_rule(request: Request, rule_id: str):
        reject_query(request)
        if not RULE_ID.fullmatch(rule_id):
            raise ApiError(400, Code.INVALID_REQUEST)
        return respond(mocks.rule(rule_id))

    @app.get("/v1/sources/health")
    async def source_health(request: Request):
        reject_query(request)
        sources = [app.state.provider.health().as_source()]
        # Evidence-based (ADR 0007 Q7): no available, verified calculation source yet.
        degraded = any(s["status"] != "available" for s in sources)
        return respond(envelope({"sources": sources}, degraded=degraded))

    return app


app = create_app()
