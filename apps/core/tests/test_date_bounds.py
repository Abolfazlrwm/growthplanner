"""Planner dates are bounded to the supported Jalali 1300-1599 span.

Regression: an API client could store a task dated 9999-12-31 (HTTP 201), after which
the board, search and command palette failed with HTTP 500 on every visit, because the
date cannot be converted to the Jalali calendar.
"""
import datetime as dt

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.goals.models import Goal
from apps.journal.models import DayNote
from apps.tasks.models import Task
from utils.dates import full_date, short_date
from utils.jalali import (
    PLANNER_MAX_DATE, PLANNER_MIN_DATE, is_planner_date, parse_planner_date, validate_planner_date,
)

User = get_user_model()
FAR_PAST = dt.date(1, 1, 1)
FAR_FUTURE = dt.date(9999, 12, 31)


class PlannerDateHelpersTests(SimpleTestCase):
    def test_bounds_match_jalali_1300_to_1599(self):
        self.assertEqual(PLANNER_MIN_DATE, dt.date(1921, 3, 21))   # 1300-01-01
        self.assertEqual(PLANNER_MAX_DATE, dt.date(2221, 3, 20))   # last day of 1599

    def test_edges_are_inclusive(self):
        self.assertTrue(is_planner_date(PLANNER_MIN_DATE))
        self.assertTrue(is_planner_date(PLANNER_MAX_DATE))
        self.assertFalse(is_planner_date(PLANNER_MIN_DATE - dt.timedelta(days=1)))
        self.assertFalse(is_planner_date(PLANNER_MAX_DATE + dt.timedelta(days=1)))

    def test_validator(self):
        validate_planner_date(dt.date(2026, 5, 5))
        validate_planner_date(None)
        for value in (FAR_PAST, FAR_FUTURE):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                validate_planner_date(value)

    def test_parse(self):
        self.assertEqual(parse_planner_date("2026-05-05"), dt.date(2026, 5, 5))
        for raw in ("0001-01-01", "9999-12-31", "2026-13-45", "abc", "", None, 20260505):
            with self.subTest(raw=raw):
                self.assertIsNone(parse_planner_date(raw))

    def test_display_falls_back_to_iso_for_unconvertible_dates(self):
        self.assertEqual(full_date(FAR_FUTURE), "9999-12-31")
        self.assertEqual(short_date(FAR_PAST), "0001-01-01")


class PlannerDateWriteBoundaryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ali", password="pass12345")

    def setUp(self):
        self.api = APIClient()
        self.api.force_authenticate(self.user)
        self.client.force_login(self.user)

    def test_api_rejects_out_of_range_task_date(self):
        response = self.api.post("/api/tasks/", {"title": "x", "date": "9999-12-31"}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("date", response.json())
        self.assertFalse(Task.objects.exists())

    def test_api_rejects_out_of_range_goal_deadline_and_note_date(self):
        goal = self.api.post("/api/goals/", {"title": "g", "deadline": "0001-01-01"}, format="json")
        self.assertEqual(goal.status_code, 400)
        note = self.api.post("/api/notes/", {"date": "9999-12-31", "text": "hi"}, format="json")
        self.assertEqual(note.status_code, 400)
        self.assertFalse(Goal.objects.exists() or DayNote.objects.exists())

    def test_api_rejects_out_of_range_habit_start(self):
        response = self.api.post("/api/habits/", {"title": "h", "starts_on": "9999-12-31"}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_web_form_rejects_out_of_range_date(self):
        response = self.client.post(reverse("tasks:create"), {"title": "x", "date": "9999-12-31"})
        self.assertEqual(response.status_code, 422)
        self.assertFalse(Task.objects.exists())

    def test_in_range_dates_still_accepted(self):
        response = self.api.post("/api/tasks/", {"title": "x", "date": "2026-05-05"}, format="json")
        self.assertEqual(response.status_code, 201)


class PlannerDateUrlTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ali", password="pass12345")

    def setUp(self):
        self.client.force_login(self.user)

    def test_day_list_falls_back_to_today(self):
        for raw in ("0001-01-01", "9999-12-31"):
            with self.subTest(raw=raw):
                response = self.client.get(reverse("tasks:list"), {"date": raw})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.context["date"], timezone.localdate())

    def test_timeline_and_week_are_404(self):
        for name in ("calendar_view:timeline", "calendar_view:week"):
            for raw in ("0001-01-01", "9999-12-31"):
                with self.subTest(name=name, raw=raw):
                    self.assertEqual(self.client.get(reverse(name, args=[raw])).status_code, 404)

    def test_legacy_out_of_range_row_no_longer_breaks_pages(self):
        # Rows written before validation existed bypass it here on purpose.
        Task.objects.create(user=self.user, title="far future", date=FAR_FUTURE)
        Task.objects.create(user=self.user, title="far past", date=FAR_PAST)
        for url in (reverse("tasks:board"), reverse("tasks:search") + "?q=far", reverse("core:cmdk_search") + "?q=far"):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)
