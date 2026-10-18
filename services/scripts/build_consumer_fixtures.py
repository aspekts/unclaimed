"""Regenerate the shared frontend fixtures in data/fixtures from the real pipeline.

    uv run python scripts/build_consumer_fixtures.py

Uses the recorded synthetic PE fixtures and the labelled stand-in rules, so amounts cannot
drift from the model and no figure is hand-written. CI fails if the files are stale.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402

from decision import profiles  # noqa: E402
from decision.app import create_app  # noqa: E402
from integration.policyengine import make_provider  # noqa: E402

FIXTURES = Path(__file__).resolve().parents[2] / "data" / "fixtures"
ASSESS = "/v1/assessments"

# file -> (provider, profile, mode)
GENERATED = {
    "jamie-response-full.json": ("fixture", "jamie", "offline_demo"),
    "jamie-band-b-response.json": ("fixture", "jamie-band-b-2026-27", "offline_demo"),
    "alex-response.json": ("fixture", "alex-all-student-flat", "offline_demo"),
    "jamie-response-pe-off.json": ("off", "jamie", "live"),
}


def build() -> dict[str, dict]:
    bodies = {}
    for name, (provider, profile, mode) in GENERATED.items():
        with TestClient(create_app(make_provider(provider))) as client:
            response = client.post(ASSESS, json=profiles.request(profile, mode))
        response.raise_for_status()
        bodies[name] = response.json()
    return bodies


def render(body: dict) -> str:
    return json.dumps(body, indent=2, ensure_ascii=False) + "\n"


def main() -> None:
    for name, body in build().items():
        (FIXTURES / name).write_text(render(body), encoding="utf-8", newline="\n")
        print("wrote", name)


if __name__ == "__main__":
    main()
