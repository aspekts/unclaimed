"""Predicates for the Glasgow City 2026/27 draft pack (data/rules/glasgow-2026-27-draft/).

Official sources and parameters live in the JSON. The logic is the stand-in's, bound to
the draft pack's rule IDs, until Kay's two-person review replaces or confirms it
(ADR 0010). The pack stays unverified, so assessments using it remain degraded.
"""

from __future__ import annotations

from functools import cache

from decision.rules import standin
from decision.rules.loader import LoadedRulePack, load_pack

VERSION = "glasgow-2026-27-draft"
PREDICATES = {
    "uc-student-exclusion": standin.uc_student_gate,
    "ctr-student-exclusion": standin.ctr_student_gate,
    "student-income-unmodelled": standin.student_income,
    "council-tax-liability-route": standin.council_tax_route,
    "scp-eligible-child": standin.scp_child,
    "ypfbt-age-range": standin.bus_travel,
    "broadband-social-tariff-offer": standin.broadband,
}


@cache
def load() -> LoadedRulePack:
    return load_pack(VERSION, PREDICATES)
