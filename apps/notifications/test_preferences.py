"""Email preference switches in account settings."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.notifications.models import NotificationPreference

User = get_user_model()


class EmailPreferenceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("ali", password="pass12345")
        self.client.force_login(self.user)

    def test_settings_show_the_switches(self):
        response = self.client.get(reverse("accounts:settings"))
        self.assertContains(response, 'name="email_enabled" checked')
        self.assertContains(response, 'name="weekly_digest">')

    def test_switches_are_saved(self):
        url = reverse("notifications:preferences")
        response = self.client.post(url, {"weekly_digest": "on"})
        self.assertRedirects(response, reverse("accounts:settings") + "#email-prefs")
        pref = NotificationPreference.objects.get(user=self.user)
        self.assertFalse(pref.email_enabled)
        self.assertTrue(pref.weekly_digest)
        self.client.post(url, {"email_enabled": "on"})
        pref.refresh_from_db()
        self.assertTrue(pref.email_enabled)
        self.assertFalse(pref.weekly_digest)

    def test_requires_login_and_post(self):
        url = reverse("notifications:preferences")
        self.assertEqual(self.client.get(url).status_code, 405)
        self.client.logout()
        self.assertEqual(self.client.post(url).status_code, 302)
