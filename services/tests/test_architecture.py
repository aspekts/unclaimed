"""Layer boundary (ADR 0001): integration never depends on decision."""

from __future__ import annotations

import ast
from pathlib import Path

SERVICES = Path(__file__).resolve().parents[1]


def imported_roots(path: Path) -> set[str]:
    roots = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            roots |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            roots.add(node.module.split(".")[0])
    return roots


def test_integration_does_not_import_decision():
    offenders = [
        str(path.relative_to(SERVICES))
        for path in (SERVICES / "integration").rglob("*.py")
        if "decision" in imported_roots(path)
    ]
    assert offenders == []


def test_policyengine_is_imported_lazily_by_the_local_provider_only():
    eager = [
        str(path.relative_to(SERVICES))
        for path in (SERVICES / "decision").rglob("*.py")
        if imported_roots(path) & {"policyengine_uk", "policyengine_core"}
    ]
    assert eager == []
