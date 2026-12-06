"""API token lifecycle: expiry, rotation, revocation and password-change invalidation."""
import datetime as dt

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

User = get_user_model()
PASSWORD = "S3cure-pass-987"


class TokenLifecycleTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("ali", password=PASSWORD)
        self.api = APIClient()

    def obtain(self):
        response = self.api.post("/api/token/", {"username": "ali", "password": PASSWORD}, format="json")
        self.assertEqual(response.status_code, 200, response.content)
        return response.json()

    def get_tasks(self, key):
        self.api.credentials(HTTP_AUTHORIZATION=f"Token {key}")
        return self.api.get("/api/tasks/")

    def test_obtain_returns_token_and_expiry(self):
        data = self.obtain()
        token = Token.objects.get(user=self.user)
        self.assertEqual(data["token"], token.key)
        self.assertIsNotNone(data["expires_at"])
        self.assertEqual(self.get_tasks(data["token"]).status_code, 200)

    def test_obtain_is_stable_while_valid(self):
        self.assertEqual(self.obtain()["token"], self.obtain()["token"])

    def test_wrong_password_is_rejected(self):
        response = self.api.post("/api/token/", {"username": "ali", "password": "nope"}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Token.objects.exists())

    def test_expired_token_is_rejected_and_deleted(self):
        key = self.obtain()["token"]
        Token.objects.filter(key=key).update(created=timezone.now() - dt.timedelta(days=91))
        self.assertEqual(self.get_tasks(key).status_code, 401)
        self.assertFalse(Token.objects.filter(key=key).exists())

    def test_login_replaces_an_expired_token(self):
        old = self.obtain()["token"]
        Token.objects.filter(key=old).update(created=timezone.now() - dt.timedelta(days=91))
        self.api.credentials()
        new = self.obtain()["token"]
        self.assertNotEqual(old, new)
        self.assertEqual(self.get_tasks(new).status_code, 200)

    @override_settings(API_TOKEN_TTL_DAYS=0)
    def test_expiry_can_be_disabled(self):
        data = self.obtain()
        self.assertIsNone(data["expires_at"])
        Token.objects.filter(key=data["token"]).update(created=timezone.now() - dt.timedelta(days=3650))
        self.assertEqual(self.get_tasks(data["token"]).status_code, 200)

    def test_revoke_invalidates_the_token(self):
        key = self.obtain()["token"]
        self.api.credentials(HTTP_AUTHORIZATION=f"Token {key}")
        self.assertEqual(self.api.post("/api/token/revoke/").status_code, 204)
        self.assertEqual(self.get_tasks(key).status_code, 401)

    def test_revoke_requires_authentication(self):
        self.assertEqual(self.api.post("/api/token/revoke/").status_code, 401)

    def test_bad_token_answers_401_with_challenge(self):
        """Regression: Session auth was first, so a bad token answered 403 and the mobile
        app (which signs out on 401) kept showing a load error instead of the login."""
        response = self.get_tasks("not-a-real-token")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response["WWW-Authenticate"], "Token")

    def test_password_change_revokes_tokens(self):
        key = self.obtain()["token"]
        self.client.force_login(self.user)
        response = self.client.post(reverse("accounts:password_change"), {
            "old_password": PASSWORD, "new_password1": "An0ther-strong-pass", "new_password2": "An0ther-strong-pass",
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.get_tasks(key).status_code, 401)

    def test_set_password_anywhere_revokes_tokens(self):
        key = self.obtain()["token"]
        self.user.set_password("Reset-by-admin-123")
        self.user.save()
        self.assertFalse(Token.objects.filter(key=key).exists())

    def test_unrelated_user_saves_keep_tokens(self):
        key = self.obtain()["token"]
        self.user.first_name = "Ali"
        self.user.save()
        self.client.login(username="ali", password=PASSWORD)  # update_last_login
        self.assertTrue(Token.objects.filter(key=key).exists())
