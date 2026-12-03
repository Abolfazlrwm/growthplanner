"""Verify the email settings by sending one test message through the configured backend."""
from django.conf import settings
from django.core.mail import EmailMessage, get_connection
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Verify email settings: open a connection and send a test message."

    def add_arguments(self, parser):
        parser.add_argument("--to", default=None, help="Recipient address; defaults to DEFAULT_FROM_EMAIL.")

    def handle(self, *args, **options):
        to = options["to"] or settings.DEFAULT_FROM_EMAIL
        if not settings.EMAIL_HOST:
            self.stdout.write(
                self.style.WARNING("EMAIL_HOST is empty; the console backend just prints the message.")
            )
        try:
            with get_connection(fail_silently=False) as connection:
                connection.send_messages([
                    EmailMessage(
                        subject="GrowthPlanner test email",
                        body="Email settings work.",
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        to=[to],
                    )
                ])
        except Exception as exc:  # noqa: BLE001 - surface any backend failure to the operator
            raise CommandError(f"email check failed: {exc}") from exc
        self.stdout.write(self.style.SUCCESS(f"test email sent to {to}"))
