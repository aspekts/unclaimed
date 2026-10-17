# 0008: Python for all backend services

Status: accepted by Marcus, 17 October 2026. Refines ADR 0001's single deployable and ADR 0002's local adapter.

## Decision

All backend code is Python 3.13 in the single `services/` project. That covers the decision and integration layers, source adapters, manifest types, build scripts and their tests. Tooling: `uv` with a committed `uv.lock`, FastAPI/uvicorn for HTTP, `jsonschema` validation directly against `api/openapi.yaml`, Ruff for lint/format and pytest. PolicyEngine is an optional pinned extra. The frontend stays a separate application whose only backend dependency is the OpenAPI contract over HTTP/JSON.

## Context and rationale

`policyengine-uk` is a Python package. Running it in-process is the only way to meet the local-first, consent-gated design without a network hop or subprocess bridge. One language keeps a single toolchain, lock file, CI job and set of types for the whole backend. Reviewers read one idiom across adapters and orchestration. Kay's first adapter and manifest types were TypeScript; they were ported to Python with equivalent tests (`services/integration/manifest.py`, `services/integration/adapters/gov_uk_freshness.py`).

## Consequences and alternatives

New backend code, including Kay's non-PE adapters and rule loading, is written in Python. A TypeScript or other backend module needs a superseding ADR. Shared shapes live once: public wire shapes in OpenAPI, internal manifest types in `integration/manifest.py`. Frontend language and framework are unaffected and remain Abdu and Sophina's decision. Frontend code must not import backend modules or reimplement backend types beyond what OpenAPI defines.

Alternatives rejected: a TypeScript backend calling hosted PolicyEngine, which ADR 0007 disables until versions match and consent is reviewed; a TypeScript backend with a Python subprocess, which adds a process boundary, serialisation and two toolchains; a mixed backend, which duplicates types, tests and CI for no product benefit.
