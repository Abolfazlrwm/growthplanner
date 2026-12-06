"""Small application boundary: auth rate limiting and security response headers."""
import hashlib
import secrets

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse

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


class ApplicationSecurityMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.csp_nonce = secrets.token_urlsafe(16)
        guarded = request.path in ("/accounts/login/", "/accounts/register/", "/accounts/password-reset/", "/api/token/")
        if guarded and request.method == "POST":
            # Never trust client supplied X-Forwarded-For; proxy address forms a conservative bucket.
            raw = request.META.get("REMOTE_ADDR", "unknown")
            key = "auth:" + hashlib.sha256(raw.encode()).hexdigest()
            cache.add(key, 0, 300)
            try:
                count = cache.incr(key)
            except ValueError:
                cache.set(key, 1, 300)
                count = 1
            if count > settings.AUTH_RATE_LIMIT:
                response = HttpResponse("درخواست‌های زیادی ارسال شده است. پنج دقیقه بعد دوباره تلاش کنید.", status=429)
                response["Retry-After"] = "300"
                return response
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
