"""Map provider-neutral household scenarios to one batched PE request, and back.

The decision layer decides every gate and take-up flag; this module only translates. Each
scenario becomes its own household (with suffixed entity IDs) inside one situation, so an
assessment costs one simulation per input signature. Pence <-> GBP conversion happens only
here.

Only scenarios that set the same variables may share a situation. Once any entity in a
situation sets a formula variable (for example `is_uc_eligible`), PE gives every entity
that leaves it unset the variable's default rather than its formula, so a gated scenario
would silently switch UC off for its neighbours (tests/test_pe_parity.py). `signature`
groups scenarios accordingly; `batch_request` refuses mixed groups.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from integration.policyengine.types import CalculationRequest, CalculationResult

REGION = "SCOTLAND"
LOCAL_AUTHORITY = "GLASGOW_CITY"
# Broad rental market area for the Local Housing Allowance cap. PE's default is LOTHIAN,
# found by the independent validation check (docs/validation/ctr-independent-check.md).
BRMA = "GREATER_GLASGOW"
CASH_OUTPUTS = ("universal_credit", "scottish_child_payment", "child_benefit")
CTR = "council_tax_reduction"


@dataclass(frozen=True)
class PersonInput:
    id: str
    age: int
    employment_income_pence: int | None
    claimant: bool  # in the applicant's benefit unit (self, partner or child)


@dataclass(frozen=True)
class ScenarioInput:
    people: tuple[PersonInput, ...]
    rent_annual_pence: int | None
    savings_pence: int | None
    council_tax_band: str | None
    # Liability exposed to CTR, after any exemption or discount. None: not modelled.
    council_tax_pence: int | None
    claim_uc: bool
    uc_excluded: bool  # confirmed student exclusion: is_uc_eligible=false
    claim_scp: bool
    claim_ctr: bool
    claim_child_benefit: bool = True


@dataclass(frozen=True)
class ScenarioOutcome:
    """Applicant benefit-unit cash and household CTR, annual GBP pence."""

    universal_credit_pence: int
    scottish_child_payment_pence: int
    child_benefit_pence: int
    council_tax_reduction_pence: int | None  # None when CTR was not requested


def to_gbp(pence: int) -> float:
    return pence / 100


def to_pence(gbp: float) -> int:
    return int(Decimal(repr(gbp)).scaleb(2).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def signature(scenario: ScenarioInput) -> tuple[bool, ...]:
    """Which optional formula inputs the scenario sets. Everything else is set uniformly."""
    return (scenario.uc_excluded,)


def batch_groups(scenarios: Sequence[ScenarioInput]) -> list[list[ScenarioInput]]:
    groups: dict[tuple[bool, ...], list[ScenarioInput]] = {}
    for scenario in scenarios:
        groups.setdefault(signature(scenario), []).append(scenario)
    return list(groups.values())


def batch_request(scenarios: Sequence[ScenarioInput], period: str) -> CalculationRequest:
    if not scenarios:
        raise ValueError("at least one scenario is required")
    if len({signature(s) for s in scenarios}) != 1:
        raise ValueError("scenarios with different input signatures cannot share a situation")
    want_ctr = any(s.claim_ctr and s.council_tax_pence is not None for s in scenarios)
    outputs = CASH_OUTPUTS + ((CTR,) if want_ctr else ())
    situation: dict = {"people": {}, "benunits": {}, "households": {}}
    for index, scenario in enumerate(scenarios):
        _add(situation, f"s{index}", scenario, period, want_ctr)
    return CalculationRequest(situation, period, outputs)


def _add(situation: dict, prefix: str, scenario: ScenarioInput, period: str, ctr: bool) -> None:
    def year(value):
        return {period: value}

    ids = []
    for person in scenario.people:
        pid = f"{prefix}_{person.id}"
        ids.append(pid)
        body = {"age": year(person.age)}
        if person.employment_income_pence is not None:
            body["employment_income"] = year(to_gbp(person.employment_income_pence))
        body["would_claim_scp"] = year(person.claimant and scenario.claim_scp)
        body["scottish_child_payment"] = year(None)
        situation["people"][pid] = body
    claimants = [f"{prefix}_{p.id}" for p in scenario.people if p.claimant]
    unit = {
        "members": claimants,
        "would_claim_uc": year(scenario.claim_uc),
        "would_claim_child_benefit": year(scenario.claim_child_benefit),
        "would_claim_council_tax_reduction": year(scenario.claim_ctr),
        "universal_credit": year(None),
        "child_benefit": year(None),
    }
    if scenario.uc_excluded:
        unit["is_uc_eligible"] = year(False)
    situation["benunits"][f"{prefix}_unit"] = unit
    # Other adults form their own benefit units. Their entitlements are not assessed, so
    # every take-up flag is false rather than PE's formula-derived default.
    for person in scenario.people:
        if not person.claimant:
            situation["benunits"][f"{prefix}_unit_{person.id}"] = {
                "members": [f"{prefix}_{person.id}"],
                "would_claim_uc": year(False),
                "would_claim_child_benefit": year(False),
                "would_claim_council_tax_reduction": year(False),
                "universal_credit": year(None),
                "child_benefit": year(None),
            }
    home = {
        "members": ids,
        "region": year(REGION),
        "local_authority": year(LOCAL_AUTHORITY),
        "brma": year(BRMA),
    }
    if scenario.rent_annual_pence is not None:
        home["rent"] = year(to_gbp(scenario.rent_annual_pence))
    if scenario.savings_pence is not None:
        home["savings"] = year(to_gbp(scenario.savings_pence))
    if scenario.council_tax_band is not None:
        home["council_tax_band"] = year(scenario.council_tax_band)
    if scenario.council_tax_pence is not None:
        home["council_tax"] = year(to_gbp(scenario.council_tax_pence))
    if ctr:
        home[CTR] = year(None)
    situation["households"][f"{prefix}_home"] = home


def batch_outcomes(
    request: CalculationRequest, result: CalculationResult, count: int
) -> list[ScenarioOutcome]:
    """Read each scenario's applicant-unit amounts from a validated batched result."""
    outcomes = []
    for index in range(count):
        prefix = f"s{index}"
        unit = f"{prefix}_unit"
        claimants = request.situation["benunits"][unit]["members"]
        ctr = result.outputs.get(CTR, {}).get(f"{prefix}_home")
        outcomes.append(
            ScenarioOutcome(
                universal_credit_pence=to_pence(result.outputs["universal_credit"][unit]),
                scottish_child_payment_pence=sum(
                    to_pence(result.outputs["scottish_child_payment"][p]) for p in claimants
                ),
                child_benefit_pence=to_pence(result.outputs["child_benefit"][unit]),
                council_tax_reduction_pence=None if ctr is None else to_pence(ctr),
            )
        )
    return outcomes
