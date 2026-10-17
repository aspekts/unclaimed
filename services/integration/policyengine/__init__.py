"""PolicyEngine calculation adapter. Integration layer: no eligibility or ranking decisions."""

from integration.policyengine.metadata import MetadataSnapshot
from integration.policyengine.providers import (
    CalculationProvider,
    FixtureProvider,
    Health,
    LocalProvider,
    load_manifest,
    load_snapshot,
    make_provider,
    public_source,
)
from integration.policyengine.types import (
    AdapterError,
    CalculationRequest,
    CalculationResult,
    FailureKind,
)

__all__ = [
    "AdapterError",
    "CalculationProvider",
    "CalculationRequest",
    "CalculationResult",
    "FailureKind",
    "FixtureProvider",
    "Health",
    "LocalProvider",
    "MetadataSnapshot",
    "load_manifest",
    "load_snapshot",
    "make_provider",
    "public_source",
]
