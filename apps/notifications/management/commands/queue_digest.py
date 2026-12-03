"""Queue weekly activity digests for users who opted in (run once a week)."""
from django.core.management.base import BaseCommand

from apps.notifications.services import queue_weekly_digest


class Command(BaseCommand):
    help = "Queue the weekly digest for opted-in users; skips users with no activity."

    def handle(self, *args, **options):
        queued = queue_weekly_digest()
        self.stdout.write(self.style.SUCCESS(f"queued={queued}"))
