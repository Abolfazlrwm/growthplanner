"""Models for the accounts app."""
from django.conf import settings
from django.db import models


class DataImport(models.Model):
    """One applied JSON restore, kept so the same file cannot be imported twice.

    Importing is additive (new rows, nothing overwritten), so re-applying the same
    export would duplicate every goal and task; the file digest blocks that.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="data_imports",
        verbose_name="کاربر",
    )
    sha256 = models.CharField("اثر انگشت فایل", max_length=64)
    summary = models.JSONField("خلاصه", default=dict)
    created_at = models.DateTimeField("زمان ورود", auto_now_add=True)

    class Meta:
        verbose_name = "ورود داده"
        verbose_name_plural = "ورودهای داده"
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["user", "sha256"], name="accounts_unique_import_per_file"),
        ]

    def __str__(self):
        return f"Import {self.sha256[:12]} for user {self.user_id}"


class EmailVerification(models.Model):
    """Proof that the account owner controls an address.

    Verification is tied to the exact address: changing the profile email makes the
    account unverified again until the new address is confirmed.
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="email_verification",
        verbose_name="کاربر",
    )
    email = models.EmailField("ایمیل")
    verified_at = models.DateTimeField("زمان تأیید", null=True, blank=True)

    class Meta:
        verbose_name = "تأیید ایمیل"
        verbose_name_plural = "تأییدهای ایمیل"

    def __str__(self):
        return f"Email verification for user {self.user_id}"
