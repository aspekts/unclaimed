"""Calculation time budget: a slow model is a typed adapter failure, never a hang or a guess.

Budgets are injected in milliseconds and slow providers block on an event, so nothing here
sleeps for the real 2s budget.
"""

from __future__ import annotations

import json
import threading
import time

import pytest

from decision import profiles
from decision.assessment import Dependencies, assess, pe_source
from decision.envelope import ApiError
from decision.invariants import assessment_errors
from decision.rules import standin
from integration.policyengine import AdapterError, FailureKind, LocalProvider, make_provider
from integration.policyengine.deadline import Budget, call_within
from integration.policyengine.metadata import DATA_DIR
from integration.policyengine.providers import fixture_request, load_manifest
from integration.sources.standins import SyntheticBandBills, SyntheticOffers

QUICK = Budget(calculation_seconds=0.05, total_seconds=5.0)


class Slow:
    """Delegates to the fixture provider only once `release` is set."""

    def __init__(self):
        self.inner = make_provider("fixture")
        self.snapshot, self.name = self.inner.snapshot, "slow"
        self.release = threading.Event()
        self.calls = 0

    def calculate(self, request):
        self.calls += 1
        self.release.wait(5)
        return self.inner.calculate(request)

    def health(self):
        return self.inner.health()


@pytest.fixture
def slow():
    provider = Slow()
    yield provider
    provider.release.set()  # let abandoned workers finish


def deps(provider, budget=QUICK):
    return Dependencies(provider, standin.load(), SyntheticBandBills(), SyntheticOffers(), budget)


def plan(body):
    return [a["entitlement_id"] for a in body["data"]["actions"]]


# Configuration


def test_budget_defaults_follow_the_architecture():
    assert Budget.from_env({}) == Budget(2.0, 5.0)
    env = {"UNCLAIMED_PE_BUDGET_SECONDS": "0.5", "UNCLAIMED_ASSESSMENT_DEADLINE_SECONDS": " 3 "}
    assert Budget.from_env(env) == Budget(0.5, 3.0)


@pytest.mark.parametrize("raw", ["0", "0.001", "-1", "two", "inf", "nan"])
def test_invalid_budget_fails_at_startup(raw):
    with pytest.raises(ValueError, match="UNCLAIMED_PE_BUDGET_SECONDS"):
        Budget.from_env({"UNCLAIMED_PE_BUDGET_SECONDS": raw})


def test_budget_longer_than_the_total_deadline_fails_at_startup():
    env = {"UNCLAIMED_PE_BUDGET_SECONDS": "6", "UNCLAIMED_ASSESSMENT_DEADLINE_SECONDS": "5"}
    with pytest.raises(ValueError, match="must not exceed"):
        Budget.from_env(env)


def test_calculation_budget_never_outlives_the_total_deadline():
    now = time.monotonic()
    assert Budget(2.0, 5.0).calculation_deadline(now) <= now + 2.0 + 0.01
    # Most of the total deadline already spent: only what remains is available.
    assert Budget(2.0, 5.0).calculation_deadline(now - 4.9) <= now + 0.11


# call_within


def test_fast_call_returns_its_result_and_errors_propagate():
    deadline = time.monotonic() + 1
    assert call_within(lambda: 42, deadline) == 42

    def fails():
        raise AdapterError(FailureKind.NULL_OUTPUT)

    with pytest.raises(AdapterError) as caught:
        call_within(fails, deadline)
    assert caught.value.kind is FailureKind.NULL_OUTPUT


def test_slow_call_is_a_timeout_at_the_deadline():
    gate = threading.Event()
    started = time.monotonic()
    with pytest.raises(AdapterError) as caught:
        call_within(lambda: gate.wait(5), started + 0.05)
    gate.set()
    assert caught.value.kind is FailureKind.TIMEOUT
    assert time.monotonic() - started < 0.5


def test_spent_budget_is_not_dispatched():
    calls = []
    with pytest.raises(AdapterError) as caught:
        call_within(lambda: calls.append(1), time.monotonic() - 0.01)
    assert caught.value.kind is FailureKind.TIMEOUT and calls == []


# Through the assessment


def test_slow_model_is_an_adapter_error_and_independent_results_survive(slow):
    started = time.monotonic()
    body = assess(profiles.request("jamie", mode="live"), deps(slow))
    assert time.monotonic() - started < 0.5
    assert slow.calls == 1
    assert assessment_errors(body) == []
    assert [e["code"] for e in body["errors"]] == ["ADAPTER_ERROR"]
    assert body["degraded"] is True
    data = body["data"]
    assert data["omitted_entitlement_ids"] == [
        "council-tax-reduction",
        "scottish-child-payment",
        "universal-credit",
    ]
    assert data["model_version"] is None
    assert plan(body)[0] == "council-tax-relief"
    assert not {"universal-credit", "scottish-child-payment", "council-tax-reduction"} & set(
        plan(body)
    )
    # No money is invented for the model's claims.
    assert data["council_tax_liability"]["ctr_annual_pence"] is None
    assert pe_source()["id"] not in {s["id"] for s in data["sources"]}


def test_slow_model_with_nothing_independent_is_503(slow):
    request = profiles.request("jamie", mode="live")
    request["facts"]["council_tax"] = {"existing_route": "single_person_discount"}
    request["facts"]["broadband"] = {"service_available": False}
    with pytest.raises(ApiError) as failure:
        assess(request, deps(slow))
    assert failure.value.status == 503


def test_total_deadline_caps_the_calculation_budget(slow):
    body = assess(profiles.request("jamie", mode="live"), deps(slow, Budget(30.0, 0.05)))
    assert [e["code"] for e in body["errors"]] == ["ADAPTER_ERROR"]


def test_a_model_within_budget_is_unaffected():
    provider = make_provider("fixture")
    # The default budget: this test is about the happy path, not timing. Fixtures load before
    # the clock starts, but thread start-up and scheduling on a shared CI runner can exceed
    # QUICK's 50ms. The Slow tests above cover the timeout itself.
    body = assess(profiles.request("jamie", mode="live"), deps(provider, Budget(2.0, 5.0)))
    assert body["errors"] == [] and body["data"]["model_version"] == "2.135.3"
    assert pe_source()["id"] in {s["id"] for s in body["data"]["sources"]}


# Local provider: an abandoned call still holds the shared-system lock


class StuckModel:
    """A LocalProvider whose simulation blocks on `gate`, counting simulations started."""

    def __init__(self, monkeypatch, lock_timeout):
        snapshot = make_provider("fixture").snapshot
        self.local = LocalProvider(snapshot, lock_timeout=lock_timeout)
        monkeypatch.setattr(self.local, "installed_version", lambda: snapshot.model_version)
        self.local._simulation_cls = object  # warm() has run; no real model needed
        monkeypatch.setattr(self.local, "_simulation", self.simulate)
        self.gate, self.entered, self.simulations = threading.Event(), threading.Event(), 0
        fixture = json.loads((DATA_DIR / load_manifest()["fixtures"][0]["path"]).read_text())
        self.request = fixture_request(fixture)

    def simulate(self, _situation):
        self.simulations += 1
        self.entered.set()  # called with the shared-system lock held
        self.gate.wait(5)
        raise RuntimeError("model failure")

    def kind(self, deadline_seconds):
        with pytest.raises(AdapterError) as caught:
            call_within(
                lambda: self.local.calculate(self.request), time.monotonic() + deadline_seconds
            )
        return caught.value.kind

    def finish(self):
        """Release the abandoned call and wait for every calculation worker to exit."""
        self.gate.set()
        for worker in threading.enumerate():
            if worker.name == "pe-calculation":
                worker.join(2)


@pytest.fixture
def stuck(monkeypatch):
    model = StuckModel(monkeypatch, lock_timeout=0.05)
    yield model
    model.gate.set()


def test_abandoned_local_call_delays_but_never_deadlocks_the_next(stuck):
    # The first call overruns and is abandoned, still holding the lock.
    assert stuck.kind(0.2) is FailureKind.TIMEOUT
    assert stuck.entered.wait(1) and stuck.local._lock.locked()
    # The next waits only lock_timeout for it, then fails typed instead of queuing.
    started = time.monotonic()
    with pytest.raises(AdapterError) as caught:
        stuck.local.calculate(stuck.request)
    assert caught.value.kind is FailureKind.TIMEOUT
    assert time.monotonic() - started < 0.5
    # Once the abandoned call finishes, the lock is free and later calls run normally.
    stuck.finish()
    assert not stuck.local._lock.locked()
    assert stuck.kind(1.0) is FailureKind.MALFORMED_OUTPUT
    assert not stuck.local._lock.locked()


def test_abandoned_callers_do_not_queue_wasted_simulations(monkeypatch):
    # lock_timeout far longer than each caller's budget: workers must follow the caller.
    stuck = StuckModel(monkeypatch, lock_timeout=0.5)
    try:
        assert stuck.kind(0.2) is FailureKind.TIMEOUT
        assert stuck.entered.wait(1)
        started = time.monotonic()
        assert [stuck.kind(0.05) for _ in range(5)] == [FailureKind.TIMEOUT] * 5
        assert time.monotonic() - started < 0.5
    finally:
        stuck.finish()
    # Only the first call ever simulated; the others gave up with their callers.
    assert stuck.simulations == 1
    assert not stuck.local._lock.locked()


def test_warm_lock_wait_is_bounded(stuck):
    stuck.local._simulation_cls = None
    stuck.local._warm_lock.acquire()  # an abandoned cold build still in progress
    try:
        with pytest.raises(AdapterError) as caught:
            stuck.local.warm()
        assert caught.value.kind is FailureKind.TIMEOUT
        assert stuck.kind(0.05) is FailureKind.TIMEOUT
    finally:
        stuck.local._warm_lock.release()
        stuck.finish()
    assert stuck.simulations == 0
