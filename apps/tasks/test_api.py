"""REST API behaviour for tasks and habits: schema, ownership, filters and hooks."""
import datetime as dt
import io

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.goals.models import Goal
from apps.habits.models import Habit
from apps.notifications.models import Notification, NotificationKind
from apps.tasks.models import Tag, Task, TaskStatus

User = get_user_model()


class ApiSchemaTests(TestCase):
    def test_schema_documents_the_task_endpoints(self):
        """Regression: TaskSerializer queried with AnonymousUser and the whole viewset was dropped."""
        out = io.StringIO()
        call_command("spectacular", "--validate", "--fail-on-warn", stdout=out, stderr=io.StringIO())
        schema = out.getvalue()
        self.assertIn("/api/tasks/:", schema)
        self.assertIn("/api/tasks/{id}/:", schema)
        self.assertIn("name: date_from", schema)


class ApiOwnershipTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ali", password="pass12345")
        cls.other = User.objects.create_user("sara", password="pass12345")
        cls.foreign_goal = Goal.objects.create(user=cls.other, title="هدف سارا", deadline=dt.date(2026, 12, 1))
        cls.foreign_tag = Tag.objects.create(user=cls.other, name="خصوصی")

    def setUp(self):
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def assert_same_error_as_missing_id(self, url, field, foreign_id, payload):
        foreign = self.api.post(url, {**payload, field: foreign_id}, format="json")
        missing_id = [987654] if isinstance(foreign_id, list) else 987654
        missing = self.api.post(url, {**payload, field: missing_id}, format="json")
        self.assertEqual(foreign.status_code, 400)
        self.assertEqual(missing.status_code, 400)
        # Identical wording apart from the id: no "belongs to another user" oracle.
        raw_foreign = str(foreign_id[0] if isinstance(foreign_id, list) else foreign_id)
        normalise = lambda r: str(r.json()[field]).replace(raw_foreign, "N").replace("987654", "N")  # noqa: E731
        self.assertEqual(normalise(foreign), normalise(missing))

    def test_task_goal_and_tags_do_not_reveal_foreign_ids(self):
        payload = {"title": "x", "date": "2026-05-05"}
        self.assert_same_error_as_missing_id("/api/tasks/", "goal", self.foreign_goal.pk, payload)
        self.assert_same_error_as_missing_id("/api/tasks/", "tag_ids", [self.foreign_tag.pk], payload)
        self.assertFalse(Task.objects.exists())

    def test_habit_goal_and_tags_do_not_reveal_foreign_ids(self):
        self.assert_same_error_as_missing_id("/api/habits/", "goal", self.foreign_goal.pk, {"title": "h"})
        self.assert_same_error_as_missing_id("/api/habits/", "tags", [self.foreign_tag.pk], {"title": "h"})
        self.assertFalse(Habit.objects.exists())

    def test_own_goal_and_tags_are_accepted(self):
        goal = Goal.objects.create(user=self.user, title="g", deadline=dt.date(2026, 12, 1))
        tag = Tag.objects.create(user=self.user, name="کار")
        response = self.api.post(
            "/api/tasks/", {"title": "x", "date": "2026-05-05", "goal": goal.pk, "tag_ids": [tag.pk]}, format="json",
        )
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()["tags"][0]["id"], tag.pk)


class ApiHabitOccurrenceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ali", password="pass12345")

    def setUp(self):
        self.api = APIClient()
        self.api.force_authenticate(self.user)
        self.today = timezone.localdate()
        self.habit = Habit.objects.create(user=self.user, title="ورزش")

    def test_listing_a_day_materialises_its_habit_occurrence(self):
        """Regression: the mobile Habits tab had nothing to toggle unless the web page was visited."""
        response = self.api.get("/api/tasks/", {"date": self.today.isoformat()})
        self.assertEqual(response.status_code, 200)
        [row] = response.json()["results"]
        self.assertEqual(row["habit"], self.habit.pk)
        # Listing again is idempotent.
        self.api.get("/api/tasks/", {"date": self.today.isoformat()})
        self.assertEqual(Task.objects.filter(habit=self.habit).count(), 1)

    def test_bounded_window_materialises_each_day(self):
        start = self.today
        end = start + dt.timedelta(days=6)
        response = self.api.get("/api/tasks/", {"date_from": start.isoformat(), "date_to": end.isoformat()})
        self.assertEqual(response.json()["count"], 7)

    def test_unbounded_listing_does_not_write(self):
        self.api.get("/api/tasks/")
        self.api.get("/api/tasks/", {"date_from": self.today.isoformat()})
        self.assertFalse(Task.objects.exists())

    def test_occurrence_date_cannot_be_moved(self):
        self.api.get("/api/tasks/", {"date": self.today.isoformat()})
        task = Task.objects.get(habit=self.habit)
        tomorrow = (self.today + dt.timedelta(days=1)).isoformat()
        response = self.api.patch(f"/api/tasks/{task.pk}/", {"date": tomorrow}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("date", response.json())
        # Other edits on the occurrence still work, including resending the same date.
        response = self.api.patch(
            f"/api/tasks/{task.pk}/", {"status": "done", "date": self.today.isoformat()}, format="json",
        )
        self.assertEqual(response.status_code, 200)

    def test_completing_through_api_fires_streak_notification(self):
        """The web toggle notified on streak milestones; the API silently did not."""
        for offset in (2, 1):
            Task.objects.create(
                user=self.user, habit=self.habit, title="ورزش",
                date=self.today - dt.timedelta(days=offset), status=TaskStatus.DONE,
            )
        today_task = Task.objects.create(user=self.user, habit=self.habit, title="ورزش", date=self.today)
        response = self.api.patch(f"/api/tasks/{today_task.pk}/", {"status": "done"}, format="json")
        self.assertEqual(response.status_code, 200)
        notification = Notification.objects.get(user=self.user, kind=NotificationKind.HABIT_STREAK)
        self.assertIn("3", notification.title)
        # Re-saving a task that is already done does not notify again.
        self.api.patch(f"/api/tasks/{today_task.pk}/", {"title": "ورزش صبح"}, format="json")
        self.assertEqual(Notification.objects.filter(user=self.user).count(), 1)


class ApiTaskFilterTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ali", password="pass12345")
        cls.other = User.objects.create_user("sara", password="pass12345")
        cls.goal = Goal.objects.create(user=cls.user, title="g", deadline=dt.date(2026, 12, 1))
        cls.day = dt.date(2026, 5, 5)
        Task.objects.create(user=cls.user, title="Read book", date=cls.day, goal=cls.goal)
        Task.objects.create(user=cls.user, title="Gym", date=cls.day, status=TaskStatus.DONE)
        Task.objects.create(user=cls.user, title="Read paper", date=cls.day + dt.timedelta(days=3))
        Task.objects.create(user=cls.other, title="Read secret", date=cls.day)

    def setUp(self):
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def titles(self, **params):
        response = self.api.get("/api/tasks/", params)
        self.assertEqual(response.status_code, 200, response.content)
        return sorted(row["title"] for row in response.json()["results"])

    def test_filters(self):
        self.assertEqual(self.titles(date="2026-05-05"), ["Gym", "Read book"])
        self.assertEqual(self.titles(date_from="2026-05-06"), ["Read paper"])
        self.assertEqual(self.titles(date_to="2026-05-05"), ["Gym", "Read book"])
        self.assertEqual(self.titles(status="todo"), ["Read book", "Read paper"])
        self.assertEqual(self.titles(status="done,failed"), ["Gym"])
        self.assertEqual(self.titles(goal=str(self.goal.pk)), ["Read book"])
        self.assertEqual(self.titles(q="read"), ["Read book", "Read paper"])
        self.assertEqual(self.titles(), ["Gym", "Read book", "Read paper"])

    def test_invalid_filters_are_400_not_500(self):
        cases = [
            {"date": "2026-13-45"}, {"date": "9999-12-31"}, {"date_from": "x"},
            {"date_from": "2026-05-06", "date_to": "2026-05-01"},
            {"date": "2026-05-05", "date_from": "2026-05-01"},
            {"status": "done,bogus"}, {"goal": "²"}, {"habit": "abc"},
        ]
        for params in cases:
            with self.subTest(params=params):
                self.assertEqual(self.api.get("/api/tasks/", params).status_code, 400)

    def test_detail_routes_ignore_list_filters(self):
        task = Task.objects.get(title="Gym")
        response = self.api.get(f"/api/tasks/{task.pk}/", {"date": "2020-01-01"})
        self.assertEqual(response.status_code, 200)
