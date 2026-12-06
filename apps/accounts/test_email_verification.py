"""Email ownership: confirmation links, password reset and notification gates."""
import re
from unittest import mock

from django.contrib.auth import get_user_model
from django.core import mail, signing
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.accounts import email_verification
from apps.accounts.models import EmailVerification
from apps.notifications.models import EmailOutbox, NotificationKind
from apps.notifications.services import notify_and_email

User = get_user_model()
PASSWORD = "S3cure-pass-987"
LINK = re.compile(r"https?://[^\s]+/accounts/verify-email/[^\s/]+/")


def sent_link():
    return LINK.search(mail.outbox[-1].body).group(0)


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class VerificationFlowTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_registration_with_email_sends_a_link_that_confirms_it(self):
        self.client.post(reverse("accounts:register"), {
            "username": "ali", "email": "ali@example.com", "password1": PASSWORD, "password2": PASSWORD,
        })
        user = User.objects.get(username="ali")
        self.assertFalse(email_verification.is_verified(user))
        self.assertEqual(mail.outbox[-1].to, ["ali@example.com"])
        response = self.client.get(sent_link(), follow=True)
        self.assertContains(response, "ایمیلت تأیید شد")
        self.assertTrue(email_verification.is_verified(user))

    def test_registration_without_email_sends_nothing(self):
        self.client.post(reverse("accounts:register"), {"username": "ali", "password1": PASSWORD, "password2": PASSWORD})
        self.assertEqual(mail.outbox, [])

    def test_changing_the_email_requires_a_new_confirmation(self):
        user = User.objects.create_user("ali", password=PASSWORD, email="old@example.com")
        EmailVerification.objects.create(user=user, email="old@example.com", verified_at="2026-01-01T00:00Z")
        self.assertTrue(email_verification.is_verified(user))
        self.client.force_login(user)
        self.client.post(reverse("accounts:profile"), {"first_name": "", "last_name": "", "email": "new@example.com"})
        user.refresh_from_db()
        self.assertFalse(email_verification.is_verified(user))
        self.assertEqual(mail.outbox[-1].to, ["new@example.com"])

    def test_a_link_for_a_previous_address_is_refused(self):
        user = User.objects.create_user("ali", password=PASSWORD, email="old@example.com")
        token = email_verification.make_token(user)
        user.email = "new@example.com"
        user.save()
        self.assertIsNone(email_verification.confirm(token))
        self.assertFalse(email_verification.is_verified(user))

    def test_tampered_and_expired_links_are_refused(self):
        user = User.objects.create_user("ali", password=PASSWORD, email="ali@example.com")
        token = email_verification.make_token(user)
        self.assertIsNone(email_verification.confirm(token[:-2] + "xx"))
        with mock.patch("django.core.signing.time.time", return_value=signing.time.time() + 4 * 24 * 3600):
            self.assertIsNone(email_verification.confirm(token))
        response = self.client.get(reverse("accounts:verify_email", args=["not-a-token"]), follow=True)
        self.assertContains(response, "نامعتبر")

    def test_resend_has_a_cooldown(self):
        user = User.objects.create_user("ali", password=PASSWORD, email="ali@example.com")
        self.client.force_login(user)
        self.client.post(reverse("accounts:resend_verification"))
        self.client.post(reverse("accounts:resend_verification"))
        self.assertEqual(len(mail.outbox), 1)

    def test_settings_show_the_status(self):
        user = User.objects.create_user("ali", password=PASSWORD, email="ali@example.com")
        self.client.force_login(user)
        self.assertContains(self.client.get(reverse("accounts:settings")), 'data-verified="0"')
        email_verification.confirm(email_verification.make_token(user))
        self.assertContains(self.client.get(reverse("accounts:settings")), 'data-verified="1"')


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend", PASSWORD_RESET_ENABLED=True)
class PasswordResetGateTests(TestCase):
    def test_unconfirmed_address_gets_no_reset_link(self):
        User.objects.create_user("ali", password=PASSWORD, email="typo@example.com")
        self.client.post(reverse("accounts:password_reset"), {"email": "typo@example.com"})
        self.assertEqual(mail.outbox, [])

    def test_confirmed_address_gets_the_reset_link(self):
        user = User.objects.create_user("ali", password=PASSWORD, email="ali@example.com")
        email_verification.confirm(email_verification.make_token(user))
        self.client.post(reverse("accounts:password_reset"), {"email": "ali@example.com"})
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("/accounts/reset/", mail.outbox[0].body)


@override_settings(EMAIL_HOST="smtp.example.com")
class NotificationEmailGateTests(TestCase):
    def copy(self):
        return {"title": "t", "body": "b", "subject": "s"}

    def test_only_confirmed_addresses_get_notification_email(self):
        user = User.objects.create_user("ali", password=PASSWORD, email="ali@example.com")
        notify_and_email(user, NotificationKind.REMINDER, self.copy(), dedupe_key="a")
        self.assertFalse(EmailOutbox.objects.exists())
        email_verification.confirm(email_verification.make_token(user))
        notify_and_email(user, NotificationKind.REMINDER, self.copy(), dedupe_key="b")
        self.assertEqual(EmailOutbox.objects.get().to_email, "ali@example.com")


class ExistingAccountsMigrationTests(TestCase):
    def test_existing_addresses_are_trusted(self):
        from importlib import import_module

        from django.apps import apps

        user = User.objects.create_user("legacy", password=PASSWORD, email="legacy@example.com")
        User.objects.create_user("no-email", password=PASSWORD)
        migration = import_module("apps.accounts.migrations.0003_trust_existing_emails")
        migration.trust_existing(apps, None)
        self.assertTrue(email_verification.is_verified(user))
        self.assertEqual(EmailVerification.objects.count(), 1)
