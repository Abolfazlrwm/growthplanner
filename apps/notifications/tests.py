import datetime as dt
from unittest import mock

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import EmailVerification
from apps.goals.models import Goal, Milestone
from apps.habits.models import Habit
from apps.notifications.models import (
    EmailOutbox,
    Notification,
    NotificationKind,
    NotificationPreference,
    OutboxStatus,
)
from apps.notifications.services import (
    notify,
    notify_and_email,
    on_task_completed,
    queue_daily_reminders,
    queue_email,
    queue_weekly_digest,
    send_outbox,
)
from apps.tasks.models import Task, TaskStatus

User = get_user_model()


def confirm_email(user):
    """Notification email only goes to confirmed addresses."""
    EmailVerification.objects.create(user=user, email=user.email, verified_at=timezone.now())

# A "configured SMTP" environment whose real backend is the in-memory collector,
# so send_outbox exercises its full path and mail.outbox captures deliveries.
SMTP_LIKE = {
    "EMAIL_BACKEND": "django.core.mail.backends.locmem.EmailBackend",
    "EMAIL_HOST": "smtp.test",
}


class NotifyServiceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ali", password="pass12345", email="ali@example.com")
        confirm_email(cls.user)

    def test_notify_creates_an_in_app_notification(self):
        notification = notify(self.user, NotificationKind.SYSTEM, "سلام", body="متن", url="/")
        self.assertEqual(Notification.objects.count(), 1)
        self.assertFalse(notification.is_read)

    def test_notify_dedupes_on_user_kind_and_key(self):
        first = notify(self.user, NotificationKind.REMINDER, "یادآور", dedupe_key="reminder:2026-12-03")
        second = notify(self.user, NotificationKind.REMINDER, "یادآور", dedupe_key="reminder:2026-12-03")
        other_user = User.objects.create_user("sara", password="pass12345")
        third = notify(other_user, NotificationKind.REMINDER, "یادآور", dedupe_key="reminder:2026-12-03")
        self.assertIsNotNone(first)
        self.assertIsNone(second)
        self.assertIsNotNone(third)

    @override_settings(**SMTP_LIKE)
    def test_notify_and_email_queues_email_when_smtp_is_configured(self):
        copy = {"title": "گام «A» تکمیل شد", "body": "بدنه", "subject": "موضوع"}
        notification = notify_and_email(self.user, NotificationKind.MILESTONE_DONE, copy)
        self.assertEqual(EmailOutbox.objects.count(), 1)
        outbox = EmailOutbox.objects.get()
        self.assertEqual(outbox.to_email, "ali@example.com")
        self.assertEqual(outbox.status, OutboxStatus.QUEUED)
        self.assertEqual(outbox.notification, notification)

    def test_notify_and_email_skips_email_without_smtp(self):
        copy = {"title": "گام «A» تکمیل شد", "body": "بدنه", "subject": "موضوع"}
        notify_and_email(self.user, NotificationKind.MILESTONE_DONE, copy)
        self.assertEqual(Notification.objects.count(), 1)
        self.assertEqual(EmailOutbox.objects.count(), 0)

    @override_settings(**SMTP_LIKE)
    def test_notify_and_email_respects_the_user_email_switch(self):
        NotificationPreference.objects.create(user=self.user, email_enabled=False)
        copy = {"title": "گام «A» تکمیل شد", "body": "بدنه", "subject": "موضوع"}
        notify_and_email(self.user, NotificationKind.MILESTONE_DONE, copy)
        self.assertEqual(EmailOutbox.objects.count(), 0)

    def test_english_copy_is_used_for_english_users(self):
        copy_en = {"title": "Milestone “A” completed", "body": "body", "subject": "subject"}
        notification = notify_and_email(self.user, NotificationKind.MILESTONE_DONE, copy_en)
        self.assertIn("completed", notification.title)


class OutboxDeliveryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ali", password="pass12345", email="ali@example.com")
        confirm_email(cls.user)

    @override_settings(**SMTP_LIKE)
    def test_send_outbox_delivers_and_marks_sent(self):
        queue_email("ali@example.com", "موضوع", "متن")
        sent, failed, retried = send_outbox()
        self.assertEqual((sent, failed, retried), (1, 0, 0))
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["ali@example.com"])
        self.assertEqual(EmailOutbox.objects.get().status, OutboxStatus.SENT)

    def test_send_outbox_drains_rows_regardless_of_the_smtp_host(self):
        # Without EMAIL_HOST nothing is queued at trigger time; anything already in the
        # outbox still goes out through whatever backend is configured (console here).
        queue_email("ali@example.com", "موضوع", "متن")
        sent, failed, retried = send_outbox()
        self.assertEqual((sent, failed, retried), (1, 0, 0))
        self.assertEqual(EmailOutbox.objects.get().status, OutboxStatus.SENT)

    @override_settings(**SMTP_LIKE)
    def test_failed_sends_retry_with_backoff_then_permanently_fail(self):
        queue_email("ali@example.com", "موضوع", "متن")
        later = timezone.now() + dt.timedelta(hours=2)  # skip past each backoff window
        with mock.patch("apps.notifications.services.EmailMessage", side_effect=Exception("smtp down")):
            first = send_outbox(now=later)
            self.assertEqual(first, (0, 0, 1))
            item = EmailOutbox.objects.get()
            self.assertEqual(item.status, OutboxStatus.QUEUED)
            self.assertEqual(item.attempts, 1)
            self.assertIn("smtp down", item.last_error)
            self.assertGreater(item.next_attempt_at, timezone.now())
        with mock.patch("apps.notifications.services.EmailMessage", side_effect=Exception("smtp down")):
            send_outbox(now=later + dt.timedelta(hours=2))
        self.assertEqual(EmailOutbox.objects.get().attempts, 2)
        with mock.patch("apps.notifications.services.EmailMessage", side_effect=Exception("smtp down")):
            send_outbox(now=later + dt.timedelta(hours=4))
        item = EmailOutbox.objects.get()
        self.assertEqual(item.status, OutboxStatus.FAILED)
        self.assertEqual(item.attempts, item.max_attempts)
        self.assertEqual(mail.outbox, [])


class HabitStreakTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ali", password="pass12345")
        cls.goal = Goal.objects.create(user=cls.user, title="هدف", deadline=timezone.localdate())
        cls.habit = Habit.objects.create(user=cls.user, goal=cls.goal, title="ورزش")

    def _done_task(self, day):
        return Task.objects.create(
            user=self.user, goal=self.goal, habit=self.habit, title="ورزش", date=day, status=TaskStatus.DONE,
        )

    def test_streak_milestone_fires_at_seven_days(self):
        today = timezone.localdate()
        for offset in range(6, 0, -1):
            self._done_task(today - dt.timedelta(days=offset))
        task = self._done_task(today)
        notification = on_task_completed(task)
        self.assertIsNotNone(notification)
        self.assertEqual(notification.kind, NotificationKind.HABIT_STREAK)
        self.assertIn("7", notification.title)
        self.assertEqual(notification.dedupe_key, f"habit:{self.habit.pk}:7")

    def test_each_milestone_notifies_only_once(self):
        task = self._done_task(timezone.localdate())
        first = on_task_completed(task)
        second = on_task_completed(task)
        self.assertIsNone(first)  # streak 1: below the first milestone (3)
        self.assertIsNone(second)
        self._done_task(timezone.localdate() - dt.timedelta(days=1))
        self._done_task(timezone.localdate() - dt.timedelta(days=2))
        reached = on_task_completed(task)
        self.assertIsNotNone(reached)
        again = on_task_completed(task)
        self.assertIsNone(again)

    def test_plain_tasks_never_fire_streak_notifications(self):
        task = Task.objects.create(user=self.user, title="کار ساده", date=timezone.localdate(), status=TaskStatus.DONE)
        self.assertIsNone(on_task_completed(task))


class MilestoneHookTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ali", password="pass12345")
        cls.goal = Goal.objects.create(user=cls.user, title="هدف", deadline=timezone.localdate())
        cls.milestone = Milestone.objects.create(user=cls.user, goal=cls.goal, title="گام اول")

    def setUp(self):
        self.client.force_login(self.user)

    def test_toggling_a_milestone_creates_a_notification(self):
        response = self.client.post(
            reverse("goals:milestone_toggle", args=[self.goal.pk, self.milestone.pk]), follow=True
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Notification.objects.count(), 1)
        notification = Notification.objects.get()
        self.assertEqual(notification.kind, NotificationKind.MILESTONE_DONE)
        self.assertIn(self.milestone.title, notification.title)
        self.assertEqual(notification.url, reverse("goals:detail", args=[self.goal.pk]))

    def test_re_toggling_does_not_duplicate_the_celebration(self):
        url = reverse("goals:milestone_toggle", args=[self.goal.pk, self.milestone.pk])
        self.client.post(url)
        self.client.post(url)  # back to uncompleted
        self.client.post(url)  # completed again
        self.assertEqual(Notification.objects.filter(kind=NotificationKind.MILESTONE_DONE).count(), 1)


class ReminderCommandTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ali", password="pass12345", email="ali@example.com")
        confirm_email(cls.user)

    @override_settings(**SMTP_LIKE)
    def test_open_tasks_produce_one_reminder_and_no_duplicate_on_rerun(self):
        Task.objects.create(user=self.user, title="تسک امروز", date=timezone.localdate())
        queued = queue_daily_reminders()
        self.assertEqual(queued, 1)
        self.assertEqual(Notification.objects.count(), 1)
        self.assertEqual(EmailOutbox.objects.count(), 1)
        self.assertEqual(queue_daily_reminders(), 0)
        self.assertEqual(Notification.objects.count(), 1)

    def test_finished_days_produce_no_reminder(self):
        Task.objects.create(user=self.user, title="تسک تمام‌شده", date=timezone.localdate(), status=TaskStatus.DONE)
        self.assertEqual(queue_daily_reminders(), 0)

    @override_settings(**SMTP_LIKE)
    def test_management_command_matches_the_service(self):
        Task.objects.create(user=self.user, title="تسک امروز", date=timezone.localdate())
        call_command("queue_reminders")
        self.assertEqual(Notification.objects.count(), 1)


class DigestTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ali", password="pass12345", email="ali@example.com")
        confirm_email(cls.user)

    @override_settings(**SMTP_LIKE)
    def test_opted_in_users_get_a_weekly_digest(self):
        NotificationPreference.objects.create(user=self.user, weekly_digest=True)
        Task.objects.create(
            user=self.user, title="انجام‌شده", date=timezone.localdate(), status=TaskStatus.DONE,
        )
        self.assertEqual(queue_weekly_digest(), 1)
        self.assertEqual(EmailOutbox.objects.count(), 1)
        self.assertEqual(queue_weekly_digest(), 0)  # deduped on rerun

    def test_opted_out_users_get_nothing(self):
        Task.objects.create(
            user=self.user, title="انجام‌شده", date=timezone.localdate(), status=TaskStatus.DONE,
        )
        self.assertEqual(queue_weekly_digest(), 0)

    @override_settings(**SMTP_LIKE)
    def test_inactive_users_are_skipped(self):
        NotificationPreference.objects.create(user=self.user, weekly_digest=True)
        Task.objects.create(
            user=self.user, title="انجام‌شده", date=timezone.localdate(), status=TaskStatus.DONE,
        )
        self.user.is_active = False
        self.user.save()
        self.assertEqual(queue_weekly_digest(), 0)


class NotificationCenterViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ali", password="pass12345")
        cls.other = User.objects.create_user("sara", password="pass12345")

    def setUp(self):
        self.client.force_login(self.user)

    def test_list_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("notifications:list"))
        self.assertEqual(response.status_code, 302)

    def test_list_shows_the_users_notifications(self):
        Notification.objects.create(user=self.user, kind=NotificationKind.SYSTEM, title="اعلان تست")
        response = self.client.get(reverse("notifications:list"))
        self.assertContains(response, "اعلان تست")

    def test_go_marks_read_and_follows_internal_links_only(self):
        internal = Notification.objects.create(
            user=self.user, title="داخلی", url=reverse("core:home"),
        )
        external = Notification.objects.create(
            user=self.user, title="بیرونی", url="https://evil.example",
        )
        response = self.client.get(reverse("notifications:go", args=[internal.pk]))
        self.assertRedirects(response, reverse("core:home"))
        self.assertTrue(Notification.objects.get(pk=internal.pk).is_read)
        response = self.client.get(reverse("notifications:go", args=[external.pk]))
        self.assertRedirects(response, reverse("notifications:list"))
        # The click still counts as read, but the stored foreign URL is never followed.
        self.assertTrue(Notification.objects.get(pk=external.pk).is_read)

    def test_go_rejects_other_users_notifications(self):
        foreign = Notification.objects.create(user=self.other, title="مال کسی دیگر")
        response = self.client.get(reverse("notifications:go", args=[foreign.pk]))
        self.assertEqual(response.status_code, 404)

    def test_read_all_marks_every_unread_row(self):
        Notification.objects.create(user=self.user, title="یک")
        Notification.objects.create(user=self.user, title="دو")
        Notification.objects.create(user=self.user, title="خوانده", is_read=True)
        response = self.client.post(reverse("notifications:read_all"), follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Notification.objects.filter(is_read=False).exists())

    def test_unread_count_endpoint(self):
        Notification.objects.create(user=self.user, title="یک")
        Notification.objects.create(user=self.user, title="دو")
        Notification.objects.create(user=self.other, title="مال کسی دیگر")
        response = self.client.get(reverse("notifications:unread_count"))
        self.assertEqual(response.json(), {"unread": 2})

    def test_workspace_nav_shows_the_badge_and_link(self):
        Notification.objects.create(user=self.user, title="یک")
        Notification.objects.create(user=self.user, title="دو")
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, "/notifications/")
        self.assertContains(response, "rail-badge")
        self.assertContains(response, ">2<")

    def test_set_language_stores_the_email_language(self):
        self.client.get(reverse("core:set_language", args=["en"]))
        self.assertEqual(NotificationPreference.objects.get(user=self.user).lang, "en")
        self.client.get(reverse("core:set_language", args=["fa"]))
        self.assertEqual(NotificationPreference.objects.get(user=self.user).lang, "fa")


class CheckEmailCommandTests(TestCase):
    @override_settings(**SMTP_LIKE)
    def test_check_email_sends_one_test_message(self):
        call_command("check_email", "--to", "me@example.com")
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].subject, "GrowthPlanner test email")
        self.assertEqual(mail.outbox[0].to, ["me@example.com"])

    def test_check_email_reports_backend_errors(self):
        with mock.patch(
            "apps.notifications.management.commands.check_email.get_connection",
            side_effect=Exception("connection refused"),
        ):
            with self.assertRaises(CommandError):
                call_command("check_email", "--to", "me@example.com")
