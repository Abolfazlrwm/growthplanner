"""Account signal handlers."""


def revoke_tokens_when_password_changes(sender, instance, raw=False, update_fields=None, **kwargs):
    """pre_save hook: a new password hash invalidates every API token of that user.

    Covers the password-change and reset views, the admin and `changepassword`,
    because all of them persist the new hash through User.save().
    """
    if raw or instance.pk is None:
        return
    if update_fields is not None and "password" not in update_fields:
        return  # e.g. update_last_login on every sign-in: no extra query
    previous = sender.objects.filter(pk=instance.pk).values_list("password", flat=True).first()
    if previous is not None and previous != instance.password:
        from rest_framework.authtoken.models import Token

        Token.objects.filter(user_id=instance.pk).delete()
