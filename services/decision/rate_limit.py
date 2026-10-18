"""Per-client token buckets, checked before any route reads the request body.

Every request draws from a general bucket; the expensive POST routes also draw from a
stricter one. Clients are keyed by an HMAC of their address under a random per-process
secret, so the limiter never holds a raw address and its keys mean nothing after a
restart. Nothing here is logged, and a 429 adds only `Retry-After`.
"""

from __future__ import annotations

import hashlib
import hmac
import math
import os
import secrets
import threading
import time
from collections import OrderedDict
from collections.abc import Callable, Mapping
from dataclasses import dataclass

from starlette.requests import Request
from starlette.types import ASGIApp, Receive, Scope, Send

from decision.envelope import ApiError, Code, error_response

EXPENSIVE_POSTS = frozenset({"/v1/assessments", "/v1/questions/next", "/v1/councils/resolve"})


@dataclass(frozen=True)
class RateLimitConfig:
    """Limits are requests per minute with an equal burst; 0 disables that limit."""

    per_minute: int = 60
    post_per_minute: int = 20
    trust_proxy: bool = False
    max_clients: int = 10_000
    idle_seconds: float = 600.0

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> RateLimitConfig:
        env = os.environ if environ is None else environ
        post = _limit(env, "UNCLAIMED_RATE_LIMIT_POST_PER_MINUTE", cls.post_per_minute)
        return cls(
            per_minute=_limit(env, "UNCLAIMED_RATE_LIMIT_PER_MINUTE", cls.per_minute),
            post_per_minute=post,
            trust_proxy=env.get("UNCLAIMED_TRUST_PROXY", "0").strip() == "1",
        )

    @classmethod
    def disabled(cls) -> RateLimitConfig:
        return cls(per_minute=0, post_per_minute=0)


def _limit(env: Mapping[str, str], name: str, default: int) -> int:
    raw = env.get(name, "").strip()
    if not raw:
        return default
    if not raw.isdigit():
        # Fail at startup rather than silently running unlimited.
        raise ValueError(f"{name} must be a non-negative integer")
    return int(raw)


class _Bucket:
    __slots__ = ("tokens", "updated")

    def __init__(self, capacity: int, now: float):
        self.tokens = float(capacity)
        self.updated = now

    def refill(self, capacity: int, now: float) -> None:
        rate = capacity / 60.0
        self.tokens = min(capacity, self.tokens + (now - self.updated) * rate)
        self.updated = now

    def wait(self, capacity: int) -> float:
        """Seconds until one whole token is available, tolerating float refill error."""
        missing = 1.0 - self.tokens
        return missing * 60.0 / capacity if missing > 1e-9 else 0.0


class _Client:
    __slots__ = ("general", "post", "seen")

    def __init__(self, config: RateLimitConfig, now: float):
        self.general = _Bucket(config.per_minute, now)
        self.post = _Bucket(config.post_per_minute, now)
        self.seen = now


class RateLimiter:
    def __init__(
        self,
        config: RateLimitConfig | None = None,
        clock: Callable[[], float] = time.monotonic,
    ):
        self.config = config or RateLimitConfig.from_env()
        self._clock = clock
        self._secret = secrets.token_bytes(32)
        self._lock = threading.Lock()
        # Least recently seen first, so eviction and idle expiry pop from the front.
        self._clients: OrderedDict[bytes, _Client] = OrderedDict()

    @property
    def enabled(self) -> bool:
        return self.config.per_minute > 0 or self.config.post_per_minute > 0

    def client_key(self, request: Request) -> bytes:
        host = request.client.host if request.client else ""
        if self.config.trust_proxy:
            # The right-most entry is the one our own proxy appended; the rest is
            # client-supplied and spoofable.
            forwarded = ",".join(request.headers.getlist("x-forwarded-for"))
            hops = [hop.strip() for hop in forwarded.split(",") if hop.strip()]
            if hops:
                host = hops[-1]
        return hmac.new(self._secret, host.encode(), hashlib.sha256).digest()

    def check(self, key: bytes, expensive: bool) -> int | None:
        """Take a token, or return the whole seconds to wait (at least 1) if none is free."""
        config = self.config
        if config.per_minute <= 0 and not (expensive and config.post_per_minute > 0):
            return None
        with self._lock:
            now = self._clock()
            client = self._touch(key, now)
            active = [(client.general, config.per_minute)]
            if expensive:
                active.append((client.post, config.post_per_minute))
            active = [(bucket, capacity) for bucket, capacity in active if capacity > 0]
            for bucket, capacity in active:
                bucket.refill(capacity, now)
            wait = max(bucket.wait(capacity) for bucket, capacity in active)
            if wait > 0:
                # Nothing is taken from either bucket when the request is refused.
                return max(1, math.ceil(wait))
            for bucket, _capacity in active:
                bucket.tokens -= 1.0
            return None

    def _touch(self, key: bytes, now: float) -> _Client:
        clients = self._clients
        while clients:
            oldest = next(iter(clients.values()))
            if now - oldest.seen <= self.config.idle_seconds:
                break
            clients.popitem(last=False)
        client = clients.get(key)
        if client is None:
            while len(clients) >= self.config.max_clients:
                clients.popitem(last=False)
            client = clients[key] = _Client(self.config, now)
        else:
            clients.move_to_end(key)
            client.seen = now
        return client


class RateLimitMiddleware:
    """ASGI middleware, so an over-limit request is refused before its body is read."""

    def __init__(self, app: ASGIApp, limiter: RateLimiter):
        self.app = app
        self.limiter = limiter

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not self.limiter.enabled:
            await self.app(scope, receive, send)
            return
        request = Request(scope)
        expensive = request.method == "POST" and request.url.path in EXPENSIVE_POSTS
        retry_after = self.limiter.check(self.limiter.client_key(request), expensive)
        if retry_after is None:
            await self.app(scope, receive, send)
            return
        headers = {"Retry-After": str(retry_after)}
        response = error_response(ApiError(429, Code.RATE_LIMITED, headers=headers))
        await response(scope, receive, send)
