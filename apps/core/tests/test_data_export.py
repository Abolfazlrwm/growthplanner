from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class DataExportTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("export-user", password="StrongTest_41Pass")
        self.client.force_login(self.user)

    def test_profile_is_owned_and_export_is_versioned(self):
        response = self.client.post(
            reverse("accounts:profile"),
            {"first_name": "Sara", "last_name": "", "email": "sara@example.com"},
        )
        self.assertEqual(response.status_code, 302)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, "Sara")
        response = self.client.get(reverse("accounts:export"))
        self.assertEqual(response.json()["schema_version"], "2.0")
        self.assertIn("focus_sessions", response.json())
        self.assertIn("assistant_messages", response.json())
        self.assertIn("no-store", response["Cache-Control"])
        self.assertNotIn("token", response.json())
