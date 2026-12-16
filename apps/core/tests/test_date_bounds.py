"""Planner dates are bounded to the supported Jalali 1300-1599 span.

Dates outside that span cannot be shown in the Jalali calendar, so they are rejected on
write and rendered as ISO dates if an older row still has one.
"""
import datetime as dt
from unittest.mock import patch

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
    PLANNER_MAX_DATE, PLANNER_MIN_DATE, is_planner_date, parse_planner_date, shift_planner_day, validate_planner_date,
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

    def test_shift_requires_both_dates_to_be_supported(self):
        span = (PLANNER_MAX_DATE - PLANNER_MIN_DATE).days
        self.assertEqual(shift_planner_day(PLANNER_MIN_DATE, span), PLANNER_MAX_DATE)
        self.assertEqual(shift_planner_day(dt.datetime(2221, 3, 20, 15, 30), -span), PLANNER_MIN_DATE)
        self.assertIsNone(shift_planner_day(PLANNER_MIN_DATE - dt.timedelta(days=1), 1))
        self.assertIsNone(shift_planner_day(PLANNER_MAX_DATE, 10**12))
        self.assertIsNone(shift_planner_day(PLANNER_MIN_DATE, -(10**12)))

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


class CalendarEdgeTests(TestCase):
    """Both calendars must reach the same days without linking beyond them."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("calendar-edges")

    def setUp(self):
        self.client.force_login(self.user)

    def test_both_calendars_reach_the_last_month(self):
        for lang, year, month in (("fa", 1599, 12), ("en", 2221, 3)):
            with self.subTest(lang=lang):
                self.client.cookies["lang"] = lang
                response = self.client.get(reverse("calendar_view:month", args=[year, month]))
                self.assertEqual((response.context["year"], response.context["month"]), (year, month))
                self.assertContains(response, f'?date={PLANNER_MAX_DATE}')
                self.assertNotContains(response, f'?date={PLANNER_MAX_DATE + dt.timedelta(days=1)}')
                following = [year + 1, 1] if month == 12 else [year, month + 1]
                self.assertNotContains(response, reverse("calendar_view:month", args=following))
                self.assertContains(response, reverse("calendar_view:month", args=[year, month - 1]))

    def test_first_month_keeps_weekday_alignment_without_bad_links(self):
        for lang, year, month, prev in (("fa", 1300, 1, [1299, 12]), ("en", 1921, 3, [1921, 2])):
            with self.subTest(lang=lang):
                self.client.cookies["lang"] = lang
                response = self.client.get(reverse("calendar_view:month", args=[year, month]))
                self.assertContains(response, f'?date={PLANNER_MIN_DATE}')
                self.assertNotContains(response, f'?date={PLANNER_MIN_DATE - dt.timedelta(days=1)}')
                self.assertNotContains(response, reverse("calendar_view:month", args=prev))
                self.assertContains(response, reverse("calendar_view:month", args=[year, month + 1]))
                self.assertTrue(all(len(week) == 7 for week in response.context["grid"]))

    def test_day_controls_never_send_the_user_to_a_404_or_today(self):
        for edge, inward in ((PLANNER_MIN_DATE, 1), (PLANNER_MAX_DATE, -1)):
            with self.subTest(edge=edge):
                valid = edge + dt.timedelta(days=inward)
                invalid = edge - dt.timedelta(days=inward)
                timeline = self.client.get(reverse("calendar_view:timeline", args=[edge]))
                self.assertNotContains(timeline, reverse("calendar_view:timeline", args=[invalid]))
                self.assertContains(timeline, reverse("calendar_view:timeline", args=[valid]))
                tasks = self.client.get(reverse("tasks:list"), {"date": edge})
                self.assertNotContains(tasks, f'?date={invalid}')
                self.assertContains(tasks, f'?date={valid}')

    def test_partial_week_links_go_both_ways_without_out_of_span_forms(self):
        for lang in ("fa", "en"):
            self.client.cookies["lang"] = lang
            for edge, outside, inside in (
                (PLANNER_MIN_DATE, "prev_week", "next_week"),
                (PLANNER_MAX_DATE, "next_week", "prev_week"),
            ):
                with self.subTest(lang=lang, edge=edge):
                    response = self.client.get(reverse("calendar_view:week", args=[edge]))
                    days = [entry["date"] for entry in response.context["days"]]
                    self.assertIn(edge, days)
                    self.assertTrue(all(is_planner_date(day) for day in days))
                    self.assertContains(response, f'name="date" value="{edge}"')
                    self.assertIsNone(response.context[outside])
                    other = self.client.get(reverse("calendar_view:week", args=[response.context[inside]]))
                    back = other.context[outside]
                    self.assertTrue(is_planner_date(back))
                    again = self.client.get(reverse("calendar_view:week", args=[back]))
                    self.assertEqual(days, [entry["date"] for entry in again.context["days"]])

    def test_tomorrow_actions_do_not_write_an_unreachable_day(self):
        for date in (PLANNER_MAX_DATE, FAR_FUTURE, FAR_PAST):
            task = Task.objects.create(user=self.user, title="edge", date=date)
            for action in ("move", "duplicate"):
                with self.subTest(date=date, action=action):
                    before = Task.objects.count()
                    response = self.client.post(reverse(f"tasks:{action}", args=[task.pk]))
                    self.assertEqual(response.status_code, 400)
                    self.assertEqual(Task.objects.count(), before)
                    task.refresh_from_db()
                    self.assertEqual((task.date, task.status), (date, "todo"))

    def test_reschedule_stays_bounded_even_inside_the_relative_date_limit(self):
        task = Task.objects.create(user=self.user, title="last day", date=PLANNER_MAX_DATE)
        with patch("apps.tasks.views.timezone.localdate", return_value=PLANNER_MAX_DATE):
            response = self.client.post(
                reverse("tasks:reschedule", args=[task.pk]), {"date": PLANNER_MAX_DATE + dt.timedelta(days=1)}
            )
        self.assertEqual(response.status_code, 400)
        task.refresh_from_db()
        self.assertEqual(task.date, PLANNER_MAX_DATE)

    def test_model_rejects_move_before_mutating_the_instance(self):
        task = Task.objects.create(user=self.user, title="last day", date=PLANNER_MAX_DATE)
        with self.assertRaises(ValueError):
            task.move_to_tomorrow()
        self.assertEqual((task.date, task.status), (PLANNER_MAX_DATE, "todo"))
        self.assertEqual(Task.objects.get(pk=task.pk).date, PLANNER_MAX_DATE)

    def test_last_day_is_still_a_valid_destination(self):
        previous = PLANNER_MAX_DATE - dt.timedelta(days=1)
        task = Task.objects.create(user=self.user, title="almost there", date=previous)
        for action in ("duplicate", "move"):
            response = self.client.post(reverse(f"tasks:{action}", args=[task.pk]))
            self.assertEqual(response.status_code, 200)
        self.assertEqual(Task.objects.filter(date=PLANNER_MAX_DATE).count(), 2)
        page = self.client.get(reverse("tasks:list"), {"date": PLANNER_MAX_DATE})
        self.assertNotContains(page, reverse("tasks:move", args=[task.pk]))
        self.assertNotContains(page, reverse("tasks:duplicate", args=[task.pk]))
        self.assertContains(page, reverse("tasks:reschedule", args=[task.pk]))
