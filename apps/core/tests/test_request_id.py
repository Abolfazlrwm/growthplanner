"""Request ids on responses, in logs, and on the 500 page."""
import logging

from django.http import HttpResponse
from django.test import TestCase, override_settings
from django.urls import path

from apps.core.request_id import RequestIdFilter


def boom(request):
    raise RuntimeError("deliberate")


def log_and_ok(request):
    logging.getLogger("apps.test").warning("inside the view")
    return HttpResponse("ok")


urlpatterns = [path("boom/", boom), path("log/", log_and_ok)]
handler500 = "apps.core.views.server_error"


class RequestIdTests(TestCase):
    def test_every_response_has_an_id(self):
        first = self.client.get("/healthz/")["X-Request-ID"]
        second = self.client.get("/healthz/")["X-Request-ID"]
        self.assertRegex(first, r"^[0-9a-f]{32}$")
        self.assertNotEqual(first, second)

    def test_upstream_id_is_reused_when_well_formed(self):
        response = self.client.get("/healthz/", HTTP_X_REQUEST_ID="lb-1234abcd")
        self.assertEqual(response["X-Request-ID"], "lb-1234abcd")
        vercel = self.client.get("/healthz/", HTTP_X_VERCEL_ID="fra1::iad1::abc12-1700000000000-ffff")
        self.assertEqual(vercel["X-Request-ID"], "fra1::iad1::abc12-1700000000000-ffff")

    def test_malformed_upstream_id_is_replaced(self):
        for bad in ("short", "<script>alert(1)</script>", "x" * 300, "a b c d e f g h"):
            with self.subTest(bad=bad[:20]):
                self.assertRegex(self.client.get("/healthz/", HTTP_X_REQUEST_ID=bad)["X-Request-ID"], r"^[0-9a-f]{32}$")

    @override_settings(ROOT_URLCONF="apps.core.tests.test_request_id")
    def test_log_lines_carry_the_id(self):
        records = []
        handler = logging.Handler()
        handler.emit = records.append
        handler.addFilter(RequestIdFilter())
        logger = logging.getLogger("apps.test")
        logger.addHandler(handler)
        try:
            response = self.client.get("/log/")
        finally:
            logger.removeHandler(handler)
        self.assertEqual(records[0].request_id, response["X-Request-ID"])

    @override_settings(ROOT_URLCONF="apps.core.tests.test_request_id", DEBUG=False)
    def test_error_page_shows_the_reference(self):
        self.client.raise_request_exception = False
        with self.assertLogs("django.request", level="ERROR"):
            response = self.client.get("/boom/", HTTP_X_REQUEST_ID="trace-0001-abcd")
        self.assertEqual(response.status_code, 500)
        self.assertContains(response, "trace-0001-abcd", status_code=500)
        self.assertEqual(response["X-Request-ID"], "trace-0001-abcd")
