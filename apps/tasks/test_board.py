"""Board pagination: bounded pages that open on today and keep the active filters."""
import datetime as dt

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.tasks.models import Task, TaskStatus
from apps.tasks.smart_views import BOARD_PAGE_SIZE

User = get_user_model()


class BoardPaginationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ali", password="pass12345")
        cls.today = timezone.localdate()
        past = [
            Task(user=cls.user, title=f"past {i}", date=cls.today - dt.timedelta(days=400 - i // 2))
            for i in range(BOARD_PAGE_SIZE * 2)
        ]
        upcoming = [
            Task(user=cls.user, title=f"soon {i}", date=cls.today + dt.timedelta(days=i), status=TaskStatus.DONE)
            for i in range(10)
        ]
        Task.objects.bulk_create(past + upcoming)
        cls.total = len(past) + len(upcoming)

    def setUp(self):
        self.client.force_login(self.user)

    def get(self, **params):
        response = self.client.get(reverse("tasks:board"), params)
        self.assertEqual(response.status_code, 200)
        return response

    def rendered_titles(self, response):
        return [task.title for group in response.context["groups"] for task in group["tasks"]]

    def test_page_size_is_bounded(self):
        response = self.get(page="1")
        self.assertEqual(len(self.rendered_titles(response)), BOARD_PAGE_SIZE)
        self.assertEqual(response.context["tasks_count"], self.total)

    def test_default_page_contains_today(self):
        response = self.get()
        self.assertEqual(response.context["page"].number, 3)
        self.assertIn("soon 0", self.rendered_titles(response))

    def test_explicit_page_wins(self):
        response = self.get(page="1")
        self.assertEqual(self.rendered_titles(response)[0], "past 0")

    def test_invalid_page_values_fall_back(self):
        for raw in ("abc", "²", "-3", "99999"):
            with self.subTest(raw=raw):
                self.assertIn(self.get(page=raw).context["page"].number, (1, 3))

    def test_filters_are_kept_in_page_links(self):
        response = self.get(q="past", page="1")
        self.assertEqual(response.context["filter_query"], "q=past")
        self.assertContains(response, 'href="?q=past&amp;page=2"')

    def test_filtered_default_page_with_nothing_upcoming(self):
        # Only past tasks match: open on the last page rather than past the end.
        response = self.get(status=TaskStatus.TODO)
        self.assertEqual(response.context["page"].number, 2)

    def test_small_boards_have_no_pager(self):
        other = User.objects.create_user("sara", password="pass12345")
        Task.objects.create(user=other, title="one", date=self.today)
        self.client.force_login(other)
        response = self.get()
        self.assertNotContains(response, 'rel="next"')
        self.assertEqual(self.rendered_titles(response), ["one"])
