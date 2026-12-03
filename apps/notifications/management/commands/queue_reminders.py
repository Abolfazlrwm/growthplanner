"""Queue today's task reminders: one notification per user who has open tasks today."""
from django.core.management.base import BaseCommand

from apps.notifications.services import queue_daily_reminders


class Command(BaseCommand):
    help = "Queue today's reminders (one per user with open tasks); safe to run repeatedly."

    def handle(self, *args, **options):
        queued = queue_daily_reminders()
        self.stdout.write(self.style.SUCCESS(f"queued={queued}"))
