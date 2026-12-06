"""Regression tests: malformed identifiers in URLs and forms must never produce HTTP 500.

Each case reproduces a crash found by fuzzing every routed URL with hostile values.
"""
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from apps.core.ui import LANG_COOKIE
from apps.tasks.models import FocusSession, SubTask, Tag, Task
from utils.params import parse_id

User = get_user_model()

# "²" and "٣" satisfy str.isdigit(); int("²") raises ValueError.
HOSTILE_IDS = ["²", "٣", "abc", "-1", "1.5", "", " ", "0", "9" * 40]


class ParseIdTests(SimpleTestCase):
    def test_accepts_plain_ascii_digits(self):
        self.assertEqual(parse_id("42"), 42)
        self.assertEqual(parse_id(" 7 "), 7)

    def test_rejects_everything_else(self):
        for raw in HOSTILE_IDS + [None, 5, ["1"]]:
            with self.subTest(raw=raw):
                self.assertIsNone(parse_id(raw))


class HostileIdentifierTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ali", password="pass12345")
        cls.task = Task.objects.create(user=cls.user, title="مطالعه", date=timezone.localdate())
        cls.subtask = SubTask.objects.create(user=cls.user, task=cls.task, title="فصل ۱")
        cls.tag = Tag.objects.create(user=cls.user, name="کار")

    def setUp(self):
        self.client.force_login(self.user)

    def test_focus_page_ignores_malformed_task(self):
        for raw in HOSTILE_IDS:
            with self.subTest(raw=raw):
                response = self.client.get(reverse("core:focus"), {"task": raw})
                self.assertEqual(response.status_code, 200)
                self.assertIsNone(response.context["selected_id"])
        response = self.client.get(reverse("core:focus"), {"task": str(self.task.pk)})
        self.assertEqual(response.context["selected_id"], self.task.pk)

    def test_focus_log_rejects_malformed_task_with_400(self):
        for raw in ["²", "abc", "-1"]:
            with self.subTest(raw=raw):
                response = self.client.post(reverse("core:focus_log"), {"minutes": "25", "task": raw})
                self.assertEqual(response.status_code, 400)
        self.assertFalse(FocusSession.objects.exists())
        response = self.client.post(reverse("core:focus_log"), {"minutes": "25", "task": str(self.task.pk)})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(FocusSession.objects.get().task, self.task)

    def test_board_ignores_malformed_tag(self):
        for raw in HOSTILE_IDS:
            with self.subTest(raw=raw):
                self.assertEqual(self.client.get(reverse("tasks:board"), {"tag": raw}).status_code, 200)

    def test_board_still_filters_by_valid_tag(self):
        self.task.tags.add(self.tag)
        Task.objects.create(user=self.user, title="بدون برچسب", date=timezone.localdate())
        response = self.client.get(reverse("tasks:board"), {"tag": str(self.tag.pk)})
        self.assertEqual(response.context["tasks_count"], 1)

    def test_subtask_actions_with_malformed_id_are_404(self):
        url = reverse("tasks:detail", args=[self.task.pk])
        for action in ("toggle_subtask", "delete_subtask"):
            for raw in ["abc", "", "²"]:
                with self.subTest(action=action, raw=raw):
                    response = self.client.post(url, {"action": action, "subtask_id": raw})
                    self.assertEqual(response.status_code, 404)
        self.assertTrue(SubTask.objects.filter(pk=self.subtask.pk, is_completed=False).exists())

    def test_subtask_toggle_with_valid_id_still_works(self):
        url = reverse("tasks:detail", args=[self.task.pk])
        self.client.post(url, {"action": "toggle_subtask", "subtask_id": str(self.subtask.pk)})
        self.subtask.refresh_from_db()
        self.assertTrue(self.subtask.is_completed)


class LanguageSwitchRedirectTests(TestCase):
    def test_bare_word_next_falls_back_to_home(self):
        for raw in ["abc", "²", "core:home", "2026-13-45"]:
            with self.subTest(raw=raw):
                response = self.client.get(reverse("core:set_language", args=["en"]), {"next": raw})
                self.assertEqual(response.status_code, 302)
                self.assertEqual(response["Location"], "/")
                self.assertEqual(response.cookies[LANG_COOKIE].value, "en")

    def test_local_path_is_kept(self):
        response = self.client.get(reverse("core:set_language", args=["fa"]), {"next": "/tasks/?date=2026-01-01"})
        self.assertEqual(response["Location"], "/tasks/?date=2026-01-01")

    def test_offsite_target_is_refused(self):
        for raw in ["https://evil.example/", "//evil.example/x", "javascript:alert(1)"]:
            with self.subTest(raw=raw):
                response = self.client.get(reverse("core:set_language", args=["en"]), {"next": raw})
                self.assertEqual(response["Location"], "/")

    def test_same_host_referer_is_kept(self):
        response = self.client.get(
            reverse("core:set_language", args=["en"]), HTTP_REFERER="http://testserver/goals/",
        )
        self.assertEqual(response["Location"], "http://testserver/goals/")

