"""Notification center views: list, open (mark read + redirect), read-all and an unread-count API."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Notification, NotificationPreference

PAGE_SIZE = 30


@login_required
def notifications_list(request):
    page = Paginator(
        Notification.objects.filter(user=request.user), PAGE_SIZE
    ).get_page(request.GET.get("page"))
    unread = Notification.objects.filter(user=request.user, is_read=False).count()
    return render(request, "notifications/list.html", {"page": page, "unread": unread})


@login_required
def notification_go(request, pk):
    """Mark one notification read and follow its internal link (no JS needed)."""
    notification = get_object_or_404(Notification, pk=pk, user=request.user)
    notification.mark_read()
    # Only internal relative paths; "//" would be a protocol-relative external redirect.
    if notification.url.startswith("/") and not notification.url.startswith("//"):
        return redirect(notification.url)
    return redirect("notifications:list")


@login_required
@require_POST
def notification_read_all(request):
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True, read_at=timezone.now())
    return redirect("notifications:list")


@login_required
def notification_unread_count(request):
    unread = Notification.objects.filter(user=request.user, is_read=False).count()
    return JsonResponse({"unread": unread})


@login_required
@require_POST
def update_preferences(request):
    """Settings switches: notification email on/off and the weekly digest opt-in."""
    pref = NotificationPreference.get_for(request.user)
    pref.email_enabled = request.POST.get("email_enabled") == "on"
    pref.weekly_digest = request.POST.get("weekly_digest") == "on"
    pref.save(update_fields=["email_enabled", "weekly_digest", "updated_at"])
    lang = getattr(request, "ui_lang", "fa")
    messages.success(request, "Email preferences saved." if lang == "en" else "تنظیمات ایمیل ذخیره شد.")
    return redirect(reverse("accounts:settings") + "#email-prefs")
