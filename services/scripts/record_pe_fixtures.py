"""Record synthetic PolicyEngine fixtures with the pinned local model, network disabled.

    uv run --extra policyengine python scripts/record_pe_fixtures.py

Requests pass through the adapter's own metadata validation. Outputs are model
estimates from a supplied regression, not legal award determinations or oracles.
"""

from __future__ import annotations

import hashlib
import json
import socket
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def _no_network(*_args, **_kwargs):
    raise RuntimeError("network access is disabled while recording fixtures")


socket.create_connection = _no_network
socket.socket.connect = _no_network

from decision import profiles  # noqa: E402
from decision.assessment import Dependencies, plan_requests  # noqa: E402
from decision.rules import standin  # noqa: E402
from integration.policyengine import CalculationRequest, LocalProvider, load_snapshot  # noqa: E402
from integration.policyengine.metadata import DATA_DIR  # noqa: E402
from integration.policyengine.providers import FIXTURE_SCHEMA  # noqa: E402
from integration.sources.standins import SyntheticBandBills, SyntheticOffers  # noqa: E402

PERIOD = "2026"
GLASGOW = {"region": {PERIOD: "SCOTLAND"}, "local_authority": {PERIOD: "GLASGOW_CITY"}}
CLAIM_FLAGS = {
    "would_claim_uc": {PERIOD: True},
    "would_claim_child_benefit": {PERIOD: True},
    "would_claim_council_tax_reduction": {PERIOD: True},
}
# £1,400 band B is illustrative, not the official 2026/27 Glasgow band-B bill.
ILLUSTRATIVE_BILL = {"council_tax": {PERIOD: 1400}, "council_tax_band": {PERIOD: "B"}}


def _alex(benunit_extra: dict) -> dict:
    return {
        "people": {
            "alex": {
                "age": {PERIOD: 20},
                "employment_income": {PERIOD: 6000},
                "current_education": {PERIOD: "TERTIARY"},
            }
        },
        "benunits": {"alex_unit": {"members": ["alex"], **CLAIM_FLAGS, **benunit_extra}},
        "households": {
            "flat": {"members": ["alex"], **GLASGOW, "rent": {PERIOD: 5400}, **ILLUSTRATIVE_BILL}
        },
    }


CASES = {
    "jamie-2026": (
        "Jamie supplied regression: age 24, £14,000 earnings, child 3, Glasgow, rent £7,200, "
        "illustrative £1,400 band B, claim flags true. Supplied observations: UC ~£10,241, "
        "Child Benefit ~£1,407, SCP ~£1,466, CTR £0.",
        {
            "people": {
                "jamie": {
                    "age": {PERIOD: 24},
                    "employment_income": {PERIOD: 14000},
                    "would_claim_scp": {PERIOD: True},
                },
                "child": {"age": {PERIOD: 3}, "would_claim_scp": {PERIOD: True}},
            },
            "benunits": {"family": {"members": ["jamie", "child"], **CLAIM_FLAGS}},
            "households": {
                "home": {
                    "members": ["jamie", "child"],
                    **GLASGOW,
                    "rent": {PERIOD: 7200},
                    **ILLUSTRATIVE_BILL,
                }
            },
        },
    ),
    "alex-raw-2026": (
        "Alex rent-inclusive student diagnostic WITHOUT gates: age 20, TERTIARY, £6,000 "
        "earnings, rent £5,400. Expected spurious UC (~£6,163 supplied). Demonstrates why "
        "student gates must run before calculation; not an input plan to use.",
        _alex({}),
    ),
    "alex-uc-gate-only-2026": (
        "Alex diagnostic with only is_uc_eligible=false. A spurious CTR award remains, so a "
        "UC-only gate is insufficient; CTR exclusion must be enforced in the input plan "
        "(pinned model has no CTR eligibility input). The supplied ~£787 used an unrecorded "
        "bill; this recording uses the illustrative £1,400 band B, so amounts differ.",
        _alex({"is_uc_eligible": {PERIOD: False}}),
    ),
    "alex-uc-gate-maidstone-2026": (
        "Region diagnostic: alex-uc-gate-only with local_authority=MAIDSTONE but region=SCOTLAND. "
        "CTR must equal the Glasgow recording, showing region selects the scheme. Production "
        "always sends GLASGOW_CITY.",
        {
            **_alex({"is_uc_eligible": {PERIOD: False}}),
            "households": {
                "flat": {
                    "members": ["alex"],
                    **GLASGOW,
                    "local_authority": {PERIOD: "MAIDSTONE"},
                    "rent": {PERIOD: 5400},
                    **ILLUSTRATIVE_BILL,
                }
            },
        },
    ),
}
OUTPUTS = {
    "jamie-2026": (
        "universal_credit",
        "child_benefit",
        "scottish_child_payment",
        "council_tax_reduction",
        "council_tax_reduction_scheme_supported",
    ),
    "alex-raw-2026": ("universal_credit", "council_tax_reduction"),
    "alex-uc-gate-only-2026": ("universal_credit", "council_tax_reduction"),
    "alex-uc-gate-maidstone-2026": ("universal_credit", "council_tax_reduction"),
}


def profile_requests(snapshot) -> dict[str, tuple[str, CalculationRequest]]:
    """The batched requests each bundled profile's assessment sends, built by the API's planner.

    Profiles that need no model run (every PE claim gated out) have no recording.
    """
    deps = Dependencies(
        LocalProvider(snapshot), standin.load(), SyntheticBandBills(), SyntheticOffers()
    )
    requests = {}
    for name in profiles.PROFILES:
        batches = plan_requests(profiles.request(name), deps)
        for index, request in enumerate(batches):
            description = (
                f"Assessment batch {index + 1} of {len(batches)} for the synthetic '{name}' "
                "profile: one household per take-up/liability scenario sharing one input "
                "signature, gates applied before calculation. Model estimates with "
                "illustrative inputs, not award oracles."
            )
            suffix = f"-{index + 1}" if len(batches) > 1 else ""
            requests[f"assessment-{name}{suffix}-2026"] = (description, request)
    return requests


def with_placeholders(situation: dict, outputs: tuple[str, ...], snapshot) -> dict:
    """Add null output placeholders on their owning entities (valid request shape)."""
    groups = {"person": "people", "benunit": "benunits", "household": "households"}
    situation = json.loads(json.dumps(situation))
    for name in outputs:
        group = groups[snapshot.variables[name]["entity"]]
        for body in situation[group].values():
            body[name] = {PERIOD: None}
    return situation


def main() -> None:
    snapshot = load_snapshot()
    # Record with the reference policyengine_uk.Simulation path, never the reused system.
    provider = LocalProvider(snapshot, reuse_system=False)
    started = time.perf_counter()
    provider.warm()
    import_seconds = time.perf_counter() - started

    manifest_path = DATA_DIR / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    fixture_dir = DATA_DIR / "fixtures"
    fixture_dir.mkdir(exist_ok=True)
    entries, timings = [], {"import_seconds": round(import_seconds, 3)}
    requests = {
        name: (
            description,
            CalculationRequest(
                with_placeholders(situation, OUTPUTS[name], snapshot), PERIOD, OUTPUTS[name]
            ),
        )
        for name, (description, situation) in CASES.items()
    } | profile_requests(snapshot)
    for name, (description, request) in requests.items():
        before = time.perf_counter()
        result = provider.calculate(request)
        timings[name] = round(time.perf_counter() - before, 3)
        fixture = {
            "schema": FIXTURE_SCHEMA,
            "label": "synthetic",
            "description": description,
            "recorded_at": datetime.now(UTC).replace(microsecond=0).isoformat(),
            "provider": result.provider,
            "model_version": result.model_version,
            "metadata_sha256": result.metadata_sha256,
            "request": {
                "situation": request.situation,
                "period": request.period,
                "outputs": list(request.outputs),
            },
            "outputs": result.outputs,
        }
        path = fixture_dir / f"{name}.json"
        path.write_text(json.dumps(fixture, indent=2) + "\n")
        entries.append(
            {
                "path": f"fixtures/{path.name}",
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "request_key": request.key(),
            }
        )
        print(name, len(json.dumps(result.outputs)), "bytes of outputs")
    manifest["fixtures"] = entries
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({"seconds": timings}, indent=2))


if __name__ == "__main__":
    main()
