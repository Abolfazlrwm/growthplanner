import datetime as dt

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from apps.habits.models import Habit
from apps.habits.services import sync_habits_for_date
from apps.tasks.models import Tag, Task


class HabitEventTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("habit-user", password="StrongTest_41Pass")
        self.client.force_login(self.user)

    def test_recurrence_preserves_priority_and_tags(self):
        label = Tag.objects.create(user=self.user, name="learning")
        habit = Habit.objects.create(user=self.user, title="Study", priority="high")
        habit.tags.add(label)
        tomorrow = timezone.localdate() + dt.timedelta(days=1)
        tasks = sync_habits_for_date(self.user, tomorrow)
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0].priority, "high")
        self.assertEqual(list(tasks[0].tags.all()), [label])
        self.assertEqual(sync_habits_for_date(self.user, tomorrow), [])

    def test_far_habit_reads_do_not_generate_rows(self):
        Habit.objects.create(user=self.user, title="Reading")
        sync_habits_for_date(self.user, timezone.localdate() + dt.timedelta(days=2000))
        self.assertEqual(Task.objects.count(), 0)

    def test_habit_end_without_start_is_invalid(self):
        habit = Habit(user=self.user, title="Invalid", end_time=dt.time(12))
        with self.assertRaises(ValidationError):
            habit.full_clean()

    def test_recurrence_starts_on_chosen_date(self):
        today = timezone.localdate()
        habit = Habit.objects.create(user=self.user, title="Starts later", starts_on=today + dt.timedelta(days=2))
        self.assertEqual(sync_habits_for_date(self.user, today), [])
        self.assertEqual(len(sync_habits_for_date(self.user, habit.starts_on)), 1)

    def test_edit_habit_updates_future_but_preserves_history(self):
        from apps.habits.services import reconcile_future_occurrences

        today = timezone.localdate()
        habit = Habit.objects.create(user=self.user, title="Old title")
        yesterday = Task.objects.create(user=self.user, habit=habit, title="History", date=today - dt.timedelta(days=1), status="done")
        future = Task.objects.create(user=self.user, habit=habit, title="Old title", date=today + dt.timedelta(days=1))
        habit.title = "New title"
        habit.save()
        reconcile_future_occurrences(habit)
        yesterday.refresh_from_db()
        future.refresh_from_db()
        self.assertEqual(yesterday.title, "History")
        self.assertEqual(future.title, "New title")
        habit.active = False
        habit.save()
        reconcile_future_occurrences(habit)
        self.assertFalse(Task.objects.filter(pk=future.pk).exists())
        self.assertTrue(Task.objects.filter(pk=yesterday.pk).exists())
