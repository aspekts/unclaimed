"""Provider-neutral calculation request/result types and the typed adapter failure."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

Value = float | bool | str


class FailureKind(StrEnum):
    INVALID_REQUEST = "invalid_request"  # rejected locally against metadata, never dispatched
    NULL_OUTPUT = "null_output"  # requested output missing/null/non-finite, even on status ok
    MALFORMED_OUTPUT = "malformed_output"  # wrong shape or type
    VERSION_MISMATCH = "version_mismatch"  # model and metadata/fixture pins disagree
    UNAVAILABLE = "unavailable"  # provider not installed/reachable, or no recorded fixture
    TIMEOUT = "timeout"
    CONSENT_DECLINED = "consent_declined"


class AdapterError(Exception):
    """Typed failure. `issues` are internal diagnostics: never copy them into API responses."""

    def __init__(self, kind: FailureKind, issues: list[str] | None = None):
        super().__init__(kind.value)
        self.kind = kind
        self.issues = issues or []


@dataclass(frozen=True)
class CalculationRequest:
    """A PE situation for one calendar-year period, in GBP, plus the outputs to calculate.

    Inputs carry values for `period`; requested outputs must not appear as inputs.
    """

    situation: dict[str, Any]
    period: str
    outputs: tuple[str, ...]

    def canonical(self) -> dict[str, Any]:
        return {"situation": self.situation, "period": self.period, "outputs": sorted(self.outputs)}

    def key(self) -> str:
        """Stable hash for fixture lookup. Synthetic fixtures only; never log real households."""
        payload = json.dumps(self.canonical(), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(payload.encode()).hexdigest()


@dataclass(frozen=True)
class CalculationResult:
    """Normalised outputs: variable -> entity instance ID -> value (GBP for money)."""

    outputs: dict[str, dict[str, Value]]
    period: str
    provider: str  # "local" | "fixture"
    model_version: str
    metadata_sha256: str
    warnings: tuple[str, ...] = field(default=())
