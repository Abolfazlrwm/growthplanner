"""Expiring API tokens.

DRF's stock TokenAuthentication keeps one token per user forever. A leaked token
therefore stayed valid indefinitely; tokens now expire after API_TOKEN_TTL_DAYS.
"""
import datetime as dt

from django.conf import settings
from django.utils import timezone
from rest_framework import exceptions
from rest_framework.authentication import TokenAuthentication


def token_ttl() -> dt.timedelta | None:
    """Configured token lifetime, or None when expiry is disabled (API_TOKEN_TTL_DAYS=0)."""
    days = getattr(settings, "API_TOKEN_TTL_DAYS", 90)
    return dt.timedelta(days=days) if days else None


def token_expires_at(token):
    ttl = token_ttl()
    return token.created + ttl if ttl else None


def token_is_expired(token, now=None) -> bool:
    expires_at = token_expires_at(token)
    return expires_at is not None and (now or timezone.now()) >= expires_at


class ExpiringTokenAuthentication(TokenAuthentication):
    """`Authorization: Token <key>`, rejected (and deleted) once older than the TTL."""

    def authenticate_credentials(self, key):
        user, token = super().authenticate_credentials(key)
        if token_is_expired(token):
            token.delete()
            raise exceptions.AuthenticationFailed("Token has expired; sign in again.")
        return user, token
