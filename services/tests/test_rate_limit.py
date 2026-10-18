"""Rate limiting: per-client token buckets, checked first, keyed without raw addresses."""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from decision import contract
from decision.app import create_app
from decision.rate_limit import RateLimitConfig, RateLimiter
from integration.policyengine import make_provider
from integration.sources.standins import SyntheticCouncilResolver
from tests.conftest import assert_contract

ASSESS = "/v1/assessments"
COUNCILS = "/v1/councils/resolve"
ENTITLEMENTS = "/v1/entitlements"
HEALTH = "/v1/sources/health"


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def limited(clock: Clock, **config) -> RateLimiter:
    return RateLimiter(RateLimitConfig(**config), clock=clock)


def client_for(limiter: RateLimiter, host: str = "203.0.113.7") -> TestClient:
    app = create_app(
        make_provider("fixture"),
        resolver=SyntheticCouncilResolver(),  # no live network in CI
        limiter=limiter,
    )
    return TestClient(app, raise_server_exceptions=False, client=(host, 50000))


def council(client, **headers):
    return client.post(
        COUNCILS,
        content=json.dumps({"postcode": "G1 1AA"}),
        headers={"content-type": "application/json", **headers},
    )


def assert_rate_limited(response, template: str) -> None:
    assert response.status_code == 429
    body = assert_contract(response, template)
    assert body["data"] is None and body["degraded"] is False
    assert body["errors"] == [
        {"code": "RATE_LIMITED", "message": "Request could not be completed.", "details": []}
    ]
    assert int(response.headers["retry-after"]) >= 1
    assert not [h for h in response.headers if h.lower().startswith("x-ratelimit")]


def test_limit_is_hit_exactly_at_n_plus_one():
    clock = Clock()
    with client_for(limited(clock, per_minute=5, post_per_minute=0)) as client:
        for _ in range(5):
            assert client.get(ENTITLEMENTS).status_code == 200
        response = client.get(ENTITLEMENTS)
    assert_rate_limited(response, ENTITLEMENTS)
    # One token refills every 12 s.
    assert response.headers["retry-after"] == "12"


def test_tokens_refill_over_time():
    clock = Clock()
    with client_for(limited(clock, per_minute=3, post_per_minute=0)) as client:
        for _ in range(3):
            client.get(HEALTH)
        assert client.get(HEALTH).status_code == 429
        clock.now += 19.9
        assert client.get(HEALTH).headers["retry-after"] == "1"
        clock.now += 0.1
        assert client.get(HEALTH).status_code == 200
        assert client.get(HEALTH).status_code == 429
        # A long idle period refills only up to the burst.
        clock.now += 3600
        assert [client.get(HEALTH).status_code for _ in range(4)] == [200, 200, 200, 429]


def test_post_bucket_is_stricter_than_the_general_bucket():
    clock = Clock()
    with client_for(limited(clock, per_minute=10, post_per_minute=2)) as client:
        assert [council(client).status_code for _ in range(3)] == [200, 200, 429]
        assert_rate_limited(council(client), COUNCILS)
        # GETs still draw on the general bucket: 10 minus the two admitted POSTs.
        assert [client.get(ENTITLEMENTS).status_code for _ in range(9)] == [200] * 8 + [429]


def test_separate_clients_are_independent():
    clock = Clock()
    limiter = limited(clock, per_minute=1, post_per_minute=0)
    with client_for(limiter, "198.51.100.1") as first, client_for(limiter, "198.51.100.2") as two:
        assert first.get(HEALTH).status_code == 200
        assert first.get(HEALTH).status_code == 429
        assert two.get(HEALTH).status_code == 200


@pytest.mark.parametrize("trust", [False, True])
def test_forwarded_for_is_used_only_when_trusted(trust):
    clock = Clock()
    limiter = limited(clock, per_minute=1, post_per_minute=0, trust_proxy=trust)
    with client_for(limiter) as client:
        first = client.get(HEALTH, headers={"x-forwarded-for": "192.0.2.50, 198.51.100.9"})
        # Same right-most hop behind a spoofed left-most entry: the same client.
        same = client.get(HEALTH, headers={"x-forwarded-for": "192.0.2.99, 198.51.100.9"})
        other = client.get(HEALTH, headers={"x-forwarded-for": "198.51.100.10"})
    assert first.status_code == 200
    assert same.status_code == 429
    # Untrusted, every request is the one socket peer; trusted, the new hop is a new client.
    assert other.status_code == (200 if trust else 429)


def test_trust_proxy_comes_from_the_environment():
    assert RateLimitConfig.from_env({}).trust_proxy is False
    assert RateLimitConfig.from_env({"UNCLAIMED_TRUST_PROXY": "true"}).trust_proxy is False
    assert RateLimitConfig.from_env({"UNCLAIMED_TRUST_PROXY": "1"}).trust_proxy is True


def test_env_limits_and_defaults():
    default = RateLimitConfig.from_env({})
    assert (default.per_minute, default.post_per_minute) == (60, 20)
    env = {"UNCLAIMED_RATE_LIMIT_PER_MINUTE": "0", "UNCLAIMED_RATE_LIMIT_POST_PER_MINUTE": "5"}
    assert RateLimitConfig.from_env(env) == RateLimitConfig(per_minute=0, post_per_minute=5)
    with pytest.raises(ValueError):
        RateLimitConfig.from_env({"UNCLAIMED_RATE_LIMIT_PER_MINUTE": "-1"})


def test_over_limit_large_body_is_429_not_413():
    clock = Clock()
    payload = b'{"pad":"' + b"x" * (64 * 1024) + b'"}'
    with client_for(limited(clock, per_minute=1, post_per_minute=1)) as client:
        assert council(client).status_code == 200
        headers = {"content-type": "application/json"}
        response = client.post(ASSESS, content=payload, headers=headers)
    assert_rate_limited(response, ASSESS)


def test_unknown_routes_are_limited():
    clock = Clock()
    with client_for(limited(clock, per_minute=1, post_per_minute=0)) as client:
        assert client.get("/v1/nothing").status_code == 404
        response = client.get("/v1/nothing")
    assert response.status_code == 429
    assert response.headers["cache-control"] == "no-store"
    assert int(response.headers["retry-after"]) >= 1
    assert contract.schema_errors("ErrorEnvelope", response.json()) == []


def test_zero_disables_each_limit():
    clock = Clock()
    with client_for(limited(clock, per_minute=0, post_per_minute=0)) as client:
        assert {client.get(HEALTH).status_code for _ in range(50)} == {200}
    with client_for(limited(clock, per_minute=0, post_per_minute=1)) as client:
        assert {client.get(HEALTH).status_code for _ in range(50)} == {200}
        assert [council(client).status_code for _ in range(2)] == [200, 429]


def test_bucket_cap_evicts_the_least_recently_seen_client():
    clock = Clock()
    limiter = limited(clock, per_minute=1, post_per_minute=0, max_clients=2)
    keys = [bytes([i]) * 32 for i in range(3)]
    assert limiter.check(keys[0], False) is None
    assert limiter.check(keys[1], False) is None
    assert limiter.check(keys[0], False) == 60  # touched: keys[1] is now the oldest
    assert limiter.check(keys[2], False) is None
    assert list(limiter._clients) == [keys[0], keys[2]]
    # The evicted client starts again with a full bucket.
    assert limiter.check(keys[1], False) is None
    assert len(limiter._clients) == 2


def test_idle_clients_are_dropped():
    clock = Clock()
    limiter = limited(clock, per_minute=1, post_per_minute=0)
    limiter.check(b"a" * 32, False)
    clock.now += 601
    limiter.check(b"b" * 32, False)
    assert list(limiter._clients) == [b"b" * 32]


def test_raw_address_never_reaches_limiter_state():
    clock = Clock()
    host = "203.0.113.77"
    forwarded = "192.0.2.123"
    limiter = limited(clock, per_minute=5, post_per_minute=5, trust_proxy=True)
    with client_for(limiter, host) as client:
        client.get(HEALTH)
        council(client, **{"x-forwarded-for": forwarded})
    assert len(limiter._clients) == 2
    # Everything the limiter holds: its own attributes, every key and every bucket field.
    held = [vars(limiter)["config"], *limiter._clients]
    for c in limiter._clients.values():
        held += [c.seen, *(getattr(b, f) for b in (c.general, c.post) for f in b.__slots__)]
    for address in (host, forwarded):
        assert address not in repr(held)
        assert all(address.encode() not in key for key in limiter._clients)
    assert all(len(key) == 32 for key in limiter._clients)


def test_keys_change_with_each_process_secret():
    clock = Clock()
    first, second = limited(clock), limited(clock)

    class Peer:
        client = type("Addr", (), {"host": "203.0.113.7"})()
        headers = {}

    assert first.client_key(Peer()) == first.client_key(Peer())
    assert first.client_key(Peer()) != second.client_key(Peer())
