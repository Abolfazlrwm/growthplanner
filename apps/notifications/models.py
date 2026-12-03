"""Models for the notifications app: in-app alerts, the email outbox and per-user preferences."""
from django.conf import settings
from django.db import models
from django.utils import timezone


class NotificationKind(models.TextChoices):
    REMINDER = "reminder", "یادآور"
    HABIT_STREAK = "habit_streak", "زنجیره عادت"
    MILESTONE_DONE = "milestone_done", "نقطه عطف"
    DIGEST = "digest", "خلاصه هفتگی"
    SYSTEM = "system", "سیستم"


class Notification(models.Model):
    """One in-app alert row for a user; `dedupe_key` prevents repeats of the same event."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
        verbose_name="کاربر",
    )
    kind = models.CharField("نوع", max_length=20, choices=NotificationKind, default=NotificationKind.SYSTEM)
    title = models.CharField("عنوان", max_length=200)
    body = models.CharField("متن", max_length=500, blank=True)
    url = models.CharField("پیوند", max_length=200, blank=True, help_text="مسیر داخلی؛ برای مقصد کلیک روی اعلان.")
    dedupe_key = models.CharField("کلید تکرار", max_length=120, blank=True, db_index=True)
    is_read = models.BooleanField("خوانده شده", default=False)
    read_at = models.DateTimeField("زمان خواندن", null=True, blank=True)
    created_at = models.DateTimeField("زمان ایجاد", auto_now_add=True)

    class Meta:
        verbose_name = "اعلان"
        verbose_name_plural = "اعلان‌ها"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "is_read"], name="notif_user_isread_idx"),
            models.Index(fields=["user", "kind", "dedupe_key"], name="notif_dedupe_idx"),
        ]

    def __str__(self):
        return f"{self.user_id}:{self.kind}:{self.title}"

    def mark_read(self):
        """Set the read flag once; safe to call again."""
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=["is_read", "read_at"])


class OutboxStatus(models.TextChoices):
    QUEUED = "queued", "در صف"
    SENDING = "sending", "در حال ارسال"
    SENT = "sent", "ارسال شد"
    FAILED = "failed", "ناموفق"


class EmailOutbox(models.Model):
    """A queued plain-text email; `send_outbox` drains it with retries and backoff."""

    to_email = models.EmailField("گیرنده")
    subject = models.CharField("موضوع", max_length=200)
    text_body = models.TextField("متن ایمیل")
    status = models.CharField("وضعیت", max_length=10, choices=OutboxStatus, default=OutboxStatus.QUEUED, db_index=True)
    attempts = models.PositiveSmallIntegerField("تلاش‌ها", default=0)
    max_attempts = models.PositiveSmallIntegerField("سقف تلاش", default=3)
    next_attempt_at = models.DateTimeField("زمان تلاش بعدی", default=timezone.now, db_index=True)
    last_error = models.CharField("آخرین خطا", max_length=500, blank=True)
    notification = models.ForeignKey(
        Notification,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="emails",
        verbose_name="اعلان مرتبط",
    )
    created_at = models.DateTimeField("زمان ایجاد", auto_now_add=True)
    sent_at = models.DateTimeField("زمان ارسال", null=True, blank=True)

    class Meta:
        verbose_name = "ایمیل در صف"
        verbose_name_plural = "ایمیل‌های در صف"
        ordering = ["created_at"]
        indexes = [models.Index(fields=["status", "next_attempt_at"], name="outbox_due_idx")]

    def __str__(self):
        return f"{self.to_email}:{self.subject}"


class NotificationPreference(models.Model):
    """Per-user switches: master email toggle, weekly digest opt-in and email language."""

    LANG_CHOICES = [("fa", "فارسی"), ("en", "English")]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notification_prefs",
        verbose_name="کاربر",
    )
    email_enabled = models.BooleanField("ایمیل اعلان‌ها", default=True)
    weekly_digest = models.BooleanField("خلاصه هفتگی", default=False)
    lang = models.CharField("زبان ایمیل", max_length=2, choices=LANG_CHOICES, default="fa")
    updated_at = models.DateTimeField("آخرین تغییر", auto_now=True)

    class Meta:
        verbose_name = "تنظیمات اعلان"
        verbose_name_plural = "تنظیمات اعلان"

    def __str__(self):
        return f"{self.user_id}: email={self.email_enabled}, digest={self.weekly_digest}"

    @classmethod
    def get_for(cls, user):
        """Return (creating if needed) the preference row for a user."""
        pref, _ = cls.objects.get_or_create(user=user)
        return pref
