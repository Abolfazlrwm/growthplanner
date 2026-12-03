"""Live JSON search behind the command palette (Ctrl/⌘+K)."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.goals.models import Goal
from apps.habits.models import Habit
from apps.tasks.models import Task

User = get_user_model()


class CmdkSearchTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ali", password="pass12345")
        cls.other = User.objects.create_user("sara", password="pass12345")
        cls.today = timezone.localdate()
        Task.objects.create(user=cls.user, title="مطالعه ریاضیات", date=cls.today)
        Task.objects.create(user=cls.other, title="مطالعه فیزیک دیگران", date=cls.today)
        cls.goal = Goal.objects.create(user=cls.user, title="کنکور ۱۴۰۵", deadline=cls.today)
        Goal.objects.create(user=cls.other, title="هدف متعلق به کاربر دیگر", deadline=cls.today)
        cls.habit = Habit.objects.create(user=cls.user, title="ورزش صبحگاهی")
        Habit.objects.create(user=cls.other, title="عادت کاربر دیگر")

    def test_requires_login(self):
        response = self.client.get(reverse("core:cmdk_search"), {"q": "مطالعه"})
        self.assertEqual(response.status_code, 302)

    def test_short_queries_return_nothing(self):
        self.client.force_login(self.user)
        for query in ("", "م", "ا"):
            response = self.client.get(reverse("core:cmdk_search"), {"q": query})
            self.assertEqual(response.json(), {"results": []})

    def test_finds_own_tasks_with_a_jumped_link(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("core:cmdk_search"), {"q": "مطالعه"})
        results = response.json()["results"]
        self.assertEqual(len(results), 1)
        task = results[0]
        self.assertEqual(task["kind"], "task")
        self.assertEqual(task["label"], "مطالعه ریاضیات")
        self.assertEqual(task["url"], f"{reverse('tasks:list')}?date={self.today.isoformat()}")

    def test_finds_own_goals_and_habits(self):
        self.client.force_login(self.user)
        goal_hit = self.client.get(reverse("core:cmdk_search"), {"q": "کنکور"}).json()["results"]
        self.assertEqual(goal_hit[0]["kind"], "goal")
        self.assertEqual(goal_hit[0]["url"], reverse("goals:detail", args=[self.goal.pk]))
        habit_hit = self.client.get(reverse("core:cmdk_search"), {"q": "ورزش"}).json()["results"]
        self.assertEqual(habit_hit[0]["kind"], "habit")
        self.assertEqual(habit_hit[0]["url"], reverse("habits:detail", args=[self.habit.pk]))

    def test_never_leaks_other_users_data(self):
        self.client.force_login(self.user)
        for query in ("فیزیک", "متعلق", "کاربر دیگر"):
            results = self.client.get(reverse("core:cmdk_search"), {"q": query}).json()["results"]
            self.assertEqual(results, [])
