"""Small application boundary: auth rate limiting and security response headers."""
import secrets

from django.conf import settings
from django.http import HttpResponse, JsonResponse

from . import ratelimit
from .ui import LANG_COOKIE, clean_lang

# The admin and the browsable API/Swagger UI ship their own inline scripts and CDN assets.
CSP_EXEMPT_PREFIXES = ("/admin/", "/api/")
PERMISSIONS_POLICY = "camera=(), microphone=(), geolocation=(), payment=(), usb=()"


def content_security_policy(nonce: str) -> str:
    directives = [
        "default-src 'self'",
        f"script-src 'self' 'nonce-{nonce}'",
        # Inline style attributes are used for computed widths (progress bars, heatmap).
        "style-src 'self' 'unsafe-inline'",
        "img-src 'self' data:",
        "font-src 'self'",
        "connect-src 'self'",
        "manifest-src 'self'",
        "worker-src 'self'",
        "object-src 'none'",
        "base-uri 'self'",
        "form-action 'self'",
        "frame-ancestors " + " ".join(settings.FRAME_ANCESTORS),
    ]
    return "; ".join(directives)


TOO_MANY = {
    "fa": "تلاش‌های زیادی برای ورود ثبت شد. چند دقیقه بعد دوباره امتحان کن.",
    "en": "Too many sign-in attempts. Please try again in a few minutes.",
}


def too_many_attempts(request):
    message = TOO_MANY[clean_lang(request.COOKIES.get(LANG_COOKIE))]
    if request.path.startswith("/api/"):
        response = JsonResponse({"detail": message}, status=429)
    else:
        response = HttpResponse(message, status=429, content_type="text/plain; charset=utf-8")
    response["Retry-After"] = str(ratelimit.IP_WINDOW_SECONDS)
    return response


class ApplicationSecurityMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.csp_nonce = secrets.token_urlsafe(16)
        username = ""
        if request.method == "POST" and request.path in ratelimit.GUARDED_PATHS:
            if request.path in ratelimit.CREDENTIAL_ENDPOINTS:
                username = ratelimit.submitted_username(request)
            if ratelimit.address_exhausted(request) or ratelimit.account_locked(username):
                response = too_many_attempts(request)
            else:
                response = self.get_response(request)
                if username and response.status_code == ratelimit.CREDENTIAL_ENDPOINTS[request.path]:
                    ratelimit.record_failure(username)
        else:
            response = self.get_response(request)
        if request.user.is_authenticated or request.path.startswith(("/api/", "/calendar/feed/", "/accounts/")):
            response["Cache-Control"] = "private, no-store"
        response["X-Content-Type-Options"] = "nosniff"
        if not response.has_header("Referrer-Policy"):
            response["Referrer-Policy"] = "same-origin"
        response["Permissions-Policy"] = PERMISSIONS_POLICY
        if request.path.startswith(CSP_EXEMPT_PREFIXES):
            response["Content-Security-Policy"] = "frame-ancestors " + " ".join(settings.FRAME_ANCESTORS)
        else:
            response["Content-Security-Policy"] = content_security_policy(request.csp_nonce)
        if settings.FRAME_ANCESTORS != ["'self'"]:
            # Embedding is governed by the CSP directive alone; a stale
            # X-Frame-Options would block frames the policy allows.
            response.headers.pop("X-Frame-Options", None)
        return response
