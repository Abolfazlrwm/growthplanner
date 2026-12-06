from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.accounts"
    verbose_name = "حساب‌ها"

    def ready(self):
        from django.contrib.auth import get_user_model
        from django.db.models.signals import pre_save

        from .signals import revoke_tokens_when_password_changes

        pre_save.connect(
            revoke_tokens_when_password_changes,
            sender=get_user_model(),
            dispatch_uid="accounts.revoke_tokens_when_password_changes",
        )
