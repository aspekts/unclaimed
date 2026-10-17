"""Rule-pack interface between Kay's reviewed rules and Marcus's orchestration.

Kay's pack implements `RulePack`; the decision layer consumes only these types. Per ADR 0010
it is a hybrid: hashed JSON data in data/rules/ bound by a loader to reviewed Python
predicates keyed by rule ID. Changing this file needs both owners' approval. Until her
reviewed pack lands, `decision.rules.standin.load()` implements it with
labelled synthetic content (its sources carry badge=synthetic, which forces degraded=true).

Predicates return an `Evaluation`, never a bare boolean, so unknown stays distinct from
fail and every conclusion carries rule IDs and the questions that would resolve it.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from fractions import Fraction
from typing import Any, Literal, Protocol

from decision.household import Household
from integration.manifest import Source
from integration.sources.types import BroadbandOffer

Status = Literal["pass", "fail", "unknown"]
Likelihood = Literal["certain", "likely", "possible"]
Method = Literal["policyengine", "own_rule", "curated", "signpost"]
ValueBasis = Literal["first_year_cash", "first_year_bill_saving"]
Route = Literal["exempt", "single_person_discount", "none", "unknown"]


@dataclass(frozen=True)
class Evaluation:
    status: Status
    rule_ids: tuple[str, ...]
    reason: str  # fixed, value-free text; safe to show and log
    missing: tuple[str, ...] = ()  # registry question IDs that would resolve `unknown`


@dataclass(frozen=True)
class EntitlementRule:
    """Static, dated metadata for one core entitlement group."""

    id: str
    name: str
    method: Method
    rule_ids: tuple[str, ...]
    source_ids: tuple[str, ...]
    value_basis: ValueBasis
    likelihood: Likelihood  # evidence label when every gate passes; never a probability
    effort_minutes: tuple[int, int]  # editorial, unvalidated active effort
    effort_basis: str
    # Weeks from applying to the first payment or bill change: (shortest, typical, longest).
    waiting_weeks: tuple[int, int, int]
    waiting_time_note: str
    apply_url: str | None
    exclusive_group: str | None = None
    # Award prerequisites, any one of which satisfies the rule once actually awarded (or
    # placed earlier in the same plan, in which case it occupies a slot). An application
    # alone never satisfies them.
    prerequisite_ids: tuple[str, ...] = ()
    assumptions: tuple[str, ...] = ()
    ongoing_obligations: tuple[str, ...] = ()
    risks: tuple[str, ...] = ()


@dataclass(frozen=True)
class StudentGates:
    """Full-time-student exclusions, evaluated before any calculation.

    `uc` and `ctr` pass when no exclusion applies (not a student, or an exception holds),
    fail for a confirmed exclusion, and are unknown while a status or exception is missing.
    `student_income_unmodelled` marks an excepted student whose student income is not
    confirmed as nil: PE has no input for it, so amounts stay unresolved.
    """

    uc: Evaluation
    ctr: Evaluation
    student_income_unmodelled: bool = False


@dataclass(frozen=True)
class LiabilityRoute:
    """Council-tax liability route proposed from confirmed facts, before CTR.

    `discounts` gives the share of gross liability each route removes, from the rule's
    data (a route without an entry removes nothing). When facts are missing, `adverse` and
    `favourable` bracket the possibilities and `evaluation.status` is unknown; otherwise
    they are equal.
    """

    adverse: Route
    favourable: Route
    evaluation: Evaluation
    discounts: Mapping[str, Fraction]

    def discount(self, route: str) -> Fraction:
        return self.discounts.get(route, Fraction(0))


@dataclass(frozen=True)
class OwnRuleValue:
    """An entitlement valued by our own rules rather than PE (bus travel, broadband)."""

    evaluation: Evaluation
    annual_value_pence: int | None  # rate of displaced spend; None is unknown, never zero
    one_off_cost_pence: int = 0  # known exit or purchase cost, deducted once
    source_ids: tuple[str, ...] = ()
    assumptions: tuple[str, ...] = ()


@dataclass(frozen=True)
class QuestionSpec:
    """A registry question in priority order. Gates come before amounts."""

    id: str
    prompt: str
    why: str
    can_skip: bool = True
    choices: tuple[str, ...] = field(default=())


class RulePack(Protocol):
    """Predicates are evaluated on a dated view: `pack.on(day).student_gates(...)`.

    A rule not in effect on that day is disabled for numbers: its predicate yields unknown
    (and no amount), never a stale conclusion.
    """

    version: str

    def on(self, day: date) -> RulePack: ...

    def catalogue(self) -> Sequence[dict[str, Any]]: ...  # OpenAPI Entitlement objects

    def public_rule(self, rule_id: str) -> dict[str, Any] | None: ...  # OpenAPI Rule

    def sources(self) -> Sequence[Source]: ...

    def entitlements(self) -> Mapping[str, EntitlementRule]: ...

    def student_gates(self, household: Household) -> StudentGates: ...

    def liability_route(self, household: Household) -> LiabilityRoute: ...

    def scp_child(self, household: Household) -> Evaluation: ...

    def bus_travel(self, household: Household) -> OwnRuleValue: ...

    def broadband(self, household: Household, offers: Sequence[BroadbandOffer]) -> OwnRuleValue: ...

    def questions(self) -> Sequence[QuestionSpec]: ...
