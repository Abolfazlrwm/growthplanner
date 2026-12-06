"""A request id on every response and log line, shown on the error page for support."""
import contextvars
import logging
import re
import uuid

_current = contextvars.ContextVar("request_id", default="-")
# Accept an upstream id (load balancer, Vercel) only when it looks like an id.
_VALID = re.compile(r"[A-Za-z0-9._:-]{8,128}")
INCOMING_HEADERS = ("HTTP_X_REQUEST_ID", "HTTP_X_VERCEL_ID")


def current_request_id() -> str:
    return _current.get()


class RequestIdMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        incoming = next((request.META[h] for h in INCOMING_HEADERS if h in request.META), "")
        request_id = incoming if _VALID.fullmatch(incoming) else uuid.uuid4().hex
        request.request_id = request_id
        token = _current.set(request_id)
        try:
            response = self.get_response(request)
        finally:
            _current.reset(token)
        response["X-Request-ID"] = request_id
        return response


class RequestIdFilter(logging.Filter):
    def filter(self, record):
        record.request_id = _current.get()
        return True
