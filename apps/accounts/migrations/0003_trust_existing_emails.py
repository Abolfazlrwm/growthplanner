"""Accounts that already had an email keep using it for resets and notifications.

Verification applies to addresses entered from now on; nothing changes for existing users.
Reversing clears the table, which is what it held before this migration.
"""
from django.conf import settings
from django.db import migrations
from django.utils import timezone


def trust_existing(apps, schema_editor):
    User = apps.get_model(*settings.AUTH_USER_MODEL.split("."))
    EmailVerification = apps.get_model("accounts", "EmailVerification")
    now = timezone.now()
    EmailVerification.objects.bulk_create(
        [
            EmailVerification(user_id=user_id, email=email, verified_at=now)
            for user_id, email in User.objects.exclude(email="").values_list("id", "email")
        ],
        ignore_conflicts=True,
    )


def forget(apps, schema_editor):
    apps.get_model("accounts", "EmailVerification").objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0002_emailverification"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [migrations.RunPython(trust_existing, forget)]
