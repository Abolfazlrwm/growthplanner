"""Drain the email outbox: send queued mail, retry failures with backoff (cron entry)."""
from django.core.management.base import BaseCommand

from apps.notifications.services import send_outbox


class Command(BaseCommand):
    help = "Send all due emails in the outbox, retrying failed ones with backoff."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=50, help="Maximum emails to process in one run.")

    def handle(self, *args, **options):
        sent, failed, retried = send_outbox(limit=options["limit"])
        self.stdout.write(self.style.SUCCESS(f"sent={sent} failed={failed} retrying={retried}"))
