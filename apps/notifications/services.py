"""Create in-app notifications, queue emails and drain the outbox with retries.

Everything user-visible is written once, in the user's language, at trigger time:
request-driven hooks pass `request.ui_lang`, cron-driven ones read the stored
`NotificationPreference.lang`. The English HTML layer (`apps.core.i18n`) only
translates rendered pages, so stored titles must already be in the right language.
"""
import datetime as dt
import logging

from django.conf import settings
from django.core.mail import EmailMessage, get_connection
from django.urls import reverse
from django.utils import timezone

from apps.tasks.models import OPEN_STATUSES, Task, TaskStatus

from .models import EmailOutbox, Notification, NotificationKind, NotificationPreference, OutboxStatus

logger = logging.getLogger(__name__)

# A streak notification fires when the chain reaches one of these lengths.
STREAK_MILESTONES = (3, 7, 14, 30, 50, 100, 365)

REMINDER_BACKOFF_SECONDS = 300  # first retry after 5 minutes, then doubling, capped below
BACKOFF_CAP_SECONDS = 3600
OUTBOX_BATCH = 50

TOP_TASKS_IN_REMINDER = 5

_STRINGS = {
    "reminder": {
        "fa": {"title": "{n} کار برای امروز داری", "body": "منتظر تو هستند: {t}", "subject": "برنامهٔ امروز تو"},
        "en": {"title": "You have {n} tasks for today", "body": "Waiting for you: {t}", "subject": "Your plan for today"},
    },
    "habit_streak": {
        "fa": {"title": "زنجیرهٔ {n} روزه برای «{t}»", "body": "این مسیر را ادامه بده؛ ثبات همه‌چیز است.", "subject": "زنجیرهٔ {n} روزه!"},
        "en": {"title": "{n}-day streak for “{t}”", "body": "Keep the chain going; consistency is everything.", "subject": "{n}-day streak!"},
    },
    "milestone_done": {
        "fa": {"title": "گام «{t}» تکمیل شد", "body": "هدف «{g}» یک قدم جلوتر رفت.", "subject": "گام «{t}» تکمیل شد"},
        "en": {"title": "Milestone “{t}” completed", "body": "“{g}” moved one step forward.", "subject": "Milestone “{t}” completed"},
    },
    "digest": {
        "fa": {"title": "خلاصهٔ هفتگی رشد تو", "body": "{t} تسک، {h} عادت، {j} یادداشت در این هفته.", "subject": "خلاصهٔ هفتگی GrowthPlanner"},
        "en": {"title": "Your weekly growth digest", "body": "{t} tasks, {h} habits, {j} notes this week.", "subject": "Your GrowthPlanner weekly digest"},
    },
}


def _copy(kind, lang, **ctx):
    """Look up the fa/en copy for a kind; unknown languages fall back to the source language."""
    table = _STRINGS[kind]
    return {k: v.format(**ctx) for k, v in table.get(lang, table["fa"]).items()}


def email_verified(user):
    from apps.accounts.email_verification import is_verified

    return is_verified(user)


def email_configured():
    """True when a real SMTP host is set, i.e. the resolved backend can actually deliver."""
    return bool(settings.EMAIL_HOST)


def notify(user, kind, title, body="", url="", dedupe_key=""):
    """Create one in-app notification, or None when `dedupe_key` already fired for this user+kind."""
    if dedupe_key and Notification.objects.filter(user=user, kind=kind, dedupe_key=dedupe_key).exists():
        return None
    return Notification.objects.create(
        user=user, kind=kind, title=title[:200], body=body[:500], url=url[:200], dedupe_key=dedupe_key[:120],
    )


def queue_email(to_email, subject, text_body, notification=None):
    """Append a plain-text email to the outbox; actual sending happens in `send_outbox`."""
    return EmailOutbox.objects.create(
        to_email=to_email, subject=subject[:200], text_body=text_body, notification=notification,
    )


def notify_and_email(user, kind, copy, url="", email_body=None, dedupe_key=""):
    """Store the in-app notification and, when the user allows it and SMTP exists, queue an email.

    `copy` is the dict from `_copy`: {"title", "body", "subject"} already formatted.
    """
    pref = NotificationPreference.get_for(user)
    notification = notify(user, kind, copy["title"], copy["body"], url, dedupe_key)
    if notification and pref.email_enabled and email_configured() and user.email and email_verified(user):
        queue_email(user.email, copy["subject"], email_body or copy["body"], notification=notification)
    return notification


def on_task_completed(task):
    """Fire streak milestones when a habit-linked task just reached DONE."""
    if not task.habit_id:
        return None
    from apps.habits.services import habit_streak

    streak = habit_streak(task.habit, task.date)
    reached = [m for m in STREAK_MILESTONES if m <= streak]
    if not reached:
        return None
    milestone = reached[-1]
    lang = getattr(task, "_ui_lang", "fa")
    copy = _copy("habit_streak", lang, n=milestone, t=task.habit.title)
    return notify(
        task.user, NotificationKind.HABIT_STREAK, copy["title"], copy["body"],
        reverse("habits:detail", args=[task.habit.pk]), dedupe_key=f"habit:{task.habit_id}:{milestone}",
    )


def on_milestone_completed(milestone, lang="fa"):
    """Celebrate a goal milestone in-app and, when allowed, by email."""
    copy = _copy("milestone_done", lang, t=milestone.title, g=milestone.goal.title)
    email_body = (
        f"{copy['title']}\n{copy['body']}\n"
        f"{settings.PUBLIC_ORIGIN}{reverse('goals:detail', args=[milestone.goal.pk])}"
    ).strip()
    return notify_and_email(
        milestone.user, NotificationKind.MILESTONE_DONE, copy,
        url=reverse("goals:detail", args=[milestone.goal.pk]),
        email_body=email_body, dedupe_key=f"milestone:{milestone.pk}",
    )


def queue_daily_reminders(day=None):
    """Queue one reminder per user about today's still-open tasks; safe to run repeatedly."""
    day = day or timezone.localdate()
    queued = 0
    user_ids = (
        Task.objects.filter(date=day).values_list("user_id", flat=True).distinct()
        | Task.objects.filter(habit__active=True).values_list("user_id", flat=True).distinct()
    )
    for user_id in user_ids:
        user = _reminder_user(user_id)
        if user is None:
            continue
        from apps.habits.services import sync_habits_for_date

        sync_habits_for_date(user, day)
        open_tasks = list(
            Task.objects.filter(user=user, date=day, status__in=OPEN_STATUSES)
            .exclude(habit__isnull=False, status=TaskStatus.DONE)
            .select_related("goal").order_by("-priority", "start_time", "id")[:TOP_TASKS_IN_REMINDER]
        )
        if not open_tasks:
            continue
        titles = "، ".join(t.title for t in open_tasks[:TOP_TASKS_IN_REMINDER])
        pref = NotificationPreference.get_for(user)
        copy = _copy("reminder", pref.lang, n=Task.objects.filter(user=user, date=day, status__in=OPEN_STATUSES).count(), t=titles)
        email_body = "\n".join(
            f"- {t.start_time.strftime('%H:%M') + ' ' if t.start_time else ''}{t.title}" for t in open_tasks
        ) + f"\n{settings.PUBLIC_ORIGIN}{reverse('core:home')}"
        if notify_and_email(
            user, NotificationKind.REMINDER, copy, url=reverse("core:home"),
            email_body=email_body, dedupe_key=f"reminder:{day.isoformat()}",
        ):
            queued += 1
    return queued


def _reminder_user(user_id):
    from django.contrib.auth import get_user_model

    User = get_user_model()
    return User.objects.filter(id=user_id, is_active=True).first()


def queue_weekly_digest(day=None):
    """Queue last-7-days activity digests for users who opted in; users with zero activity are skipped."""
    day = day or timezone.localdate()
    window_start = day - dt.timedelta(days=6)
    queued = 0
    for pref in NotificationPreference.objects.filter(weekly_digest=True, user__is_active=True).select_related("user"):
        user = pref.user
        if not user.email:
            continue
        tasks_done = Task.objects.filter(user=user, status=TaskStatus.DONE, date__range=(window_start, day)).count()
        habits_done = Task.objects.filter(user=user, status=TaskStatus.DONE, date__range=(window_start, day)).exclude(habit__isnull=True).count()
        notes = user.day_notes.filter(date__range=(window_start, day)).count()
        if tasks_done == habits_done == notes == 0:
            continue
        copy = _copy("digest", pref.lang, t=tasks_done, h=habits_done, j=notes)
        email_body = (
            f"{copy['title']}\n\n"
            f"{_digest_line(pref.lang, 'tasks', tasks_done)}\n"
            f"{_digest_line(pref.lang, 'habits', habits_done)}\n"
            f"{_digest_line(pref.lang, 'notes', notes)}\n\n"
            f"{settings.PUBLIC_ORIGIN}{reverse('core:stats')}"
        )
        if notify_and_email(
            user, NotificationKind.DIGEST, copy, url=reverse("core:stats"),
            email_body=email_body, dedupe_key=f"digest:{window_start.isoformat()}",
        ):
            queued += 1
    return queued


_DIGEST_LINES = {
    "fa": {"tasks": "{} تسک انجام شد", "habits": "{} عادت انجام شد", "notes": "{} یادداشت نوشته شد"},
    "en": {"tasks": "{} tasks completed", "habits": "{} habits completed", "notes": "{} journal notes written"},
}


def _digest_line(lang, key, n):
    table = _DIGEST_LINES.get(lang, _DIGEST_LINES["fa"])
    return table[key].format(n)


def send_outbox(limit=OUTBOX_BATCH, now=None):
    """Drain due emails: send through the configured backend, retry failures with backoff.

    Returns (sent, failed_now, left_for_retry). Concurrent senders are safe: each row is
    claimed by an atomic QUEUED→SENDING update before any attempt is made.
    """
    now = now or timezone.now()
    sent = failed_now = retried = 0
    due = EmailOutbox.objects.filter(status=OutboxStatus.QUEUED, next_attempt_at__lte=now).order_by("next_attempt_at")[:limit]
    with get_connection(fail_silently=False) as connection:
        for item in due:
            claimed = EmailOutbox.objects.filter(pk=item.pk, status=OutboxStatus.QUEUED).update(status=OutboxStatus.SENDING)
            if not claimed:
                continue  # another worker got it
            try:
                message = EmailMessage(
                    subject=item.subject, body=item.text_body,
                    from_email=settings.DEFAULT_FROM_EMAIL, to=[item.to_email],
                )
                connection.send_messages([message])
            except Exception as exc:  # noqa: BLE001 - any backend failure becomes a retry row
                attempts = item.attempts + 1
                error = str(exc)[:500]
                if attempts >= item.max_attempts:
                    item.status, item.last_error = OutboxStatus.FAILED, error
                    failed_now += 1
                    logger.warning("outbox %s permanently failed: %s", item.pk, error)
                else:
                    backoff = min(REMINDER_BACKOFF_SECONDS * 2 ** (attempts - 1), BACKOFF_CAP_SECONDS)
                    item.status = OutboxStatus.QUEUED
                    item.next_attempt_at = now + dt.timedelta(seconds=backoff)
                    item.last_error = error
                    retried += 1
                    logger.info("outbox %s attempt %s failed, retrying: %s", item.pk, attempts, error)
                item.attempts = attempts
                item.save(update_fields=["status", "attempts", "next_attempt_at", "last_error"])
            else:
                EmailOutbox.objects.filter(pk=item.pk).update(
                    status=OutboxStatus.SENT, sent_at=now, last_error="",
                )
                sent += 1
    return sent, failed_now, retried
