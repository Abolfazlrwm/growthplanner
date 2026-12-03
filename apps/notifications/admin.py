"""Admin for notifications: read the flow, and requeue stuck email rows."""
from django.contrib import admin
from django.utils import timezone

from .models import EmailOutbox, Notification, NotificationPreference, OutboxStatus


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "kind", "title", "is_read", "created_at")
    list_filter = ("kind", "is_read")
    search_fields = ("title", "body", "user__username")
    readonly_fields = ("created_at",)


@admin.register(EmailOutbox)
class EmailOutboxAdmin(admin.ModelAdmin):
    list_display = ("id", "to_email", "subject", "status", "attempts", "next_attempt_at", "sent_at")
    list_filter = ("status",)
    search_fields = ("to_email", "subject")
    readonly_fields = ("created_at", "sent_at")
    actions = ("requeue_failed",)

    @admin.action(description="بازگشت به صف برای تلاش مجدد")
    def requeue_failed(self, request, queryset):
        queryset.filter(status=OutboxStatus.FAILED).update(
            status=OutboxStatus.QUEUED, next_attempt_at=timezone.now(), last_error="",
        )


@admin.register(NotificationPreference)
class NotificationPreferenceAdmin(admin.ModelAdmin):
    list_display = ("user", "email_enabled", "weekly_digest", "lang", "updated_at")
    list_filter = ("email_enabled", "weekly_digest", "lang")
