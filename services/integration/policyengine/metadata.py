"""Pinned metadata snapshot: validate requests before dispatch and outputs after.

The snapshot is a subset of PolicyEngine metadata in the hosted `/uk/metadata` field
shape (entity, valueType, definitionPeriod, possibleValues), captured from the pinned
local package by services/scripts/capture_pe_metadata.py.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from integration.policyengine import variables
from integration.policyengine.types import (
    AdapterError,
    CalculationRequest,
    FailureKind,
    Value,
)

DATA_DIR = Path(__file__).resolve().parents[3] / "data" / "policyengine"
SNAPSHOT_SCHEMA = "unclaimed.pe-metadata-subset/1"
# Households must state both explicitly: PE defaults are LONDON and MAIDSTONE.
REQUIRED_HOUSEHOLD_INPUTS = ("region", "local_authority")


@dataclass(frozen=True)
class MetadataSnapshot:
    model_version: str
    variables: dict[str, dict[str, Any]]
    sha256: str

    @classmethod
    def load(cls, path: Path) -> MetadataSnapshot:
        raw = path.read_bytes()
        document = json.loads(raw)
        if document.get("schema") != SNAPSHOT_SCHEMA:
            raise ValueError(f"unsupported metadata snapshot schema in {path.name}")
        return cls(
            model_version=document["package"]["policyengine-uk"],
            variables=document["variables"],
            sha256=hashlib.sha256(raw).hexdigest(),
        )

    def validate_request(self, request: CalculationRequest) -> None:
        issues = _RequestCheck(self, request).run()
        if issues:
            raise AdapterError(FailureKind.INVALID_REQUEST, issues)

    def check_outputs(
        self, request: CalculationRequest, raw: dict[str, dict[str, Any]]
    ) -> dict[str, dict[str, Value]]:
        """Reject any missing/null/non-finite requested output, even if the provider said ok."""
        null_issues: list[str] = []
        shape_issues: list[str] = []
        normalised: dict[str, dict[str, Value]] = {}
        for name in request.outputs:
            meta = self.variables[name]
            group = variables.ENTITY_GROUPS[meta["entity"]]
            expected_ids = set(request.situation[group])
            values = raw.get(name)
            if not isinstance(values, dict) or set(values) != expected_ids:
                shape_issues.append(f"{name}: expected one value per {meta['entity']}")
                continue
            normalised[name] = {}
            for entity_id, value in values.items():
                if value is None or (isinstance(value, float) and not math.isfinite(value)):
                    null_issues.append(f"{name}[{entity_id}] is null or non-finite")
                elif not _type_ok(meta, value):
                    shape_issues.append(f"{name}[{entity_id}] has the wrong type")
                else:
                    normalised[name][entity_id] = value
        if null_issues:
            raise AdapterError(FailureKind.NULL_OUTPUT, null_issues + shape_issues)
        if shape_issues:
            raise AdapterError(FailureKind.MALFORMED_OUTPUT, shape_issues)
        return normalised


def _type_ok(meta: dict[str, Any], value: Any) -> bool:
    match meta["valueType"]:
        case "float" | "int":
            return isinstance(value, int | float) and not isinstance(value, bool)
        case "bool":
            return isinstance(value, bool)
        case "Enum":
            return isinstance(value, str) and value in meta.get("possibleValues", [])
        case "str":
            return isinstance(value, str)
    return False


class _RequestCheck:
    def __init__(self, snapshot: MetadataSnapshot, request: CalculationRequest):
        self.meta = snapshot.variables
        self.request = request
        self.issues: list[str] = []

    def run(self) -> list[str]:
        situation = self.request.situation
        groups = set(variables.ENTITY_GROUPS.values())
        if not isinstance(situation, dict) or set(situation) - groups:
            # Axes are a stretch capability; reject rather than silently ignore them.
            return ["situation may contain only people, benunits and households"]
        if not situation.get("people"):
            return ["situation needs at least one person"]
        if not self.request.period.isdigit() or len(self.request.period) != 4:
            return ["period must be a calendar year"]
        self._outputs()
        self._membership()
        for group in groups:
            for entity_id, body in situation.get(group, {}).items():
                self._entity(group, entity_id, body)
        for household_id, body in situation.get("households", {}).items():
            for name in REQUIRED_HOUSEHOLD_INPUTS:
                if body.get(name, {}).get(self.request.period) is None:
                    self.issues.append(f"households.{household_id} must set {name} explicitly")
        return self.issues

    def _outputs(self) -> None:
        if not self.request.outputs:
            self.issues.append("at least one output must be requested")
        for name in self.request.outputs:
            if name not in variables.OUTPUTS or name not in self.meta:
                self.issues.append(f"output {name} is not an allowlisted metadata variable")

    def _membership(self) -> None:
        people = set(self.request.situation["people"])
        for group in ("benunits", "households"):
            entities = self.request.situation.get(group, {})
            if not entities:
                self.issues.append(f"situation needs at least one entry in {group}")
            seen: list[str] = []
            for entity_id, body in entities.items():
                members = body.get("members") if isinstance(body, dict) else None
                if not isinstance(members, list) or not members:
                    self.issues.append(f"{group}.{entity_id} needs a members list")
                    continue
                unknown = [m for m in members if m not in people]
                if unknown:
                    self.issues.append(f"{group}.{entity_id} references unknown people")
                seen += members
            if entities and sorted(seen) != sorted(people):
                self.issues.append(f"every person must belong to exactly one of {group}")

    def _entity(self, group: str, entity_id: str, body: Any) -> None:
        if not isinstance(body, dict):
            self.issues.append(f"{group}.{entity_id} must be an object")
            return
        for name, by_period in body.items():
            if name == "members" and group != "people":
                continue
            where = f"{group}.{entity_id}.{name}"
            meta = self.meta.get(name)
            if name not in variables.ALL or meta is None:
                self.issues.append(f"{where} is not an allowlisted metadata variable")
                continue
            if variables.ENTITY_GROUPS[meta["entity"]] != group:
                self.issues.append(f"{where} belongs to entity {meta['entity']}")
                continue
            if meta["definitionPeriod"] != "year":
                self.issues.append(f"{where} has unsupported period {meta['definitionPeriod']}")
                continue
            if not isinstance(by_period, dict) or set(by_period) != {self.request.period}:
                self.issues.append(f"{where} must have exactly one value for {self.request.period}")
                continue
            self._value(where, name, meta, by_period[self.request.period])

    def _value(self, where: str, name: str, meta: dict[str, Any], value: Any) -> None:
        if name in variables.OUTPUTS:
            if name not in self.request.outputs or value is not None:
                self.issues.append(f"{where} must be a null placeholder for a requested output")
            return
        if value is None:
            self.issues.append(f"{where} input must not be null; omit unknown inputs")
        elif isinstance(value, float) and not math.isfinite(value):
            self.issues.append(f"{where} must be finite")
        elif not _type_ok(meta, value):
            self.issues.append(f"{where} has a wrong type or invalid enum value")
