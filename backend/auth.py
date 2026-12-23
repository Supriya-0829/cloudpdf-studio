"""Session + API key authentication, role guards, and token-bucket rate limiting."""

from __future__ import annotations

import threading
import time
from functools import wraps
from typing import Any, Callable, Dict, Tuple

from flask import current_app, g, jsonify, request, session


class TokenBucketRateLimiter:
    """Thread-safe per-user token bucket rate limiter."""

    def __init__(self, default_rpm: int = 120) -> None:
        self._default_rpm = default_rpm
        self._lock = threading.Lock()
        self._buckets: Dict[str, Tuple[float, float]] = {}

    def allow(self, user_id: str, rpm_limit: int | None = None) -> Tuple[bool, int]:
        capacity = float(rpm_limit or self._default_rpm)
        refill_per_sec = capacity / 60.0
        now = time.monotonic()

        with self._lock:
            tokens, last_ts = self._buckets.get(user_id, (capacity, now))
            elapsed = max(0.0, now - last_ts)
            tokens = min(capacity, tokens + elapsed * refill_per_sec)

            if tokens >= 1.0:
                self._buckets[user_id] = (tokens - 1.0, now)
                return True, 0

            needed = 1.0 - tokens
            retry_after = max(1, int(needed / refill_per_sec) + 1)
            self._buckets[user_id] = (tokens, now)
            return False, retry_after


def resolve_current_user() -> Dict[str, Any] | None:
    """Resolve authenticated user from either Flask session cookie or X-API-Key header."""
    db = current_app.extensions["db"]
    api_key = request.headers.get("X-API-Key")
    if api_key:
        user = db.get_user_by_api_key(api_key)
        if user and user["is_active"]:
            return user
        return None

    user_id = session.get("user_id")
    if user_id:
        user = db.get_user_by_id(user_id)
        if user and user["is_active"]:
            return user
    return None


def login_required(fn: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        user = resolve_current_user()
        if user is None:
            return jsonify({"error": "Authentication required. Please sign in or provide a valid X-API-Key."}), 401

        limiter: TokenBucketRateLimiter = current_app.extensions["rate_limiter"]
        allowed, retry_after = limiter.allow(user["id"], user["rpm_limit"])
        if not allowed:
            resp = jsonify({"error": "Rate limit exceeded", "retry_after_seconds": retry_after})
            resp.status_code = 429
            resp.headers["Retry-After"] = str(retry_after)
            return resp

        g.user = user
        return fn(*args, **kwargs)

    return wrapper


def admin_required(fn: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(fn)
    @login_required
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        if g.user.get("role") != "admin":
            return jsonify({"error": "Administrator access required"}), 403
        return fn(*args, **kwargs)

    return wrapper
