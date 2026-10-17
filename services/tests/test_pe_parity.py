"""Opt-in exact parity for LocalProvider's reused tax-benefit system and batched situations.

uv run --extra policyengine pytest -m policyengine tests/test_pe_parity.py

Each synthetic household is calculated three ways and must match bit for bit (== on
floats, no tolerance): (a) a fresh policyengine_uk.Simulation, (b) LocalProvider with
reuse_system=True, run in sequence over one shared system, (c) every household batched
into one situation with suffixed IDs, under both the fresh and the reused path.
Synthetic inputs only; outputs are model estimates, not award determinations.
"""

from __future__ import annotations

import copy
import functools
import json
import socket
from itertools import product
from typing import Any

import pytest

from integration.policyengine import CalculationRequest, LocalProvider, load_manifest, load_snapshot
from integration.policyengine.metadata import DATA_DIR
from integration.policyengine.providers import _by_entity, fixture_request
from integration.policyengine.variables import ENTITY_GROUPS, OUTPUTS

pytestmark = pytest.mark.policyengine

PERIOD = "2026"
ALL_OUTPUTS = tuple(sorted(OUTPUTS))
GROUPS = tuple(ENTITY_GROUPS.values())
SEPARATOR = "__"
ALL_CLAIMS = {"uc": True, "cb": True, "ctr": True, "scp": True}


def _value(value: Any) -> dict[str, Any]:
    return {PERIOD: value}


def household(
    adults: list[tuple[int, float]],
    children: list[int] = (),
    *,
    rent: float | None = None,
    council_tax: float = 1400,
    savings: float = 0,
    claims: dict[str, bool] = ALL_CLAIMS,
    student: bool = False,
    uc_eligible: bool | None = None,
    local_authority: str = "GLASGOW_CITY",
) -> dict[str, Any]:
    """One benefit unit in one household, in PE situation shape."""
    people: dict[str, dict[str, Any]] = {}
    for index, (age, income) in enumerate(adults):
        person = {"age": _value(age), "employment_income": _value(income)}
        if student and index == 0:
            person["current_education"] = _value("TERTIARY")
        people[f"adult{index}"] = person
    for index, age in enumerate(children):
        people[f"child{index}"] = {"age": _value(age)}
    for person in people.values():
        person["would_claim_scp"] = _value(claims["scp"])
    benunit = {
        "members": list(people),
        "would_claim_uc": _value(claims["uc"]),
        "would_claim_child_benefit": _value(claims["cb"]),
        "would_claim_council_tax_reduction": _value(claims["ctr"]),
    }
    if uc_eligible is not None:
        benunit["is_uc_eligible"] = _value(uc_eligible)
    home = {
        "members": list(people),
        "region": _value("SCOTLAND"),
        "local_authority": _value(local_authority),
        "council_tax": _value(council_tax),
        "council_tax_band": _value("B"),
        "savings": _value(savings),
    }
    if rent is not None:
        home["rent"] = _value(rent)
    return {"people": people, "benunits": {"unit": benunit}, "households": {"home": home}}


def ten_person_household() -> dict[str, Any]:
    """Three benefit units: parents with five children, a student adult child, grandparents."""
    ages = {"parent0": 34, "parent1": 33, "kid0": 0, "kid1": 3, "kid2": 7, "kid3": 10}
    ages |= {"kid4": 15, "student": 19, "grand0": 70, "grand1": 68}
    incomes = {"parent0": 14000, "parent1": 6000, "student": 6000}
    people = {}
    for name, age in ages.items():
        people[name] = {
            "age": _value(age),
            "employment_income": _value(incomes.get(name, 0)),
            "would_claim_scp": _value(True),
        }
    people["student"]["current_education"] = _value("TERTIARY")
    claims = {
        "would_claim_uc": _value(True),
        "would_claim_child_benefit": _value(True),
        "would_claim_council_tax_reduction": _value(True),
    }
    benunits = {
        "family": {"members": ["parent0", "parent1", *(f"kid{i}" for i in range(5))], **claims},
        "student_unit": {"members": ["student"], **claims, "is_uc_eligible": _value(False)},
        "grandparents": {"members": ["grand0", "grand1"], **claims},
    }
    home = {
        "members": list(people),
        "region": _value("SCOTLAND"),
        "local_authority": _value("GLASGOW_CITY"),
        "rent": _value(7200),
        "council_tax": _value(1400),
        "council_tax_band": _value("B"),
        "savings": _value(20000),
    }
    return {"people": people, "benunits": benunits, "households": {"home": home}}


def build_grid() -> dict[str, dict[str, Any]]:
    """Synthetic households keyed by a readable ID (letters, digits and dashes only)."""
    grid: dict[str, dict[str, Any]] = {}
    rents = (None, 5400, 7200)
    bills = (0, 1050, 1400)
    child_sets = {0: [], 1: [3], 3: [0, 7, 15]}
    # Core grid: earnings x children x couple, cycling rent, bill and savings through it.
    for index, (income, kids, couple) in enumerate(
        product((0, 6000, 14000, 30000), (0, 1, 3), (False, True))
    ):
        adults = [(24, income)] + ([(26, 6000 if index % 4 == 1 else 0)] if couple else [])
        grid[f"e{income}-k{kids}-{'couple' if couple else 'single'}"] = household(
            adults,
            child_sets[kids],
            rent=rents[index % 3],
            council_tax=bills[(index // 3) % 3],
            savings=20000 if index % 5 == 0 else 0,
        )
    # Jamie-like single parent, 14000 earnings: every rent x bill combination.
    for rent, bill in product(rents, bills):
        grid[f"jamie-rent{rent or 'unset'}-ct{bill}"] = household(
            [(24, 14000)], [3], rent=rent, council_tax=bill
        )
    # Single children of each age.
    for age in (0, 7, 15):
        grid[f"single-parent-child{age}"] = household([(30, 6000)], [age], rent=5400)
    # Students, with and without the UC gate.
    for uc_eligible, label in ((None, "raw"), (False, "uc-gate")):
        grid[f"student-{label}"] = household(
            [(20, 6000)], rent=5400, student=True, uc_eligible=uc_eligible
        )
        grid[f"student-parent-{label}"] = household(
            [(22, 6000)], [3], rent=7200, student=True, uc_eligible=uc_eligible
        )
        grid[f"student-couple-{label}"] = household(
            [(21, 0), (23, 14000)], rent=7200, student=True, uc_eligible=uc_eligible
        )
    # Claim flag mixes.
    no_uc_scp = {"uc": False, "cb": True, "ctr": True, "scp": True}
    grid["claims-none"] = household(
        [(24, 14000)], [3], rent=7200, claims=dict.fromkeys(ALL_CLAIMS, False)
    )
    grid["claims-no-uc-scp"] = household([(24, 14000)], [3], rent=7200, claims=no_uc_scp)
    grid["claims-no-uc-scp-3kids"] = household([(24, 0)], [0, 7, 15], rent=7200, claims=no_uc_scp)
    grid["claims-no-cb"] = household(
        [(24, 6000)], [3], rent=5400, claims={**ALL_CLAIMS, "cb": False}
    )
    grid["claims-no-ctr"] = household(
        [(24, 6000)], [3], rent=5400, claims={**ALL_CLAIMS, "ctr": False}
    )
    grid["claims-no-scp"] = household(
        [(24, 6000)], [0, 7], rent=5400, claims={**ALL_CLAIMS, "scp": False}
    )
    # Savings above the UC lower capital limit.
    grid["savings-jamie"] = household([(24, 14000)], [3], rent=7200, savings=20000)
    # Region diagnostic: Scotland with an English local authority.
    for name, adults, kids in (
        ("maidstone-jamie", [(24, 14000)], [3]),
        ("maidstone-single", [(24, 6000)], []),
        ("maidstone-couple-3kids", [(30, 0), (31, 14000)], [0, 7, 15]),
    ):
        grid[name] = household(adults, kids, rent=7200, local_authority="MAIDSTONE")
    grid["ten-person"] = ten_person_household()
    return grid


def batch(grid: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Every household in one situation; each person/benunit/household ID gets a suffix."""
    merged: dict[str, dict[str, Any]] = {group: {} for group in GROUPS}
    for hid, situation in grid.items():
        for group in GROUPS:
            for entity_id, body in situation[group].items():
                body = copy.deepcopy(body)
                if "members" in body:
                    body["members"] = [f"{m}{SEPARATOR}{hid}" for m in body["members"]]
                merged[group][f"{entity_id}{SEPARATOR}{hid}"] = body
    return merged


def unbatch(outputs: dict[str, dict[str, Any]], hid: str) -> dict[str, dict[str, Any]]:
    suffix = f"{SEPARATOR}{hid}"
    return {
        name: {key.removesuffix(suffix): v for key, v in values.items() if key.endswith(suffix)}
        for name, values in outputs.items()
    }


def fresh_outputs(situation: dict[str, Any]) -> dict[str, dict[str, Any]]:
    from policyengine_uk import Simulation

    simulation = Simulation(situation=copy.deepcopy(situation))
    return {name: _by_entity(simulation, name, PERIOD) for name in ALL_OUTPUTS}


GRID = build_grid()


@functools.cache
def expected_outputs(hid: str) -> dict[str, dict[str, Any]]:
    """Reference: a fresh policyengine_uk.Simulation for the household on its own."""
    return fresh_outputs(GRID[hid])


@pytest.fixture(scope="module", autouse=True)
def no_network():
    def refuse(*_args, **_kwargs):
        raise RuntimeError("network disabled in local model tests")

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(socket, "create_connection", refuse)
        patch.setattr(socket.socket, "connect", refuse)
        yield


@pytest.fixture(scope="module")
def reused(no_network):
    pytest.importorskip("policyengine_uk")
    provider = LocalProvider(load_snapshot(), reuse_system=True)
    provider.warm()
    return provider


@pytest.fixture(scope="module")
def fresh(no_network):
    pytest.importorskip("policyengine_uk")
    provider = LocalProvider(load_snapshot(), reuse_system=False)
    provider.warm()
    return provider


def signature(situation: dict[str, Any]) -> tuple:
    """Which variables each entity group sets. Batches are exact only within one signature."""
    return tuple(
        (group, frozenset(name for body in situation[group].values() for name in body))
        for group in GROUPS
    )


@pytest.fixture(scope="module")
def batched(reused) -> dict[str, dict[str, dict[str, Any]]]:
    """All households in one situation, via the reused system and via a fresh simulation."""
    request = CalculationRequest(batch(GRID), PERIOD, ALL_OUTPUTS)
    return {
        "reused": reused.calculate(request).outputs,
        "fresh": fresh_outputs(request.situation),
    }


@pytest.fixture(scope="module")
def batched_by_signature(reused) -> dict[str, dict[str, dict[str, Any]]]:
    """One batch per input signature, merged back into one outputs dict."""
    groups: dict[tuple, dict[str, dict[str, Any]]] = {}
    for hid, situation in GRID.items():
        groups.setdefault(signature(situation), {})[hid] = situation
    merged: dict[str, dict[str, Any]] = {name: {} for name in ALL_OUTPUTS}
    for members in groups.values():
        outputs = reused.calculate(CalculationRequest(batch(members), PERIOD, ALL_OUTPUTS)).outputs
        for name, values in outputs.items():
            merged[name] |= values
    return merged


# Mixed-signature batch: is_uc_eligible=false on the uc-gate students makes core's
# SimulationBuilder store is_uc_eligible as an input for EVERY benunit in the situation,
# so benunits that did not set it get the default (False) instead of the formula, and
# their UC drops to 0 (CTR and net income follow). Same for current_education.
MIXED_BATCH_FAILURES = frozenset(
    [
        "e0-k0-couple",
        "e0-k1-single",
        "e0-k1-couple",
        "e0-k3-single",
        "e6000-k0-single",
        "e6000-k0-couple",
        "e6000-k1-single",
        "e6000-k1-couple",
        "e6000-k3-couple",
        "e14000-k0-couple",
        "e14000-k1-single",
        "e14000-k3-single",
        "e14000-k3-couple",
        "e30000-k3-single",
        "e30000-k3-couple",
        "jamie-rentunset-ct0",
        "jamie-rentunset-ct1050",
        "jamie-rentunset-ct1400",
        "jamie-rent5400-ct0",
        "jamie-rent5400-ct1050",
        "jamie-rent5400-ct1400",
        "jamie-rent7200-ct0",
        "jamie-rent7200-ct1050",
        "jamie-rent7200-ct1400",
        "single-parent-child0",
        "single-parent-child7",
        "single-parent-child15",
        "student-raw",
        "student-parent-raw",
        "student-couple-raw",
        "claims-no-cb",
        "claims-no-ctr",
        "claims-no-scp",
        "maidstone-jamie",
        "maidstone-single",
        "maidstone-couple-3kids",
    ]
)


def _mixed_batch_param(hid: str):
    if hid not in MIXED_BATCH_FAILURES:
        return hid
    reason = "partial is_uc_eligible input defaults other benunits to False in a batch"
    return pytest.param(hid, marks=pytest.mark.xfail(strict=True, reason=reason))


def test_grid_covers_the_brief():
    assert len(GRID) >= 40
    people = [p for s in GRID.values() for p in s["people"].values()]
    homes = [h for s in GRID.values() for h in s["households"].values()]
    incomes = {p["employment_income"][PERIOD] for p in people if "employment_income" in p}
    assert {0, 6000, 14000, 30000} <= incomes
    assert {0, 3, 7, 15} <= {p["age"][PERIOD] for p in people}
    assert {None, 5400, 7200} == {h.get("rent", {}).get(PERIOD) for h in homes}
    assert {0, 1050, 1400} == {h["council_tax"][PERIOD] for h in homes}
    assert {0, 20000} == {h["savings"][PERIOD] for h in homes}
    assert {"GLASGOW_CITY", "MAIDSTONE"} == {h["local_authority"][PERIOD] for h in homes}
    assert max(len(s["people"]) for s in GRID.values()) == 10


@pytest.mark.parametrize("hid", list(GRID))
def test_reused_system_matches_fresh_simulation(reused, hid):
    situation = GRID[hid]
    request = CalculationRequest(situation, PERIOD, ALL_OUTPUTS)
    assert reused.calculate(request).outputs == expected_outputs(hid)


@pytest.mark.parametrize("hid", [_mixed_batch_param(hid) for hid in GRID])
def test_one_mixed_batch_matches_fresh_simulation(batched, hid):
    expected = expected_outputs(hid)
    assert unbatch(batched["reused"], hid) == expected, "batched (reused) differs"
    assert unbatch(batched["fresh"], hid) == expected, "batched (fresh) differs"


@pytest.mark.parametrize("hid", list(GRID))
def test_batches_by_input_signature_match_fresh_simulation(batched_by_signature, hid):
    assert unbatch(batched_by_signature, hid) == expected_outputs(hid)


@pytest.mark.parametrize("entry", load_manifest()["fixtures"], ids=lambda e: e["path"])
def test_reuse_flag_does_not_change_recorded_fixtures(reused, fresh, entry):
    fixture = json.loads((DATA_DIR / entry["path"]).read_text())
    request = fixture_request(fixture)
    reused_result, fresh_result = reused.calculate(request), fresh.calculate(request)
    assert reused_result.outputs == fresh_result.outputs == fixture["outputs"]
