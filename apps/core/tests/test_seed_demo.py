"""The seed_demo management command."""
import io

from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings

from apps.goals.models import Goal
from apps.habits.models import Habit
from apps.tasks.models import Task

User = get_user_model()


@override_settings(DEBUG=True)
class SeedDemoTests(TestCase):
    def run_command(self, *args):
        out = io.StringIO()
        call_command("seed_demo", *args, stdout=out)
        return out.getvalue()

    def test_creates_a_usable_account_with_data(self):
        output = self.run_command("--password", "Demo-pass-2026")
        user = User.objects.get(username="demo")
        self.assertTrue(user.check_password("Demo-pass-2026"))
        self.assertIn("demo / Demo-pass-2026", output)
        self.assertGreater(Task.objects.filter(user=user).count(), 100)
        self.assertEqual(Habit.objects.filter(user=user).count(), 3)
        self.assertEqual(Goal.objects.filter(user=user).count(), 3)
        self.assertTrue(Task.objects.filter(user=user, habit__isnull=False).exists())

    def test_random_password_when_none_is_given(self):
        output = self.run_command("--username", "guest")
        password = output.split("guest / ")[1].split()[0]
        self.assertTrue(User.objects.get(username="guest").check_password(password))

    def test_never_overwrites_an_account_without_replace(self):
        User.objects.create_user("demo", password="keep-me-123")
        with self.assertRaises(CommandError):
            self.run_command()
        self.assertTrue(User.objects.get(username="demo").check_password("keep-me-123"))
        self.run_command("--replace", "--password", "New-pass-2026")
        self.assertTrue(User.objects.get(username="demo").check_password("New-pass-2026"))

    def test_same_seed_gives_the_same_data(self):
        self.run_command("--username", "a", "--seed", "3")
        self.run_command("--username", "b", "--seed", "3")
        titles = lambda name: list(Task.objects.filter(user__username=name).order_by("date", "id").values_list("title", "status"))  # noqa: E731
        self.assertEqual(titles("a"), titles("b"))

    @override_settings(DEBUG=False)
    def test_refuses_in_production_without_force(self):
        with self.assertRaises(CommandError):
            self.run_command()
        self.assertFalse(User.objects.exists())
