"""Sign-in rate limiting, shared by every worker through the "ratelimit" cache.

Two buckets:
- per client address: every POST to a sign-in endpoint counts (AUTH_RATE_LIMIT per 5 minutes);
- per account: only failed sign-ins count (AUTH_ACCOUNT_FAILURE_LIMIT per 15 minutes),
  which slows password guessing spread over many addresses.
"""
import hashlib
import json

from django.conf import settings
from django.core.cache import caches

IP_WINDOW_SECONDS = 300
ACCOUNT_WINDOW_SECONDS = 900

# Endpoint -> the response status that means "wrong credentials".
CREDENTIAL_ENDPOINTS = {"/accounts/login/": 200, "/api/token/": 400}
GUARDED_PATHS = frozenset({*CREDENTIAL_ENDPOINTS, "/accounts/register/", "/accounts/password-reset/"})


def _store():
    return caches["ratelimit"]


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8", "surrogatepass")).hexdigest()


def client_ip(request) -> str:
    """REMOTE_ADDR, or TRUSTED_CLIENT_IP_HEADER when a proxy in front overwrites that header."""
    header = settings.TRUSTED_CLIENT_IP_HEADER
    if header:
        forwarded = request.META.get(header, "").split(",")[0].strip()
        if forwarded:
            return forwarded
    return request.META.get("REMOTE_ADDR") or "unknown"


def submitted_username(request) -> str:
    if request.content_type == "application/json":
        try:
            body = json.loads(request.body or b"{}")
        except (ValueError, UnicodeDecodeError):
            return ""
        value = body.get("username", "") if isinstance(body, dict) else ""
    else:
        value = request.POST.get("username", "")
    return value.strip().lower()[:150] if isinstance(value, str) else ""


def _increment(key: str, window: int) -> int:
    store = _store()
    store.add(key, 0, window)
    try:
        return store.incr(key)
    except ValueError:  # expired between add() and incr()
        store.set(key, 1, window)
        return 1


def address_exhausted(request) -> bool:
    return _increment("auth-ip:" + _digest(client_ip(request)), IP_WINDOW_SECONDS) > settings.AUTH_RATE_LIMIT


def _account_key(username: str) -> str:
    return "auth-fail:" + _digest(username)


def account_locked(username: str) -> bool:
    return bool(username) and _store().get(_account_key(username), 0) >= settings.AUTH_ACCOUNT_FAILURE_LIMIT


def record_failure(username: str) -> None:
    if username:
        _increment(_account_key(username), ACCOUNT_WINDOW_SECONDS)
