from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from apps.assistant.models import AssistantDraft
from apps.tasks.models import SubTask, Tag, Task


class PrivacyTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("privacy-user", password="StrongTest_41Pass")
        self.client.force_login(self.user)

    def test_acceptance_does_not_recreate_deleted_task(self):
        draft = AssistantDraft.objects.create(user=self.user, payload={}, accepted_at=timezone.now())
        response = self.client.post(reverse("assistant:accept"), {"draft_id": str(draft.token)})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["already_accepted"])
        self.assertEqual(Task.objects.count(), 0)

    @override_settings(PUBLIC_ORIGIN="")
    def test_no_internal_host_is_emitted_as_canonical(self):
        self.client.logout()
        response = self.client.get("/")
        self.assertNotContains(response, "http://testserver")
        self.assertNotContains(response, 'rel="canonical"')
        self.assertContains(response, "application/ld+json")

    def test_sensitive_pages_require_login(self):
        self.client.logout()
        for name in ("tasks:smart_add", "tasks:board", "assistant:index", "calendar_view:subscription"):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 302)

    @override_settings(PASSWORD_RESET_ENABLED=False)
    def test_password_reset_does_not_pretend_delivery_without_smtp(self):
        self.client.logout()
        with patch("django.core.mail.EmailMultiAlternatives.send") as send:
            response = self.client.post(reverse("accounts:password_reset"), {"email": "sara@example.com"})
            self.assertEqual(response.status_code, 503)
            send.assert_not_called()

    def test_duplicate_keeps_private_labels_and_resets_subtasks(self):
        task = Task.objects.create(user=self.user, title="Copy", date=timezone.localdate())
        label = Tag.objects.create(user=self.user, name="work")
        task.tags.add(label)
        SubTask.objects.create(user=self.user, task=task, title="A step", is_completed=True)
        response = self.client.post(reverse("tasks:duplicate", args=[task.pk]))
        self.assertEqual(response.status_code, 200)
        copy = Task.objects.exclude(pk=task.pk).get()
        self.assertEqual(list(copy.tags.all()), [label])
        self.assertFalse(copy.subtasks.get().is_completed)

    @override_settings(FRAME_ANCESTORS=["'self'", "https://dashboard.example"])
    def test_frame_ancestors_are_restricted(self):
        response = self.client.get("/")
        policy = response["Content-Security-Policy"]
        self.assertIn("frame-ancestors", policy)
        self.assertIn("https://dashboard.example", policy)
        self.assertNotIn("frame-ancestors *", policy)
