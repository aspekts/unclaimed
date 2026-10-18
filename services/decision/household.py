"""Read-only view of validated request facts. Missing or null always means unknown.

Built only after validation.py has accepted the request, so references resolve and
types are correct. Nothing here infers eligibility; it only answers "what was confirmed?".
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

ADULT_AGE = 18
AWARDED = "awarded"
PENDING = "pending"


@dataclass(frozen=True)
class Person:
    id: str
    age: int
    relationship: str  # self | partner | child | other
    full_time_student: bool | None
    employment_income_pence: int | None

    @property
    def adult(self) -> bool:
        return self.age >= ADULT_AGE


class Household:
    def __init__(self, facts: dict[str, Any]):
        self.facts = facts
        self.council: str = facts["council"]
        self.people = tuple(
            Person(
                id=p["id"],
                age=p["age"],
                relationship=p["relationship_to_applicant"],
                full_time_student=p.get("full_time_student"),
                employment_income_pence=p.get("employment_income_annual_pence"),
            )
            for p in facts["people"]
        )
        self.rent_annual_pence: int | None = facts.get("rent_annual_pence")
        self.capital_pence: int | None = facts.get("capital_pence")
        self.council_tax_gross_pence: int | None = facts.get("council_tax_annual_pence")
        self.council_tax: dict[str, Any] = facts.get("council_tax") or {}
        # The one reading of liability: the route predicates and the assessment share it.
        self.not_liable = self.council_tax.get("liable") is False
        self.broadband: dict[str, Any] = facts.get("broadband") or {}
        self.claimed_ids = frozenset(facts.get("already_claimed_ids", []))
        self._answers = {a["question_id"]: a["value"] for a in facts.get("answers", [])}
        self._awards = {
            (a["entitlement_id"], a.get("person_id")): a for a in facts.get("benefit_awards", [])
        }
        self._bus = {b["person_id"]: b for b in facts.get("bus_travel", [])}

    # People

    @property
    def applicant(self) -> Person:
        return next(p for p in self.people if p.relationship == "self")

    @property
    def claimants(self) -> tuple[Person, ...]:
        """The applicant's benefit unit adults: self and any partner."""
        return tuple(p for p in self.people if p.relationship in {"self", "partner"})

    @property
    def children(self) -> tuple[Person, ...]:
        return tuple(p for p in self.people if p.relationship == "child")

    @property
    def adults(self) -> tuple[Person, ...]:
        return tuple(p for p in self.people if p.adult)

    # Answers and awards

    def answer(self, question_id: str) -> Any:
        return self._answers.get(question_id)

    def answered(self, question_id: str) -> bool:
        return self._answers.get(question_id) is not None

    def award(self, entitlement_id: str, person_id: str | None = None) -> dict[str, Any] | None:
        return self._awards.get((entitlement_id, person_id))

    def awards_for(self, entitlement_id: str) -> list[dict[str, Any]]:
        return [a for (e, _), a in self._awards.items() if e == entitlement_id]

    def award_status(self, entitlement_id: str) -> str | None:
        """Strongest recorded status across scopes: awarded > pending > other; None if absent."""
        statuses = {a["status"] for a in self.awards_for(entitlement_id)}
        for status in (AWARDED, PENDING, "not_awarded", "unknown"):
            if status in statuses:
                return status
        return None

    def bus_travel(self, person_id: str) -> dict[str, Any]:
        return self._bus.get(person_id, {})
