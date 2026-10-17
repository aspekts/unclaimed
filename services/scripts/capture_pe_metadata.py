"""Capture the pinned local PolicyEngine metadata subset and update the manifest.

Run from services/ with the optional extra (network not needed):

    uv run --extra policyengine python scripts/capture_pe_metadata.py \
        [--hosted-metadata PATH --hosted-specification PATH]

Hosted files are scratch captures of GET /uk/metadata and /specification. They are
compared and hashed but never committed: the hosted model is a different version.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from integration.policyengine import variables  # noqa: E402
from integration.policyengine.metadata import DATA_DIR, SNAPSHOT_SCHEMA  # noqa: E402

COMPARED_FIELDS = ("entity", "valueType", "definitionPeriod", "possibleValues")


def local_variables() -> dict[str, dict]:
    from policyengine_uk import CountryTaxBenefitSystem

    system = CountryTaxBenefitSystem()
    result = {}
    for name, variable in system.variables.items():
        entry = {
            "entity": variable.entity.key,
            "valueType": variable.value_type.__name__,
            "definitionPeriod": str(variable.definition_period),
            "label": variable.label,
            "isInputVariable": not variable.formulas,
        }
        if variable.value_type.__name__ == "Enum":
            entry["possibleValues"] = list(variable.possible_values._member_names_)
            entry["defaultValue"] = variable.default_value.name
        result[name] = entry
    return result


def hosted_variables(path: Path) -> dict[str, dict]:
    document = json.loads(path.read_text())
    result = {}
    for name, variable in document["result"]["variables"].items():
        entry = {k: variable[k] for k in ("entity", "valueType", "definitionPeriod")}
        if "possibleValues" in variable:
            entry["possibleValues"] = [v["value"] for v in variable["possibleValues"]]
        result[name] = entry
    return result


def fingerprint(model: dict[str, dict], names=None) -> str:
    names = sorted(names if names is not None else model)
    rows = [[n, *[_comparable(model.get(n, {}), f) for f in COMPARED_FIELDS]] for n in names]
    return hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()


def _comparable(entry: dict, field: str):
    value = entry.get(field)
    return sorted(value) if field == "possibleValues" and value else value


def compare(local: dict[str, dict], hosted: dict[str, dict]) -> dict:
    differences = {}
    for name in sorted(variables.ALL):
        if name not in hosted:
            differences[name] = "absent from hosted metadata"
            continue
        changed = [
            f
            for f in COMPARED_FIELDS
            if _comparable(local[name], f) != _comparable(hosted[name], f)
        ]
        if changed:
            differences[name] = {
                f: _describe(local[name].get(f), hosted[name].get(f)) for f in changed
            }
    return {
        "allowlisted_fingerprint_equal": fingerprint(local, variables.ALL)
        == fingerprint(hosted, variables.ALL),
        "allowlisted_differences": differences,
        "full_model_variables": len(hosted),
        "only_in_local": len(set(local) - set(hosted)),
        "only_in_hosted": len(set(hosted) - set(local)),
    }


def _describe(local_value, hosted_value):
    if isinstance(local_value, list) and isinstance(hosted_value, list):
        return {
            "only_local": sorted(set(local_value) - set(hosted_value)),
            "only_hosted": sorted(set(hosted_value) - set(local_value)),
        }
    return {"local": local_value, "hosted": hosted_value}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--hosted-metadata", type=Path)
    parser.add_argument("--hosted-specification", type=Path)
    args = parser.parse_args()

    local = local_variables()
    missing = sorted(variables.ALL - set(local))
    if missing:
        raise SystemExit(f"allowlisted variables missing from the pinned model: {missing}")
    model_version = version("policyengine-uk")
    snapshot = {
        "schema": SNAPSHOT_SCHEMA,
        "package": {
            "policyengine-uk": model_version,
            "policyengine-core": version("policyengine-core"),
        },
        "source": "local package introspection (CountryTaxBenefitSystem)",
        "variables": {name: local[name] for name in sorted(variables.ALL)},
    }
    snapshot_name = f"metadata-policyengine-uk-{model_version}.json"
    snapshot_path = DATA_DIR / snapshot_name
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    snapshot_path.write_text(json.dumps(snapshot, indent=2) + "\n")

    manifest_path = DATA_DIR / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    manifest.update(
        {
            "schema": "unclaimed.pe-manifest/1",
            "label": "Public model metadata and synthetic fixtures only; no household data.",
            "package": {
                **snapshot["package"],
                "python": platform.python_version(),
                "lock": "services/uv.lock",
                "licence": "AGPL-3.0",
            },
            "metadata": {
                "path": snapshot_name,
                "sha256": sha256_file(snapshot_path),
                "captured_at": datetime.now(UTC).replace(microsecond=0).isoformat(),
                "allowlisted_variables": len(snapshot["variables"]),
                "full_model_variables": len(local),
                "full_model_fingerprint": fingerprint(local),
            },
            "hosted_calculation": "disabled (ADR 0007): hosted model differs from local pin",
        }
    )
    manifest.setdefault("fixtures", [])
    # Kay's SourceManifestEntry shape (services/integration/manifest.ts) for the combined
    # source manifest; public_source() strips the internal fields for API responses.
    manifest["source"] = {
        "id": "policyengine",
        "url": f"https://pypi.org/project/policyengine-uk/{model_version}/",
        "last_checked_at": None,
        "verification": "unverified_check_before_build",
        "badge": "model_estimate",
        "licence": "AGPL-3.0",
        "role": "calculation_provider",
        "publisher": "PolicyEngine",
        "jurisdiction": "UK",
        "retrieved_at": manifest["metadata"]["captured_at"],
        "hash": f"sha256:{manifest['metadata']['sha256']}",
        "version": model_version,
        "owner": "Marcus",
        "reviewer": "Kay",
        "verification_status": "pending_review",
    }
    if args.hosted_metadata:
        hosted_document = json.loads(args.hosted_metadata.read_text())
        observation = {
            "metadata_model_version": hosted_document["result"].get("version"),
            "metadata_sha256": sha256_file(args.hosted_metadata),
            **compare(local, hosted_variables(args.hosted_metadata)),
        }
        if args.hosted_specification:
            spec = json.loads(args.hosted_specification.read_text())
            observation["api_specification_version"] = spec.get("info", {}).get("version")
            observation["specification_sha256"] = sha256_file(args.hosted_specification)
        manifest["hosted_observation"] = observation
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({k: manifest[k] for k in ("package", "metadata")}, indent=2))
    if "hosted_observation" in manifest:
        print(json.dumps(manifest["hosted_observation"], indent=2))


if __name__ == "__main__":
    main()
