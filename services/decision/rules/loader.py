"""Hybrid rule-pack loader (ADR 0010): hashed JSON data bound to Python predicates.

`data/rules/<version>/pack.json` holds everything reviewable as data: entitlement metadata,
questions, sources, dated public rule definitions and every rule number (`params`).
Predicates are plain functions keyed by rule ID. Each rule has one `role`, the RulePack
slot it fills. Loading fails (the pack is never served) on a hash mismatch, schema or
reference error, prerequisite cycle, or a rule/predicate that is missing its pair.

Rules outside their effective dates on the assessment day load but are disabled for
numbers: their predicate is not called and the slot yields unknown.

Owner: Kay (this first version was written with the synthetic stand-in as a working
example). Changing `decision/rules/types.py` needs both owners' approval.
"""

from __future__ import annotations

import copy
import hashlib
import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from fractions import Fraction
from pathlib import Path
from typing import Any

from decision import contract
from decision.answers import REGISTRY
from decision.household import Household
from decision.portfolio import Candidate, GraphError, validate_graph
from decision.rules.types import (
    EntitlementRule,
    Evaluation,
    LiabilityRoute,
    OwnRuleValue,
    QuestionSpec,
    StudentGates,
)
from integration.manifest import Source
from integration.sources.types import BroadbandOffer

RULES_DIR = Path(__file__).resolve().parents[3] / "data" / "rules"
PACK_SCHEMA = "unclaimed.rule-pack/1"
MANIFEST_SCHEMA = "unclaimed.rule-manifest/1"
EVALUATION_ROLES = ("uc_student_gate", "ctr_student_gate", "student_income", "scp_child")
OWN_VALUE_ROLES = ("bus_travel", "broadband_offer")
ROLES = frozenset(EVALUATION_ROLES + OWN_VALUE_ROLES + ("council_tax_route",))
NOT_IN_EFFECT = "This rule is not in effect on the assessment date."

Predicate = Callable[..., Any]


class PackError(ValueError):
    """The pack cannot be served. Messages name rules or fields, never household data."""


@dataclass(frozen=True)
class RuleData:
    id: str
    role: str
    params: Mapping[str, Any]
    effective_from: date | None
    effective_to: date | None
    source_ids: tuple[str, ...] = ()

    def in_effect(self, day: date) -> bool:
        # An undated rule cannot certify anything: legal expiry wins over freshness.
        if self.effective_from is None or self.effective_to is None:
            return False
        return self.effective_from <= day <= self.effective_to

    def discounts(self) -> dict[str, Fraction]:
        return {
            route: Fraction(*ratio) for route, ratio in self.params.get("discounts", {}).items()
        }


class LoadedRulePack:
    """A validated pack. Call `on(day)` before evaluating predicates."""

    def __init__(
        self,
        *,
        version: str,
        sha256: str,
        sources: tuple[Source, ...],
        entitlements: dict[str, EntitlementRule],
        questions: tuple[QuestionSpec, ...],
        rules: dict[str, RuleData],
        public_rules: dict[str, dict[str, Any]],
        catalogue: tuple[dict[str, Any], ...],
        predicates: Mapping[str, Predicate],
        day: date | None = None,
    ):
        self.version, self.sha256 = version, sha256
        self._sources, self._entitlements, self._questions = sources, entitlements, questions
        self._by_role = {rule.role: rule for rule in rules.values()}
        self._rules, self._public, self._catalogue = rules, public_rules, catalogue
        self._predicates, self.day = predicates, day

    def on(self, day: date) -> LoadedRulePack:
        dated = copy.copy(self)
        dated.day = day
        return dated

    # Data

    def sources(self) -> Sequence[Source]:
        return self._sources

    def entitlements(self) -> Mapping[str, EntitlementRule]:
        return self._entitlements

    def questions(self) -> Sequence[QuestionSpec]:
        return self._questions

    def catalogue(self) -> Sequence[dict[str, Any]]:
        return self._catalogue

    def public_rule(self, rule_id: str) -> dict[str, Any] | None:
        return self._public.get(rule_id)

    # Predicates

    def _evaluate(self, role: str, household: Household, *extra: Any) -> Any:
        if self.day is None:
            raise RuntimeError("evaluate predicates on a dated view: pack.on(day)")
        rule = self._by_role[role]
        if rule.in_effect(self.day):
            return self._predicates[rule.id](household, rule, *extra)
        disabled = Evaluation("unknown", (rule.id,), NOT_IN_EFFECT)
        if role == "council_tax_route":
            return LiabilityRoute("none", "none", disabled, rule.discounts())
        if role in OWN_VALUE_ROLES:
            return OwnRuleValue(disabled, None)
        return disabled

    def student_gates(self, household: Household) -> StudentGates:
        income = self._evaluate("student_income", household)
        return StudentGates(
            self._evaluate("uc_student_gate", household),
            self._evaluate("ctr_student_gate", household),
            student_income_unmodelled=income.status != "pass",
        )

    def liability_route(self, household: Household) -> LiabilityRoute:
        return self._evaluate("council_tax_route", household)

    def scp_child(self, household: Household) -> Evaluation:
        return self._evaluate("scp_child", household)

    def bus_travel(self, household: Household) -> OwnRuleValue:
        return self._evaluate("bus_travel", household)

    def broadband(self, household: Household, offers: Sequence[BroadbandOffer]) -> OwnRuleValue:
        return self._evaluate("broadband_offer", household, offers)


def load_pack(
    version: str, predicates: Mapping[str, Predicate], rules_dir: Path = RULES_DIR
) -> LoadedRulePack:
    manifest = json.loads((rules_dir / "manifest.json").read_text())
    if manifest.get("schema") != MANIFEST_SCHEMA:
        raise PackError("unsupported rule manifest schema")
    entry = next((p for p in manifest["packs"] if p["version"] == version), None)
    if entry is None:
        raise PackError(f"pack {version} is not in the manifest")
    raw = (rules_dir / entry["path"]).read_bytes()
    sha256 = hashlib.sha256(raw).hexdigest()
    if sha256 != entry["sha256"]:
        raise PackError(f"pack {version} hash does not match the manifest")
    document = json.loads(raw)
    if document.get("schema") != PACK_SCHEMA or document.get("version") != version:
        raise PackError(f"pack {version} has the wrong schema or version")
    return _build(document, sha256, predicates)


def _build(document: dict[str, Any], sha256: str, predicates: Mapping[str, Predicate]):
    issues: list[str] = []
    sources = {s["id"]: s for s in document["sources"]}
    for source in sources.values():
        issues += [
            f"source {source['id']}: {d.path} {d.message}"
            for d in contract.schema_errors("Source", source)
        ]

    rules: dict[str, RuleData] = {}
    public: dict[str, dict[str, Any]] = {}
    for body in document["rules"]:
        rule_id = body["id"]
        if rule_id in rules:
            issues.append(f"rule {rule_id} is duplicated")
        if body["role"] not in ROLES:
            issues.append(f"rule {rule_id} has unknown role {body['role']}")
        start, end = (_date(body.get(k)) for k in ("effective_from", "effective_to"))
        if start and end and start > end:
            issues.append(f"rule {rule_id} ends before it starts")
        issues += _unresolved(f"rule {rule_id} source_ids", body["source_ids"], sources)
        rules[rule_id] = RuleData(
            rule_id, body["role"], body.get("params", {}), start, end, tuple(body["source_ids"])
        )
        public[rule_id] = {
            "id": rule_id,
            "version": body["version"],
            "jurisdiction": document["jurisdiction"],
            "effective_from": body.get("effective_from"),
            "effective_to": body.get("effective_to"),
            "predicates": body["predicates"],
            "explanation_template": body["explanation_template"],
            "sources": [sources[s] for s in body["source_ids"] if s in sources],
            "verification": body["verification"],
            "exclusive_group": body.get("exclusive_group"),
            "prerequisite_ids": body.get("prerequisite_ids", []),
            "affected_amounts": body["affected_amounts"],
            "value_base": body["value_base"],
        }
        issues += [
            f"rule {rule_id}: {d.path} {d.message}"
            for d in contract.schema_errors("Rule", public[rule_id])
        ]
    roles = [r.role for r in rules.values()]
    for role in sorted(ROLES):
        if roles.count(role) != 1:
            issues.append(f"role {role} needs exactly one rule")
    for missing in sorted(set(rules) - set(predicates)):
        issues.append(f"rule {missing} has no predicate")
    for orphan in sorted(set(predicates) - set(rules)):
        issues.append(f"predicate {orphan} has no rule")

    entitlements: dict[str, EntitlementRule] = {}
    catalogue = []
    for body in document["entitlements"]:
        entitlement = EntitlementRule(
            id=body["id"],
            name=body["name"],
            method=body["method"],
            rule_ids=tuple(body["rule_ids"]),
            source_ids=tuple(body["source_ids"]),
            value_basis=body["value_basis"],
            likelihood=body["likelihood"],
            effort_minutes=tuple(body["effort_minutes"]),
            effort_basis=body["effort_basis"],
            waiting_weeks=tuple(body["waiting_weeks"]),
            waiting_time_note=body["waiting_time_note"],
            apply_url=body["apply_url"],
            exclusive_group=body.get("exclusive_group"),
            prerequisite_ids=tuple(body.get("prerequisite_ids", [])),
            assumptions=tuple(body.get("assumptions", [])),
            ongoing_obligations=tuple(body.get("ongoing_obligations", [])),
            risks=tuple(body.get("risks", [])),
        )
        entitlements[entitlement.id] = entitlement
        issues += _unresolved(f"entitlement {entitlement.id} rule_ids", entitlement.rule_ids, rules)
        issues += _unresolved(
            f"entitlement {entitlement.id} source_ids", entitlement.source_ids, sources
        )
        entry = {
            k: body[k]
            for k in (
                "id",
                "name",
                "method",
                "required_inputs",
                "rule_ids",
                "source_ids",
                "verification",
                "scope",
            )
        }
        issues += [
            f"entitlement {entitlement.id}: {d.path} {d.message}"
            for d in contract.schema_errors("Entitlement", entry)
        ]
        catalogue.append(entry)
    for entitlement in entitlements.values():
        issues += _unresolved(
            f"entitlement {entitlement.id} prerequisite_ids",
            entitlement.prerequisite_ids,
            entitlements,
        )
    try:
        validate_graph(Candidate(e.id, e.prerequisite_ids) for e in entitlements.values())
    except GraphError:
        issues.append("entitlement prerequisites form a cycle")

    questions = tuple(
        QuestionSpec(
            q["id"], q["prompt"], q["why"], q.get("can_skip", True), tuple(q.get("choices", []))
        )
        for q in document["questions"]
    )
    ids = [q.id for q in questions]
    if len(ids) != len(set(ids)):
        issues.append("question ids are duplicated")
    issues += _unresolved("questions", ids, REGISTRY)
    for rule in rules.values():
        for key in ("exception_question_ids", "missing_question_ids"):
            issues += _unresolved(f"rule {rule.id} {key}", rule.params.get(key, []), REGISTRY)
    if issues:
        raise PackError("; ".join(issues))
    return LoadedRulePack(
        version=document["version"],
        sha256=sha256,
        sources=tuple(sources.values()),
        entitlements=entitlements,
        questions=questions,
        rules=rules,
        public_rules=public,
        catalogue=tuple(catalogue),
        predicates=predicates,
    )


def _unresolved(where: str, ids, known) -> list[str]:
    return [f"{where}: {i} does not resolve" for i in ids if i not in known]


def _date(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None
