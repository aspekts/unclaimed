"""Time budget for model calculations (architecture: 5s total deadline, 2s local budget).

    UNCLAIMED_PE_BUDGET_SECONDS           local calculation budget per assessment (default 2)
    UNCLAIMED_ASSESSMENT_DEADLINE_SECONDS total assessment deadline (default 5)

There is no hosted fallback to spend the remainder on: ADR 0007 keeps it disabled.

A provider call cannot be interrupted, so `call_within` runs it on a daemon thread and stops
waiting at the deadline. The abandoned call finishes in the background and its result is
discarded. For the local model that means it keeps the shared-system lock until it finishes.
The worker can read its caller's deadline (`current_deadline`), so LocalProvider waits for
the lock no longer than the caller will, and skips a simulation nobody is waiting for. A
stuck call delays later requests (each fails as a timeout) but never deadlocks them, queues
wasted work behind itself or shares a half-built simulation.
"""

from __future__ import annotations

import os
import threading
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass

from integration.policyengine.types import AdapterError, FailureKind

LOCAL_BUDGET_SECONDS = 2.0
TOTAL_DEADLINE_SECONDS = 5.0
MIN_SECONDS = 0.01  # below this every calculation would time out

_deadline = threading.local()


@dataclass(frozen=True)
class Budget:
    calculation_seconds: float = LOCAL_BUDGET_SECONDS
    total_seconds: float = TOTAL_DEADLINE_SECONDS

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> Budget:
        env = os.environ if environ is None else environ
        budget = cls(
            calculation_seconds=_seconds(
                env, "UNCLAIMED_PE_BUDGET_SECONDS", cls.calculation_seconds
            ),
            total_seconds=_seconds(env, "UNCLAIMED_ASSESSMENT_DEADLINE_SECONDS", cls.total_seconds),
        )
        if budget.calculation_seconds > budget.total_seconds:
            raise ValueError(
                "UNCLAIMED_PE_BUDGET_SECONDS must not exceed UNCLAIMED_ASSESSMENT_DEADLINE_SECONDS"
            )
        return budget

    def calculation_deadline(self, assessment_started: float) -> float:
        """Monotonic time by which every calculation for one assessment must have returned."""
        return min(
            time.monotonic() + self.calculation_seconds, assessment_started + self.total_seconds
        )


def _seconds(env: Mapping[str, str], name: str, default: float) -> float:
    raw = env.get(name, "").strip()
    if not raw:
        return default
    try:
        value = float(raw)
    except ValueError:
        value = 0.0
    if not MIN_SECONDS <= value < float("inf"):
        # Fail at startup rather than silently running without a usable deadline.
        raise ValueError(f"{name} must be at least {MIN_SECONDS} seconds")
    return value


def current_deadline() -> float | None:
    """The monotonic deadline of the `call_within` running on this thread, if any."""
    return getattr(_deadline, "value", None)


def wait_seconds(limit: float) -> float:
    """How long this thread may block: `limit`, cut to its caller's remaining deadline."""
    deadline = current_deadline()
    return limit if deadline is None else min(limit, deadline - time.monotonic())


def call_within[T](fn: Callable[[], T], deadline: float) -> T:
    """Return fn() if it finishes before the monotonic `deadline`, else raise a TIMEOUT."""
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise AdapterError(FailureKind.TIMEOUT, ["no calculation budget left"])
    results: list[T] = []
    errors: list[BaseException] = []

    def run() -> None:
        _deadline.value = deadline
        try:
            results.append(fn())
        except BaseException as exc:  # re-raised in the caller's thread
            errors.append(exc)

    worker = threading.Thread(target=run, name="pe-calculation", daemon=True)
    worker.start()
    worker.join(remaining)
    if worker.is_alive():
        raise AdapterError(FailureKind.TIMEOUT, ["calculation exceeded its budget"])
    if errors:
        raise errors[0]
    return results[0]
