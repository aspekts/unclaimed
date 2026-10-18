"""Measure question HTTP latency with no PE calls, using measure_api's ASGI approach.

    uv run python scripts/measure_questions.py [--runs 100]

Uses default rule/snapshot wiring and `--runs` distinct synthetic ten-person households,
then `--runs` Alex requests with open student exceptions, then `--runs` Alex requests
with every exception and the broadband spend answered (the longest replay before an
open question). Rate limiting is disabled.
tests/test_measure_questions.py runs one iteration in CI so the script cannot rot.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402

from decision import profiles  # noqa: E402
from decision.app import create_app  # noqa: E402
from decision.rate_limit import RateLimitConfig, RateLimiter  # noqa: E402
from integration.policyengine import make_provider  # noqa: E402
from integration.sources.standins import SyntheticCouncilResolver  # noqa: E402
from scripts.measure_api import _summary, household, machine  # noqa: E402

PATH = "/v1/questions/next"


def main(runs: int = 100) -> dict:
    rng = random.Random(2026)
    requests = [household(rng) for _ in range(runs)]
    alex = profiles.request("alex-all-student-flat", mode="live")
    alex.pop("consent_hosted_calculation")
    alex["facts"]["answers"] = []
    answered = profiles.request("alex-all-student-flat", mode="live")
    answered.pop("consent_hosted_calculation")
    answered["facts"]["answers"].append(
        {"question_id": "broadband-current-monthly-pence", "value": 3_000}
    )
    groups = {
        "ten_person": requests,
        "alex_open_exceptions": [alex] * runs,
        "alex_answered_replay": [answered] * runs,
    }
    provider = make_provider("fixture")
    app = create_app(
        provider,
        resolver=SyntheticCouncilResolver(),
        limiter=RateLimiter(RateLimitConfig.disabled()),
    )
    report = {"machine": machine("question-route focused timing"), "runs_per_group": runs}
    with patch.object(
        provider, "calculate", side_effect=AssertionError("PE forbidden")
    ) as calculate:
        with TestClient(app) as client:
            for name, bodies in groups.items():
                samples = []
                for body in bodies:
                    started = time.perf_counter()
                    response = client.post(PATH, json=body)
                    samples.append(time.perf_counter() - started)
                    response.raise_for_status()
                    result = response.json()
                    assert result["errors"] == []
                    assert result["data"]["question"]["decision_impact"] in {
                        "changes_plan",
                        "changes_amount",
                        "completes_evidence",
                    }
                report[name + "_seconds"] = _summary(samples)
        calculate.assert_not_called()
    report["pe_calls"] = 0
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=int, default=100)
    main(parser.parse_args().runs)
