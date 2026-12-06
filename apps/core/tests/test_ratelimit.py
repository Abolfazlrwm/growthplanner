"""Sign-in throttling: shared per-address and per-account buckets."""
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.core.ratelimit import client_ip

User = get_user_model()
PASSWORD = "S3cure-pass-987"
LOGIN = "/accounts/login/"


@override_settings(AUTH_RATE_LIMIT=5, AUTH_ACCOUNT_FAILURE_LIMIT=3)
class SignInThrottleTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("ali", password=PASSWORD)

    def login(self, password, address="10.0.0.1", username="ali", **headers):
        return self.client.post(LOGIN, {"username": username, "password": password}, REMOTE_ADDR=address, **headers)

    def test_counters_live_in_the_shared_database_cache(self):
        self.assertIn(settings.RATE_LIMIT_CACHE_TABLE, connection.introspection.table_names())

    def test_address_bucket_blocks_after_the_limit(self):
        for number in range(5):
            self.assertNotEqual(self.login("wrong", username=f"guess{number}").status_code, 429)
        blocked = self.login(PASSWORD)
        self.assertEqual(blocked.status_code, 429)
        self.assertEqual(blocked["Retry-After"], "300")
        self.assertIn("default-src 'self'", blocked["Content-Security-Policy"])
        self.assertNotEqual(self.login("wrong", address="10.0.0.2", username="guess9").status_code, 429)

    def test_account_bucket_counts_failures_from_any_address(self):
        for number in range(3):
            self.assertEqual(self.login("wrong", address=f"10.1.0.{number}").status_code, 200)
        # Even the right password is refused for a while, from a fresh address.
        self.assertEqual(self.login(PASSWORD, address="10.9.9.9").status_code, 429)
        other = User.objects.create_user("sara", password=PASSWORD)
        self.assertEqual(self.login(PASSWORD, address="10.9.9.9", username=other.username).status_code, 302)

    def test_username_case_does_not_reset_the_account_bucket(self):
        for name in ("ali", "ALI", " Ali "):
            self.login("wrong", address="10.2.0.1", username=name)
        self.assertEqual(self.login(PASSWORD, address="10.2.0.2").status_code, 429)

    def test_successful_sign_ins_do_not_count_as_failures(self):
        for number in range(4):
            self.assertEqual(self.login(PASSWORD, address=f"10.3.0.{number}").status_code, 302)
            self.client.logout()

    def test_api_token_failures_share_the_account_bucket(self):
        api = APIClient()
        for number in range(3):
            response = api.post("/api/token/", {"username": "ali", "password": "wrong"}, format="json",
                                REMOTE_ADDR=f"10.4.0.{number}")
            self.assertEqual(response.status_code, 400)
        blocked = api.post("/api/token/", {"username": "ali", "password": PASSWORD}, format="json", REMOTE_ADDR="10.4.1.1")
        self.assertEqual(blocked.status_code, 429)
        self.assertIn("detail", blocked.json())

    def test_message_follows_the_interface_language(self):
        for _ in range(3):
            self.login("wrong")
        self.client.cookies["lang"] = "en"
        self.assertContains(self.login(PASSWORD), "Too many sign-in attempts", status_code=429)


class ClientAddressTests(TestCase):
    def request(self, **meta):
        from django.test import RequestFactory

        return RequestFactory().post(LOGIN, **meta)

    def test_proxy_header_is_ignored_unless_trusted(self):
        request = self.request(REMOTE_ADDR="10.0.0.1", HTTP_X_REAL_IP="203.0.113.7")
        self.assertEqual(client_ip(request), "10.0.0.1")

    @override_settings(TRUSTED_CLIENT_IP_HEADER="HTTP_X_REAL_IP")
    def test_trusted_header_is_used_when_configured(self):
        self.assertEqual(client_ip(self.request(REMOTE_ADDR="10.0.0.1", HTTP_X_REAL_IP="203.0.113.7")), "203.0.113.7")
        self.assertEqual(client_ip(self.request(REMOTE_ADDR="10.0.0.1")), "10.0.0.1")

    @override_settings(TRUSTED_CLIENT_IP_HEADER="HTTP_X_FORWARDED_FOR")
    def test_forwarded_for_uses_the_first_hop(self):
        request = self.request(REMOTE_ADDR="10.0.0.1", HTTP_X_FORWARDED_FOR="203.0.113.7, 10.0.0.1")
        self.assertEqual(client_ip(request), "203.0.113.7")
