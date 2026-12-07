"""Confirm that the owner of an account controls its email address.

Password reset links and notification emails only go to confirmed addresses, so a
mistyped address cannot receive a reset link for someone else's account.
"""
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import signing
from django.core.cache import cache
from django.core.mail import send_mail
from django.urls import reverse
from django.utils import timezone

from .models import EmailVerification

SALT = "growthplanner.email-verification.v1"
MAX_AGE_SECONDS = 3 * 24 * 3600
RESEND_COOLDOWN_SECONDS = 60

SUBJECT = {"fa": "تأیید ایمیل — GrowthPlanner", "en": "Confirm your email — GrowthPlanner"}
BODY = {
    "fa": "برای تأیید این نشانی به‌عنوان ایمیل حساب «{username}» در GrowthPlanner روی پیوند زیر بزن:\n\n{url}\n\n"
          "این پیوند تا سه روز معتبر است. اگر این درخواست از طرف تو نبوده، این پیام را نادیده بگیر.",
    "en": "Confirm this address as the email of the GrowthPlanner account “{username}”:\n\n{url}\n\n"
          "The link is valid for three days. If you did not ask for this, ignore this message.",
}


def _normalise(email):
    return (email or "").strip().lower()


def is_verified(user) -> bool:
    if not user.email:
        return False
    record = EmailVerification.objects.filter(user=user, verified_at__isnull=False).only("email").first()
    return record is not None and _normalise(record.email) == _normalise(user.email)


def make_token(user) -> str:
    return signing.dumps({"u": user.pk, "e": _normalise(user.email)}, salt=SALT, compress=True)


def confirm(token):
    """Mark the address in `token` verified; return the user, or None when invalid or outdated."""
    try:
        data = signing.loads(token, salt=SALT, max_age=MAX_AGE_SECONDS)
    except signing.BadSignature:
        return None
    user = get_user_model().objects.filter(pk=data.get("u"), is_active=True).first()
    if user is None or not user.email or _normalise(user.email) != data.get("e"):
        return None  # the address changed after the link was sent
    EmailVerification.objects.update_or_create(
        user=user, defaults={"email": user.email, "verified_at": timezone.now()},
    )
    return user


def verification_url(request, user) -> str:
    path = reverse("accounts:verify_email", args=[make_token(user)])
    return f"{settings.PUBLIC_ORIGIN}{path}" if settings.PUBLIC_ORIGIN else request.build_absolute_uri(path)


def send(request, user, lang="fa") -> bool:
    """Email a confirmation link; False when the cooldown is active or delivery failed."""
    if not user.email:
        return False
    cooldown_key = f"email-verification-sent:{user.pk}"
    if not cache.add(cooldown_key, 1, RESEND_COOLDOWN_SECONDS):
        return False
    lang = "en" if lang == "en" else "fa"
    body = BODY[lang].format(username=user.get_username(), url=verification_url(request, user))
    try:
        send_mail(SUBJECT[lang], body, settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=False)
    except Exception:  # noqa: BLE001 - surfaced to the user as "could not send"
        cache.delete(cooldown_key)
        return False
    return True


def reset_for_new_address(user) -> None:
    """Forget the previous confirmation after the profile email changed."""
    EmailVerification.objects.filter(user=user).exclude(email__iexact=user.email or "").update(verified_at=None)
