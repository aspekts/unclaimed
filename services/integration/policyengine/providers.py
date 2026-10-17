"""Calculation providers behind one interface.

- FixtureProvider replays recorded synthetic calculations. CI and frontend mocks use it;
  it never answers for arbitrary households.
- LocalProvider runs the pinned policyengine-uk package in-process (optional extra).
- Hosted calculation is deliberately absent: ADR 0007 keeps it disabled until the hosted
  model is compatible with the local pin and consent/retention are reviewed.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
from dataclasses import dataclass
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any, Protocol

from integration.policyengine.metadata import DATA_DIR, MetadataSnapshot
from integration.policyengine.types import (
    AdapterError,
    CalculationRequest,
    CalculationResult,
    FailureKind,
)

SOURCE_ID = "policyengine"
FIXTURE_SCHEMA = "unclaimed.pe-fixture/1"


def load_manifest(data_dir: Path = DATA_DIR) -> dict[str, Any]:
    return json.loads((data_dir / "manifest.json").read_text())


def load_snapshot(data_dir: Path = DATA_DIR) -> MetadataSnapshot:
    manifest = load_manifest(data_dir)
    snapshot = MetadataSnapshot.load(data_dir / manifest["metadata"]["path"])
    if snapshot.sha256 != manifest["metadata"]["sha256"]:
        raise ValueError("metadata snapshot hash does not match manifest")
    return snapshot


# Public OpenAPI Source fields; everything else in a manifest entry stays internal.
PUBLIC_SOURCE_FIELDS = (
    "id",
    "url",
    "last_checked_at",
    "verification",
    "badge",
    "effective_from",
    "effective_to",
    "licence",
    "role",
)


def public_source(entry: dict[str, Any]) -> dict[str, Any]:
    """Project a SourceManifestEntry onto the public Source shape."""
    return {k: entry[k] for k in PUBLIC_SOURCE_FIELDS if k in entry}


@dataclass(frozen=True)
class Health:
    status: str  # available | stale | unavailable | unknown
    version: str | None

    def as_source(self) -> dict[str, Any]:
        # checked_at stays null: no live probe has run.
        return {
            "source_id": SOURCE_ID,
            "status": self.status,
            "checked_at": None,
            "version": self.version,
        }


def fixture_request(fixture: dict[str, Any]) -> CalculationRequest:
    request = fixture["request"]
    return CalculationRequest(request["situation"], request["period"], tuple(request["outputs"]))


class CalculationProvider(Protocol):
    name: str
    snapshot: MetadataSnapshot

    def calculate(self, request: CalculationRequest) -> CalculationResult: ...

    def health(self) -> Health: ...


class FixtureProvider:
    name = "fixture"

    def __init__(self, snapshot: MetadataSnapshot, data_dir: Path, entries: list[dict[str, str]]):
        """Load only manifest-listed fixtures, verifying each file hash."""
        self.snapshot = snapshot
        self.fixtures: dict[str, dict[str, Any]] = {}
        for entry in entries:
            raw = (data_dir / entry["path"]).read_bytes()
            if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
                raise ValueError(f"{entry['path']} hash does not match manifest")
            fixture = json.loads(raw)
            if fixture.get("schema") != FIXTURE_SCHEMA or fixture.get("label") != "synthetic":
                raise ValueError(f"{entry['path']} is not a labelled synthetic PE fixture")
            self.fixtures[fixture_request(fixture).key()] = fixture

    def calculate(self, request: CalculationRequest) -> CalculationResult:
        self.snapshot.validate_request(request)
        fixture = self.fixtures.get(request.key())
        if fixture is None:
            # Never substitute a recording for a different household.
            raise AdapterError(FailureKind.UNAVAILABLE, ["no recorded fixture for this request"])
        if (
            fixture["model_version"] != self.snapshot.model_version
            or fixture["metadata_sha256"] != self.snapshot.sha256
        ):
            raise AdapterError(FailureKind.VERSION_MISMATCH, ["fixture pin differs from snapshot"])
        outputs = self.snapshot.check_outputs(request, fixture["outputs"])
        return CalculationResult(
            outputs=outputs,
            period=request.period,
            provider=self.name,
            model_version=fixture["model_version"],
            metadata_sha256=fixture["metadata_sha256"],
            warnings=("Replayed synthetic recording, not a live calculation.",),
        )

    def health(self) -> Health:
        return Health("unknown", self.snapshot.model_version)


class LocalProvider:
    """In-process policyengine-uk. Import and first calculation take ~20s: call warm() at start."""

    name = "local"

    def __init__(self, snapshot: MetadataSnapshot):
        self.snapshot = snapshot
        self._simulation_cls = None

    def installed_version(self) -> str | None:
        try:
            return version("policyengine-uk")
        except PackageNotFoundError:
            return None

    def warm(self) -> None:
        installed = self.installed_version()
        if installed is None:
            raise AdapterError(FailureKind.UNAVAILABLE, ["policyengine-uk is not installed"])
        if installed != self.snapshot.model_version:
            raise AdapterError(
                FailureKind.VERSION_MISMATCH,
                [f"installed {installed} differs from metadata {self.snapshot.model_version}"],
            )
        if self._simulation_cls is None:
            from policyengine_uk import Simulation

            self._simulation_cls = Simulation

    def calculate(self, request: CalculationRequest) -> CalculationResult:
        self.snapshot.validate_request(request)
        self.warm()
        try:
            simulation = self._simulation_cls(situation=copy.deepcopy(request.situation))
            raw = {name: _by_entity(simulation, name, request.period) for name in request.outputs}
        except AdapterError:
            raise
        except Exception as exc:  # model errors must not escape as raw provider text
            raise AdapterError(FailureKind.MALFORMED_OUTPUT, [type(exc).__name__]) from None
        return CalculationResult(
            outputs=self.snapshot.check_outputs(request, raw),
            period=request.period,
            provider=self.name,
            model_version=self.snapshot.model_version,
            metadata_sha256=self.snapshot.sha256,
        )

    def health(self) -> Health:
        installed = self.installed_version()
        if installed is None:
            return Health("unavailable", None)
        return Health(
            "available" if installed == self.snapshot.model_version else "stale", installed
        )


def _by_entity(simulation, name: str, period: str) -> dict[str, Any]:
    variable = simulation.tax_benefit_system.get_variable(name)
    population = simulation.populations[variable.entity.key]
    values = simulation.calculate(name, period)
    if hasattr(values, "decode_to_str"):
        values = values.decode_to_str()
    if len(values) != len(population.ids):
        raise AdapterError(FailureKind.MALFORMED_OUTPUT, [f"{name} length mismatch"])
    return {
        entity_id: value.item() for entity_id, value in zip(population.ids, values, strict=True)
    }


class DisabledProvider:
    name = "off"

    def __init__(self, snapshot: MetadataSnapshot):
        self.snapshot = snapshot

    def calculate(self, request: CalculationRequest) -> CalculationResult:
        raise AdapterError(FailureKind.UNAVAILABLE, ["calculation provider disabled"])

    def health(self) -> Health:
        return Health("unavailable", None)


def make_provider(kind: str | None = None, data_dir: Path = DATA_DIR) -> CalculationProvider:
    """UNCLAIMED_PE_PROVIDER = fixture (default) | local | off."""
    kind = kind or os.environ.get("UNCLAIMED_PE_PROVIDER", "fixture")
    snapshot = load_snapshot(data_dir)
    match kind:
        case "fixture":
            return FixtureProvider(snapshot, data_dir, load_manifest(data_dir)["fixtures"])
        case "local":
            return LocalProvider(snapshot)
        case "off":
            return DisabledProvider(snapshot)
    raise ValueError(f"unknown UNCLAIMED_PE_PROVIDER {kind!r}")
