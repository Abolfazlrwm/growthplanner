"""JSON import/restore: the inverse of the account export, additive and all-or-nothing."""
import datetime as dt
import json

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from apps.accounts.data_import import DataImportError, import_account_data, parse_upload
from apps.accounts.models import DataImport
from apps.goals.models import Goal, Milestone
from apps.habits.models import Habit
from apps.journal.models import DayNote
from apps.tasks.models import FocusSession, SubTask, Tag, Task, TaskStatus

User = get_user_model()
PASSWORD = "S3cure-pass-987"


def build_account(user):
    """A small but complete account touching every exported relation."""
    goal = Goal.objects.create(user=user, title="Ship v2", description="d", deadline=dt.date(2026, 12, 1))
    Milestone.objects.create(user=user, goal=goal, title="Beta", due_date=dt.date(2026, 10, 1), is_completed=True)
    tag = Tag.objects.create(user=user, name="Work")
    habit = Habit.objects.create(user=user, title="Run", weekdays="0,2", goal=goal, starts_on=dt.date(2026, 5, 1))
    habit.tags.add(tag)
    task = Task.objects.create(
        user=user, title="Write spec", date=dt.date(2026, 5, 5), goal=goal, priority="high",
        start_time=dt.time(9), end_time=dt.time(10), status=TaskStatus.DONE,
    )
    task.tags.add(tag)
    Task.objects.create(user=user, title="Run", date=dt.date(2026, 5, 9), habit=habit)
    SubTask.objects.create(user=user, task=task, title="Outline", is_completed=True, position=1)
    FocusSession.objects.create(user=user, task=task, date=dt.date(2026, 5, 5), minutes=25)
    DayNote.objects.create(user=user, date=dt.date(2026, 5, 5), text="Good day", mood=4)


class ImportRoundTripTests(TestCase):
    def setUp(self):
        self.source = User.objects.create_user("source", password=PASSWORD)
        self.target = User.objects.create_user("target", password=PASSWORD)
        build_account(self.source)
        self.client.force_login(self.source)
        self.export_bytes = self.client.get(reverse("accounts:export")).content
        self.client.force_login(self.target)

    def upload(self, content=None, confirm=True, name="export.json"):
        data = {"file": SimpleUploadedFile(name, self.export_bytes if content is None else content)}
        if confirm:
            data["confirm"] = "on"
        return self.client.post(reverse("accounts:import"), data, follow=True)

    def test_round_trip_recreates_everything_for_the_new_owner(self):
        response = self.upload()
        self.assertContains(response, "ورود انجام شد")
        target = self.target
        goal = Goal.objects.get(user=target)
        self.assertEqual((goal.title, goal.deadline), ("Ship v2", dt.date(2026, 12, 1)))
        self.assertEqual(Milestone.objects.get(user=target).goal, goal)
        habit = Habit.objects.get(user=target)
        self.assertEqual((habit.weekdays, habit.goal, habit.starts_on), ("0,2", goal, dt.date(2026, 5, 1)))
        self.assertEqual(list(habit.tags.values_list("name", flat=True)), ["Work"])
        task = Task.objects.get(user=target, title="Write spec")
        self.assertEqual((task.goal, task.priority, task.status), (goal, "high", "done"))
        self.assertEqual((task.start_time, task.end_time), (dt.time(9), dt.time(10)))
        self.assertEqual(list(task.tags.values_list("name", flat=True)), ["Work"])
        self.assertEqual(Task.objects.get(user=target, title="Run").habit, habit)
        self.assertEqual(SubTask.objects.get(user=target).task, task)
        self.assertEqual(FocusSession.objects.get(user=target).task, task)
        self.assertEqual(DayNote.objects.get(user=target).text, "Good day")
        # The source account is untouched and no row was moved between accounts.
        self.assertEqual(Task.objects.filter(user=self.source).count(), 2)
        self.assertEqual(DataImport.objects.get(user=target).summary["created"]["tasks"], 2)

    def test_same_file_cannot_be_imported_twice(self):
        self.upload()
        response = self.upload()
        self.assertContains(response, "قبلاً وارد شده است")
        self.assertEqual(Task.objects.filter(user=self.target).count(), 2)

    def test_import_is_additive_and_keeps_existing_notes_and_tags(self):
        Tag.objects.create(user=self.target, name="work")  # same normalised name
        DayNote.objects.create(user=self.target, date=dt.date(2026, 5, 5), text="mine")
        Task.objects.create(user=self.target, title="already here", date=dt.date(2026, 5, 1))
        response = self.upload()
        self.assertContains(response, "دست‌نخورده ماند")
        self.assertEqual(DayNote.objects.get(user=self.target).text, "mine")
        self.assertEqual(Tag.objects.filter(user=self.target).count(), 1)
        self.assertEqual(Task.objects.filter(user=self.target).count(), 3)

    def test_requires_confirmation(self):
        self.upload(confirm=False)
        self.assertFalse(Task.objects.filter(user=self.target).exists())

    def test_english_summary(self):
        self.client.cookies["lang"] = "en"
        response = self.upload()
        self.assertContains(response, "Import finished: 1 tags, 1 goals")


class ImportRejectionTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("ali", password=PASSWORD)

    def payload(self, **sections):
        return {"schema_version": "2.0", **sections}

    def run_import(self, payload):
        raw = json.dumps(payload).encode()
        parsed, digest = parse_upload(raw)
        return import_account_data(self.user, parsed, digest)

    def test_rejects_non_json_wrong_shape_and_versions(self):
        for raw in (b"not json", b"[]", json.dumps({"schema_version": "1.0"}).encode(),
                    json.dumps({"tasks": []}).encode(), b"\xff\xfe"):
            with self.subTest(raw=raw[:20]), self.assertRaises(DataImportError):
                parse_upload(raw)

    def test_rejects_oversized_files(self):
        with self.assertRaises(DataImportError):
            parse_upload(b" " * (5 * 1024 * 1024 + 1))

    def test_one_bad_row_rolls_back_everything(self):
        payload = self.payload(
            goals=[{"id": 1, "title": "ok", "deadline": "2026-12-01"}],
            tasks=[
                {"id": 1, "title": "fine", "date": "2026-05-05"},
                {"id": 2, "title": "far", "date": "9999-12-31"},
            ],
        )
        with self.assertRaises(DataImportError) as caught:
            self.run_import(payload)
        self.assertIn("tasks", caught.exception.en)
        self.assertFalse(Goal.objects.exists() or Task.objects.exists() or DataImport.objects.exists())

    def test_invalid_values_are_reported_not_crashing(self):
        cases = [
            {"tasks": [{"title": "x", "date": "not-a-date"}]},
            {"tasks": [{"title": "x", "date": "2026-05-05", "status": "bogus"}]},
            {"tasks": [{"title": "x", "date": "2026-05-05", "start_time": "10:00", "end_time": "09:00"}]},
            {"tasks": [{"title": "x" * 500, "date": "2026-05-05"}]},
            {"tasks": "nope"},
            {"habits": [{"title": "h", "weekdays": "9"}]},
            {"notes": [{"date": "2026-05-05", "mood": 9}]},
            {"focus_sessions": [{"date": "2026-05-05"}]},
            {"goals": [{"title": "g"}]},
        ]
        for sections in cases:
            with self.subTest(sections=str(sections)[:60]), self.assertRaises(DataImportError):
                self.run_import(self.payload(**sections))
        self.assertFalse(Task.objects.exists())

    def test_ids_in_the_file_never_reach_other_accounts(self):
        other = User.objects.create_user("sara", password=PASSWORD)
        foreign_goal = Goal.objects.create(user=other, title="private", deadline=dt.date(2026, 12, 1))
        result = self.run_import(self.payload(
            tasks=[{"id": 1, "title": "mine", "date": "2026-05-05", "goal_id": foreign_goal.pk}],
            subtasks=[{"task_id": 424242, "title": "orphan"}],
        ))
        task = Task.objects.get(user=self.user)
        self.assertIsNone(task.goal)  # the goal id only maps to goals inside the file
        self.assertEqual(result.skipped["subtasks"], 1)
        self.assertEqual(Goal.objects.get(pk=foreign_goal.pk).tasks.count(), 0)


class ImportEndpointTests(TestCase):
    def test_requires_login_and_post(self):
        url = reverse("accounts:import")
        self.assertEqual(self.client.post(url).status_code, 302)
        user = User.objects.create_user("ali", password=PASSWORD)
        self.client.force_login(user)
        self.assertEqual(self.client.get(url).status_code, 405)

    def test_settings_page_offers_the_import_form(self):
        user = User.objects.create_user("ali", password=PASSWORD)
        self.client.force_login(user)
        response = self.client.get(reverse("accounts:settings"))
        self.assertContains(response, reverse("accounts:import"))
        self.assertContains(response, 'enctype="multipart/form-data"')
