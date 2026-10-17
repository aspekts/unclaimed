"""Time the HTTP API end to end through the in-process ASGI app, offline, for the PRD row.

    uv run --extra policyengine python scripts/measure_api.py [--runs 100] [--label "demo laptop"]

Cold start runs from this script's first line to the first assessment response: imports,
app construction, startup (which preloads the local PolicyEngine model) and one request.
It excludes interpreter boot and `uv run` start-up, and there is no socket or server
process. Then `--runs` distinct synthetic 10-person households go through
`POST /v1/assessments` one at a time via the in-process ASGI app (Starlette TestClient).
Default wiring otherwise (Glasgow draft pack, committed snapshots), with the synthetic
council resolver and network access disabled. Recorded
fixtures hold no 10-person households, so this needs the local provider and its extra.

Target (docs/prd/backend.md): p95 under 2 s locally, nothing over the 5 s deadline, on
named demo hardware. Record the printed machine block with the numbers.
"""

from __future__ import annotations

import time

PROCESS_START = time.perf_counter()

import argparse  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import platform  # noqa: E402
import random  # noqa: E402
import socket  # noqa: E402
import statistics  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
from importlib import metadata  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

P95_BUDGET_S, DEADLINE_S = 2.0, 5.0
PATH = "/v1/assessments"


def _no_network(*_args, **_kwargs):
    raise RuntimeError("network access is disabled while measuring")


socket.create_connection = _no_network
socket.socket.connect = _no_network


def household(rng: random.Random) -> dict:
    """Parents with five children, a full-time student adult child and two grandparents.

    The same shape as tests/test_pe_parity.py's ten-person case, with varied amounts so
    no two requests are identical.
    """
    people = [
        {
            "id": "parent0",
            "age": rng.randint(25, 50),
            "full_time_student": False,
            "employment_income_annual_pence": rng.randrange(0, 4_000_000, 100),
            "relationship_to_applicant": "self",
        },
        {
            "id": "parent1",
            "age": rng.randint(25, 50),
            "full_time_student": False,
            "employment_income_annual_pence": rng.randrange(0, 2_500_000, 100),
            "relationship_to_applicant": "partner",
        },
    ]
    for i, age in enumerate(sorted(rng.sample(range(17), 5))):
        people.append({"id": f"kid{i}", "age": age, "relationship_to_applicant": "child"})
    people.append(
        {
            "id": "student",
            "age": rng.randint(18, 22),
            "full_time_student": True,
            "employment_income_annual_pence": rng.randrange(0, 800_000, 100),
            "relationship_to_applicant": "other",
        }
    )
    for i in range(2):
        people.append(
            {"id": f"grand{i}", "age": rng.randint(66, 85), "relationship_to_applicant": "other"}
        )
    return {
        "assessment_date": "2026-10-17",
        "mode": "live",
        "facts": {
            "council": "GLASGOW_CITY",
            "people": people,
            "rent_annual_pence": rng.randrange(400_000, 1_400_000, 100),
            "council_tax_annual_pence": rng.randrange(120_000, 260_000, 100),
        },
    }


def _sysctl(name: str) -> str | None:
    try:
        return subprocess.run(
            ["sysctl", "-n", name], capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def machine(label: str | None) -> dict:
    cpu = _sysctl("machdep.cpu.brand_string")
    if cpu is None and Path("/proc/cpuinfo").exists():
        names = [
            line.split(":", 1)[1].strip()
            for line in Path("/proc/cpuinfo").read_text().splitlines()
            if line.startswith("model name")
        ]
        cpu = names[0] if names else None
    try:
        ram = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    except (ValueError, OSError, AttributeError):
        ram = int(_sysctl("hw.memsize") or 0) or None

    def version(package: str) -> str | None:
        try:
            return metadata.version(package)
        except metadata.PackageNotFoundError:
            return None

    return {
        "label": label,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "cpu": cpu or platform.processor() or None,
        "logical_cpus": os.cpu_count(),
        "ram_gib": round(ram / 2**30, 1) if ram else None,
        "python": platform.python_version(),
        "policyengine_uk": version("policyengine-uk"),
        "fastapi": version("fastapi"),
    }


def _summary(samples: list[float]) -> dict[str, float]:
    ordered = sorted(samples)
    p95 = ordered[min(len(ordered) - 1, round(0.95 * (len(ordered) - 1)))]
    return {
        "p50": round(statistics.median(ordered), 4),
        "p95": round(p95, 4),
        "max": round(ordered[-1], 4),
    }


def _check(response) -> None:
    body = response.json()
    if response.status_code != 200 or any(e["code"] == "ADAPTER_ERROR" for e in body["errors"]):
        codes = [e["code"] for e in body["errors"]]
        raise SystemExit(f"assessment failed ({response.status_code} {codes}); timing is void")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=int, default=100)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--label", help="named hardware, e.g. 'demo laptop (Marcus)'")
    parser.add_argument("--json", action="store_true", help="print JSON instead of a table")
    args = parser.parse_args()

    os.environ.setdefault("UNCLAIMED_PE_PROVIDER", "local")
    os.environ.setdefault("UNCLAIMED_PE_REUSE_SYSTEM", "1")
    if os.environ["UNCLAIMED_PE_PROVIDER"] != "local":
        raise SystemExit("measure the local provider: recorded fixtures have no 10-person cases")
    try:
        import policyengine_uk  # noqa: F401
    except ImportError:
        raise SystemExit("needs the extra: uv run --extra policyengine python ...") from None
    import_pe_s = time.perf_counter() - PROCESS_START

    from fastapi.testclient import TestClient

    from decision.app import create_app
    from decision.rate_limit import RateLimitConfig, RateLimiter
    from integration.policyengine import make_provider
    from integration.sources.standins import SyntheticCouncilResolver

    rng = random.Random(args.seed)
    first, requests = household(rng), [household(rng) for _ in range(args.runs)]

    app = create_app(
        make_provider(),
        resolver=SyntheticCouncilResolver(),  # offline; assessments do not resolve postcodes
        limiter=RateLimiter(RateLimitConfig.disabled()),  # 100 requests exceed the default
    )
    app_built_s = time.perf_counter() - PROCESS_START
    with TestClient(app, raise_server_exceptions=True) as client:  # runs startup: PE warm
        started_s = time.perf_counter() - PROCESS_START
        response = client.post(PATH, json=first)
        cold_s = time.perf_counter() - PROCESS_START
        _check(response)
        samples = []
        for body in requests:
            began = time.perf_counter()
            response = client.post(PATH, json=body)
            samples.append(time.perf_counter() - began)
            _check(response)

    stats = _summary(samples)
    report = {
        "machine": machine(args.label),
        "runs": args.runs,
        "household_size": 10,
        "cold_seconds": {
            "imports incl. policyengine_uk": round(import_pe_s, 3),
            "app built": round(app_built_s, 3),
            "startup done (model warm)": round(started_s, 3),
            "first response (cold start)": round(cold_s, 3),
            "first request alone": round(cold_s - started_s, 3),
        },
        "warm_request_seconds": stats,
        "target": {
            "p95_under_s": P95_BUDGET_S,
            "deadline_s": DEADLINE_S,
            "p95_met": stats["p95"] < P95_BUDGET_S,
            "deadline_met": stats["max"] < DEADLINE_S,
        },
    }
    if args.json:
        print(json.dumps(report, indent=2))
        return
    print("Machine")
    for key, value in report["machine"].items():
        print(f"  {key:<16} {value}")
    print(f"\nCold start, seconds since process start ({report['household_size']}-person request)")
    for label, seconds in report["cold_seconds"].items():
        print(f"  {label:<32} {seconds:>8.3f}")
    print(f"\nPOST {PATH}, {args.runs} warm synthetic 10-person households (seconds)")
    print(f"  {'p50':<6} {stats['p50']:>8.4f}\n  {'p95':<6} {stats['p95']:>8.4f}")
    print(f"  {'max':<6} {stats['max']:>8.4f}")
    target = report["target"]
    print(
        f"\nTarget: p95 < {P95_BUDGET_S:g} s {'met' if target['p95_met'] else 'MISSED'}; "
        f"max < {DEADLINE_S:g} s deadline {'met' if target['deadline_met'] else 'MISSED'}"
    )


if __name__ == "__main__":
    main()
