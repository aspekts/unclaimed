"""Time LocalProvider with and without a reused tax-benefit system, network disabled.

    uv run --extra policyengine python scripts/measure_pe.py [--runs 30] [--json]

Synthetic households from tests/test_pe_parity.py. Batches here are timing-only; a
batch is exact only when every household sets the same variables (see that test).
"""

from __future__ import annotations

import argparse
import json
import socket
import statistics
import sys
import time
from collections.abc import Callable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def _no_network(*_args, **_kwargs):
    raise RuntimeError("network access is disabled while measuring")


socket.create_connection = _no_network
socket.socket.connect = _no_network

from integration.policyengine import CalculationRequest, LocalProvider, load_snapshot  # noqa: E402
from tests.test_pe_parity import (  # noqa: E402
    ALL_OUTPUTS,
    PERIOD,
    batch,
    household,
    ten_person_household,
)


def _timed(call: Callable[[], object]) -> float:
    started = time.perf_counter()
    call()
    return time.perf_counter() - started


def _summary(samples: list[float]) -> dict[str, float]:
    ordered = sorted(samples)
    p95 = ordered[min(len(ordered) - 1, round(0.95 * (len(ordered) - 1)))]
    return {"p50": round(statistics.median(ordered), 4), "p95": round(p95, 4)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=int, default=30)
    parser.add_argument("--json", action="store_true", help="print JSON instead of a table")
    args = parser.parse_args()

    snapshot = load_snapshot()
    jamie = household([(24, 14000)], [3], rent=7200)
    single = CalculationRequest(jamie, PERIOD, ALL_OUTPUTS)
    # 30 households with one input signature, so the batch is also exact.
    households = {
        f"h{i}": household([(24, 1000 * i)], [3] if i % 2 else [], rent=(5400, 7200)[i % 2])
        for i in range(30)
    }
    batch_30 = CalculationRequest(batch(households), PERIOD, ALL_OUTPUTS)
    scenarios = {f"s{i}": ten_person_household() for i in range(30)}
    batch_300 = CalculationRequest(batch(scenarios), PERIOD, ALL_OUTPUTS)

    # Reused first, so its warm() carries the cold policyengine_uk import.
    reused = LocalProvider(snapshot, reuse_system=True)
    fresh = LocalProvider(snapshot, reuse_system=False)
    cold = {
        "reused_warm_s (import + system build)": _timed(reused.warm),
        "reused_first_request_s": _timed(lambda: reused.calculate(single)),
        "fresh_warm_s (import cached)": _timed(fresh.warm),
        "fresh_first_request_s": _timed(lambda: fresh.calculate(single)),
    }
    rows = {
        "fresh, 1 household": (fresh, single, 1),
        "reused, 1 household": (reused, single, 1),
        "reused, batch of 30 households": (reused, batch_30, 30),
        "reused, batch of 30 x 10-person (300 people)": (reused, batch_300, 30),
    }
    timings = {}
    for label, (provider, request, size) in rows.items():
        samples = [_timed(lambda p=provider, r=request: p.calculate(r)) for _ in range(args.runs)]
        stats = _summary(samples)
        stats["p50_per_household"] = round(stats["p50"] / size, 4)
        timings[label] = stats

    report = {
        "runs": args.runs,
        "cold_seconds": {k: round(v, 3) for k, v in cold.items()},
        "per_request_seconds": timings,
    }
    if args.json:
        print(json.dumps(report, indent=2))
        return
    print(f"Cold start (seconds), runs={args.runs}")
    for label, seconds in report["cold_seconds"].items():
        print(f"  {label:<42} {seconds:>8.3f}")
    print(f"\n{'per request (seconds)':<46} {'p50':>8} {'p95':>8} {'p50/hh':>8}")
    for label, stats in timings.items():
        print(
            f"{label:<46} {stats['p50']:>8.4f} {stats['p95']:>8.4f} "
            f"{stats['p50_per_household']:>8.4f}"
        )


if __name__ == "__main__":
    main()
