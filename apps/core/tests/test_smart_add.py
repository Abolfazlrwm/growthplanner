from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.tasks.models import Task


class SmartAddSignatureTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("smart-user", password="StrongTest_41Pass")
        self.client.force_login(self.user)

    def test_signed_preview_requires_ambiguous_confirmation(self):
        url = reverse("tasks:smart_add")
        phrase = "مطالعه دوشنبه"
        preview = self.client.post(url, {"intent": "preview", "phrase": phrase})
        self.assertTrue(preview.context["parsed"].warnings)
        data = {
            "intent": "save",
            "phrase": phrase,
            "preview_token": preview.context["preview_token"],
            "title": "Study",
            "date": timezone.localdate().isoformat(),
            "priority": "medium",
            "recurrence": "none",
            "parser_warnings": "",
        }
        denied = self.client.post(url, data)
        self.assertEqual(denied.status_code, 422)
        self.assertEqual(Task.objects.count(), 0)
        data["confirm_ambiguous"] = "1"
        self.assertEqual(self.client.post(url, data).status_code, 302)

    def test_missing_preview_signature_is_rejected(self):
        response = self.client.post(
            reverse("tasks:smart_add"),
            {"intent": "save", "title": "Bypass", "date": timezone.localdate().isoformat(),
             "priority": "medium", "recurrence": "none"},
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(Task.objects.count(), 0)
