# syntax=docker/dockerfile:1
# Unclaimed API. Build from the repository root, because the service reads api/openapi.yaml
# and data/ at runtime:  docker build -f services/Dockerfile .
# Manual onboarding needs genuine calculations; samples still replay recorded fixtures.
FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:0.12 /uv /usr/local/bin/uv

ENV PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/app/.venv

WORKDIR /app/services
COPY services/pyproject.toml services/uv.lock services/.python-version ./
RUN uv sync --locked --no-dev --extra policyengine

COPY api /app/api
COPY data /app/data
COPY services /app/services

RUN useradd --system --uid 10001 --no-create-home unclaimed
USER unclaimed

# Set UNCLAIMED_HOST=:: where the network is IPv6 (Railway private networking); uvicorn
# binds one address family. No access log: access logs record URLs. Every other
# UNCLAIMED_* setting keeps the app's own default unless set.
ENV PATH=/app/.venv/bin:$PATH \
    UNCLAIMED_PE_PROVIDER=local \
    UNCLAIMED_HOST=0.0.0.0 \
    PORT=8000
EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn decision.app:app --host \"$UNCLAIMED_HOST\" --port \"$PORT\" --no-access-log"]
