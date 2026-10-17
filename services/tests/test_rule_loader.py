"""Hybrid rule-pack loader (ADR 0010): refusal cases and date disabling."""

from __future__ import annotations

import copy
import hashlib
import json
from datetime import date

import pytest

from decision import profiles
from decision.household import Household
from decision.rules import standin
from decision.rules.loader import RULES_DIR, PackError, load_pack

VERSION = standin.VERSION
PACK = json.loads((RULES_DIR / VERSION / "pack.json").read_text())


def write(tmp_path, document, sha=None):
    """A temporary rules directory holding `document` with a matching (or given) hash."""
    raw = (json.dumps(document, indent=2) + "\n").encode()
    (tmp_path / VERSION).mkdir()
    (tmp_path / VERSION / "pack.json").write_bytes(raw)
    entry = {"version": VERSION, "path": f"{VERSION}/pack.json", "label": "synthetic"}
    entry["sha256"] = sha or hashlib.sha256(raw).hexdigest()
    manifest = {"schema": "unclaimed.rule-manifest/1", "packs": [entry]}
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    return tmp_path


def load(tmp_path, document, predicates=None, sha=None):
    return load_pack(VERSION, predicates or standin.PREDICATES, write(tmp_path, document, sha))


def edited(edit):
    document = copy.deepcopy(PACK)
    edit(document)
    return document


def rule(document, rule_id):
    return next(r for r in document["rules"] if r["id"] == rule_id)


def test_committed_pack_loads_and_matches_its_manifest():
    pack = standin.load()
    manifest = json.loads((RULES_DIR / "manifest.json").read_text())
    assert pack.sha256 == manifest["packs"][0]["sha256"]


def test_hash_mismatch_is_refused(tmp_path):
    with pytest.raises(PackError, match="hash"):
        load(tmp_path, PACK, sha="0" * 64)


@pytest.mark.parametrize(
    ("edit", "message"),
    [
        (lambda d: d["rules"].pop(), "has no rule"),
        (lambda d: rule(d, "synthetic-bus-age").update(id="synthetic-bus-age-2"), "no rule"),
        (lambda d: rule(d, "synthetic-bus-age").update(role="mystery"), "unknown role"),
        (lambda d: d["entitlements"][0]["rule_ids"].append("ghost"), "does not resolve"),
        (lambda d: d["entitlements"][0]["source_ids"].append("ghost"), "does not resolve"),
        (
            lambda d: d["entitlements"][0]["prerequisite_ids"].append("scottish-child-payment"),
            "cycle",
        ),
        (lambda d: d["questions"].append({**d["questions"][0]}), "duplicated"),
        (
            lambda d: rule(d, "synthetic-uc-student-gate")["params"][
                "exception_question_ids"
            ].append("made-up"),
            "does not resolve",
        ),
        (
            lambda d: rule(d, "synthetic-bus-age").update(effective_from="2027-04-01"),
            "ends before it starts",
        ),
        (lambda d: rule(d, "synthetic-bus-age").update(verification="trust-me"), "verification"),
    ],
)
def test_broken_packs_are_refused(tmp_path, edit, message):
    with pytest.raises(PackError, match=message):
        load(tmp_path, edited(edit))


def test_rule_without_a_predicate_is_refused(tmp_path):
    predicates = {k: v for k, v in standin.PREDICATES.items() if k != "synthetic-bus-age"}
    with pytest.raises(PackError, match="synthetic-bus-age has no predicate"):
        load(tmp_path, PACK, predicates)


def test_rule_outside_its_dates_yields_unknown_not_a_conclusion(tmp_path):
    document = edited(
        lambda d: rule(d, "synthetic-uc-student-gate").update(effective_to="2026-09-30")
    )
    pack = load(tmp_path, document).on(date(2026, 10, 17))
    gates = pack.student_gates(Household(profiles.PROFILES["alex-all-student-flat"]))
    assert gates.uc.status == "unknown"  # was fail while in effect
    assert gates.ctr.status == "fail"  # other rules are unaffected


def test_undated_rule_is_disabled(tmp_path):
    document = edited(lambda d: rule(d, "synthetic-bus-age").update(effective_to=None))
    pack = load(tmp_path, document).on(date(2026, 10, 17))
    value = pack.bus_travel(Household(profiles.PROFILES["alex-all-student-flat"]))
    assert value.evaluation.status == "unknown" and value.annual_value_pence is None


def test_numbers_come_from_the_pack(tmp_path):
    document = edited(lambda d: rule(d, "synthetic-bus-age")["params"].update(max_age=19))
    pack = load(tmp_path, document).on(date(2026, 10, 17))
    alex = Household(profiles.PROFILES["alex-all-student-flat"])  # both aged 20
    assert pack.bus_travel(alex).evaluation.status == "fail"
    assert standin.load().on(date(2026, 10, 17)).bus_travel(alex).evaluation.status == "pass"
