"""Conformance checks every RulePack must pass: the stand-in now, Kay's reviewed pack next.

Add a reviewed implementation to PACKS; it must pass unchanged before it replaces the
synthetic stand-in in decision.app.
"""

from __future__ import annotations

from datetime import date

import pytest

from decision import profiles
from decision.answers import REGISTRY
from decision.assessment import CORE
from decision.household import Household
from decision.portfolio import Candidate, validate_graph
from decision.rules import glasgow, standin
from integration.sources.standins import SyntheticOffers

PACKS = [standin.load(), glasgow.load()]
DAY = date(2026, 10, 17)


@pytest.fixture(params=PACKS, ids=lambda p: p.version)
def pack(request):
    return request.param


def test_covers_exactly_the_six_core_groups(pack):
    assert set(pack.entitlements()) == set(CORE)


def test_graph_is_acyclic_and_references_resolve(pack):
    rules = pack.entitlements()
    validate_graph(Candidate(r.id, r.prerequisite_ids) for r in rules.values())
    for rule in rules.values():
        assert set(rule.prerequisite_ids) <= set(rules), rule.id
        assert rule.id not in rule.prerequisite_ids


def test_only_liability_routes_share_an_exclusive_group(pack):
    groups = [r.exclusive_group for r in pack.entitlements().values() if r.exclusive_group]
    assert len(groups) == len(set(groups))  # route variants live inside one action


def test_ranges_are_ordered_and_positive(pack):
    for rule in pack.entitlements().values():
        shortest, typical, longest = rule.waiting_weeks
        assert 0 <= shortest <= typical <= longest <= 52, rule.id
        assert 1 <= rule.effort_minutes[0] <= rule.effort_minutes[1], rule.id
        assert rule.effort_basis and rule.waiting_time_note and rule.rule_ids


def test_source_ids_resolve(pack):
    known = {s["id"] for s in pack.sources()}
    for rule in pack.entitlements().values():
        assert set(rule.source_ids) <= known, rule.id


def test_questions_are_registry_ids_in_unique_priority_order(pack):
    ids = [q.id for q in pack.questions()]
    assert len(ids) == len(set(ids))
    assert set(ids) <= set(REGISTRY)
    assert ids[0] == "student-dependent-child"  # decision 6: asked first, never inferred


@pytest.mark.parametrize("name", list(profiles.PROFILES))
def test_evaluations_name_only_registry_questions(pack, name):
    pack = pack.on(DAY)
    household = Household(profiles.PROFILES[name])
    gates = pack.student_gates(household)
    evaluations = [
        gates.uc,
        gates.ctr,
        pack.liability_route(household).evaluation,
        pack.scp_child(household),
        pack.bus_travel(household).evaluation,
        pack.broadband(household, SyntheticOffers().offers(DAY)).evaluation,
    ]
    for evaluation in evaluations:
        assert evaluation.status in {"pass", "fail", "unknown"}
        assert evaluation.rule_ids and evaluation.reason
        assert set(evaluation.missing) <= set(REGISTRY)
        if evaluation.status != "unknown":
            continue
        assert evaluation.missing or "status" in evaluation.reason  # unknown says why


def test_unknown_student_status_never_excludes(pack):
    facts = profiles.PROFILES["alex-all-student-flat"] | {"answers": []}
    gates = pack.on(DAY).student_gates(Household(facts))
    assert gates.uc.status == "unknown" and gates.ctr.status == "unknown"


def test_public_definitions_match_the_contract_and_resolve(pack):
    from decision import contract

    for entry in pack.catalogue():
        assert contract.schema_errors("Entitlement", entry) == []
        for rule_id in entry["rule_ids"]:
            definition = pack.public_rule(rule_id)
            assert definition is not None, rule_id
            assert contract.schema_errors("Rule", definition) == []
    assert {e["id"] for e in pack.catalogue()} == set(CORE)


def test_predicates_need_a_dated_view(pack):
    with pytest.raises(RuntimeError):
        pack.student_gates(Household(profiles.PROFILES["jamie"]))
