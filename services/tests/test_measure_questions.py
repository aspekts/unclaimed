"""Smoke test: the question timing script still runs, so it cannot rot outside CI."""

from __future__ import annotations

from scripts import measure_questions


def test_one_iteration_runs_with_no_pe_calls(capsys):
    report = measure_questions.main(runs=1)
    assert report["runs_per_group"] == 1 and report["pe_calls"] == 0
    for group in ("ten_person", "alex_open_exceptions", "alex_answered_replay"):
        assert set(report[group + "_seconds"]) == {"p50", "p95", "max"}
    assert '"pe_calls": 0' in capsys.readouterr().out
