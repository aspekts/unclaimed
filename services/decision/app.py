"""Public HTTP API. Run from services/: uv run uvicorn decision.app:app --port 8000

Routes, statuses, bodies and interactive docs follow api/openapi.yaml. The committed
contract stays the only schema; FastAPI's inferred schema is not used.
"""

from __future__ import annotations

import json
import logging
import re
from contextlib import asynccontextmanager, suppress
from copy import deepcopy
from dataclasses import replace

from fastapi import FastAPI, Request
from fastapi.openapi.docs import get_redoc_html, get_swagger_ui_html
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse, Response
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from decision import assessment, contract, evidence, profiles, public_rules, questions, wiring
from decision.contract import Detail
from decision.envelope import NO_STORE, ApiError, Code, envelope, error, error_response, respond
from decision.rate_limit import RateLimiter, RateLimitMiddleware
from decision.validation import read_json, reject_query, validate_body
from integration.health import aggregate
from integration.policyengine import AdapterError, CalculationProvider, LocalProvider, make_provider
from integration.sources.types import CouncilResolver, SourceError

RULE_ID = re.compile(r"[a-z0-9-]{1,80}")
logger = logging.getLogger(__name__)


# Built once, so the last-resort 500 needs nothing that could itself fail.
_FALLBACK_500 = json.dumps(
    {
        "data": None,
        "errors": [error(Code.INTERNAL_ERROR)],
        "degraded": False,
        "provenance": [],
        "engine_version": None,
        "snapshot_id": None,
    }
).encode()


class ContainErrors:
    """Answer an unhandled exception with the 500 envelope and log only its type.

    Starlette re-raises after its 500 handler so the server can log the traceback, and an
    exception message (from the model, say) may carry household values (ADR 0003). Nothing
    escapes: if the envelope cannot be built, a prebuilt one is sent instead.
    """

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        started = False

        async def tracked(message: Message) -> None:
            nonlocal started
            started = started or message["type"] == "http.response.start"
            await send(message)

        try:
            await self.app(scope, receive, tracked)
        except Exception as exc:
            with suppress(Exception):
                logger.error("unhandled %s", type(exc).__name__)
            if started:
                return  # too late for a body; the server closes the connection
            try:
                response = error_response(ApiError(500, Code.INTERNAL_ERROR))
            except Exception:
                response = Response(_FALLBACK_500, 500, NO_STORE, "application/json")
            with suppress(Exception):  # e.g. the client has gone
                await response(scope, receive, send)


def create_app(
    provider: CalculationProvider | None = None,
    deps: assessment.Dependencies | None = None,
    resolver: CouncilResolver | None = None,
    limiter: RateLimiter | None = None,
) -> FastAPI:
    # Real sources by default (decision.wiring); tests pass synthetic pieces explicitly.
    provider = provider or make_provider()
    deps = deps or wiring.dependencies(provider)
    # Production uses the local model for arbitrary confirmed facts. Bundled examples
    # remain recorded synthetic calculations, independent of user-generated entity IDs.
    sample_deps = (
        replace(deps, provider=make_provider("fixture"))
        if isinstance(deps.provider, LocalProvider)
        else deps
    )
    resolver = resolver or wiring.resolver()
    # Limits come from the environment unless a caller (tests) supplies its own.
    limiter = limiter or RateLimiter()
    # httpx logs each outbound URL at INFO, and the postcodes.io URL holds the postcode;
    # httpcore logs connection detail at DEBUG. Warnings go through logging, not stderr.
    for name in ("httpx", "httpcore"):
        logging.getLogger(name).setLevel(logging.WARNING)
    logging.captureWarnings(True)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        # Preload the local model (~3s cold, ADR 0009) so the first request stays within budget.
        # A failure leaves the API up; health reports the provider as unavailable/stale.
        if hasattr(provider, "warm"):
            with suppress(AdapterError):
                provider.warm()
        yield

    app = FastAPI(
        title="Unclaimed API", openapi_url=None, docs_url=None, redoc_url=None, lifespan=lifespan
    )
    app.state.provider = provider
    app.state.deps = deps
    # Every path, unknown ones included, is limited before any handler reads the body.
    app.add_middleware(RateLimitMiddleware, limiter=limiter)
    app.add_middleware(ContainErrors)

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
        # Fallback only: ContainErrors answers every unhandled exception first. Kept so a
        # future middleware above it still gets the envelope, not Starlette's plain text.
        # Never expose stack traces or provider text.
        return error_response(ApiError(500, Code.INTERNAL_ERROR))

    def canonical_openapi():
        document = deepcopy(contract.spec())
        # Relative to the schema URL: /v1 locally, /api/v1 through the web proxy.
        # Do not mutate the shared contract used by request/response validation.
        document["servers"] = [{"url": ".", "description": "Current API"}]
        return document

    app.openapi = canonical_openapi

    @app.get("/openapi.json", include_in_schema=False)
    async def openapi_document():
        return JSONResponse(app.openapi(), headers=NO_STORE)

    @app.get("/docs", include_in_schema=False)
    async def swagger_docs():
        response = get_swagger_ui_html(
            openapi_url="openapi.json",
            title="Unclaimed API · Swagger UI",
            swagger_ui_parameters={"validatorUrl": None},
        )
        response.headers.update(NO_STORE)
        return response

    @app.get("/redoc", include_in_schema=False)
    async def redoc_docs():
        response = get_redoc_html(
            openapi_url="openapi.json", title="Unclaimed API · ReDoc", with_google_fonts=False
        )
        response.headers.update(NO_STORE)
        return response

    @app.post("/v1/assessments")
    async def assess(request: Request):
        body = validate_body("AssessmentRequest", await read_json(request))
        _offline_profile(body)
        # Blocking work (the model, up to its budget) runs in the threadpool, not the event loop.
        selected = sample_deps if body["mode"] == "offline_demo" else deps
        return respond(await run_in_threadpool(assessment.assess, body, selected))

    @app.post("/v1/questions/next")
    async def next_question(request: Request):
        body = validate_body("QuestionRequest", await read_json(request))
        _offline_profile(body)
        return respond(await run_in_threadpool(questions.next_question, body, deps))

    @app.post("/v1/councils/resolve")
    async def resolve_council(request: Request):
        # The postcode is used once and dropped: never logged, stored or echoed.
        body = validate_body("CouncilResolveRequest", await read_json(request), cross_field=False)
        try:
            resolution = await run_in_threadpool(resolver.resolve, body["postcode"])
        except SourceError:
            data = {"council": "UNKNOWN", "supported": False, "manual_selection_required": True}
            return respond(envelope(data, errors=[error(Code.SOURCE_UNAVAILABLE)], degraded=True))
        supported = resolution.council == "GLASGOW_CITY"
        data = {
            "council": resolution.council,
            "supported": supported,
            "manual_selection_required": not supported,
        }
        sources = [resolution.source]
        return respond(envelope(data, degraded=evidence.degraded(sources), provenance=sources))

    @app.get("/v1/entitlements")
    async def list_entitlements(request: Request):
        reject_query(request)
        return respond(public_rules.entitlements(deps.rules))

    @app.get("/v1/rules/{rule_id}")
    async def get_rule(request: Request, rule_id: str):
        reject_query(request)
        if not RULE_ID.fullmatch(rule_id):
            raise ApiError(400, Code.INVALID_REQUEST)
        return respond(public_rules.rule(deps.rules, rule_id))

    @app.get("/v1/sources/health")
    async def source_health(request: Request):
        reject_query(request)
        # Roles stay internal; integration.health decides what counts towards `degraded`.
        sources, degraded = aggregate(
            [
                (app.state.provider.health().as_source(), "calculation_provider"),
                (deps.band_bills.health(), "decision_data"),
                (deps.offers.health(), "decision_data"),
                (resolver.health(), "decision_data"),
            ]
        )
        return respond(envelope({"sources": sources}, degraded=degraded))

    return app


def _offline_profile(body: dict) -> None:
    if body["mode"] == "offline_demo" and body["facts"] not in profiles.bundled_facts():
        raise ApiError(
            422, Code.INVALID_REQUEST, [Detail("/facts", "is not a bundled offline profile")]
        )


app = create_app()
