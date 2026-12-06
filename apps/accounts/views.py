"""Registration, account settings, data export, and account deletion.

(login/logout/password reset/password change use Django's built-in views, wired up in urls.py)
"""
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.forms import PasswordResetForm
from django.contrib.auth.views import PasswordResetView
from django.core.serializers.json import DjangoJSONEncoder
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, TemplateView
from django.conf import settings
from django.views.decorators.http import require_POST

from apps.goals.models import Goal
from apps.notifications.models import NotificationPreference
from apps.habits.models import Habit
from apps.journal.models import DayNote
from apps.tasks.models import Task

from . import email_verification
from .data_import import MAX_IMPORT_BYTES, DataImportError, import_account_data, parse_upload
from .forms import AccountDeleteForm, DataImportForm, ProfileForm, RegistrationForm


class RegisterView(CreateView):
    """Create an account and log the new user in immediately."""

    form_class = RegistrationForm
    template_name = "accounts/register.html"
    success_url = reverse_lazy("core:home")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect(self.success_url)
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        if self.object.email:
            email_verification.send(self.request, self.object, getattr(self.request, "ui_lang", "fa"))
        return response


class AccountSettingsView(LoginRequiredMixin, TemplateView):
    """Profile hub: change password, export data, or delete the account."""

    template_name = "accounts/settings.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["profile_form"] = ProfileForm(instance=self.request.user)
        context["import_form"] = DataImportForm()
        context["password_reset_enabled"] = settings.PASSWORD_RESET_ENABLED
        context["email_verified"] = email_verification.is_verified(self.request.user)
        context["notification_prefs"] = NotificationPreference.get_for(self.request.user)
        return context


@login_required
@require_POST
def update_profile(request):
    lang = getattr(request, "ui_lang", "fa")
    form = ProfileForm(request.POST, instance=request.user)
    if form.is_valid():
        email_changed = "email" in form.changed_data
        user = form.save()
        messages.success(request, "Profile saved." if lang == "en" else "پروفایل ذخیره شد.")
        if email_changed:
            email_verification.reset_for_new_address(user)
            if user.email and email_verification.send(request, user, lang):
                messages.info(request, "We sent a confirmation link to your new email." if lang == "en"
                              else "پیوند تأیید به ایمیل تازه‌ات فرستاده شد.")
        return redirect("accounts:settings")
    context = {
        "profile_form": form,
        "import_form": DataImportForm(),
        "password_reset_enabled": settings.PASSWORD_RESET_ENABLED,
        "email_verified": email_verification.is_verified(request.user),
        "notification_prefs": NotificationPreference.get_for(request.user),
    }
    return render(request, "accounts/settings.html", context, status=400)


def verify_email(request, token):
    """Confirmation link from the verification email."""
    lang = getattr(request, "ui_lang", "fa")
    user = email_verification.confirm(token)
    if user is None:
        messages.error(request, "This confirmation link is invalid or has expired." if lang == "en"
                       else "این پیوند تأیید نامعتبر است یا منقضی شده.")
    else:
        messages.success(request, "Your email is confirmed." if lang == "en" else "ایمیلت تأیید شد.")
    return redirect("accounts:settings" if request.user.is_authenticated else "accounts:login")


@login_required
@require_POST
def resend_verification(request):
    lang = getattr(request, "ui_lang", "fa")
    if email_verification.is_verified(request.user) or not request.user.email:
        return redirect("accounts:settings")
    if email_verification.send(request, request.user, lang):
        messages.success(request, "A new confirmation link is on its way." if lang == "en" else "پیوند تأیید تازه فرستاده شد.")
    else:
        messages.error(request, "Please wait a minute before asking again, or check the email settings." if lang == "en"
                       else "یک دقیقه صبر کن و دوباره امتحان کن، یا تنظیمات ایمیل را بررسی کن.")
    return redirect("accounts:settings")


@login_required
def export_data(request):
    """Download everything the user has entered, as one JSON file (goals/tasks/habits/notes)."""
    user = request.user
    from apps.tasks.models import FocusSession, Tag, SubTask
    from apps.goals.models import Milestone
    from apps.assistant.models import AssistantConversation, AssistantMessage, AssistantDraft
    data = {
        "schema_version": "2.0",
        "username": user.get_username(),
        "profile": {"first_name": user.first_name, "last_name": user.last_name, "email": user.email, "date_joined": user.date_joined},
        "exported_at": timezone.now(),
        "goals": list(
            Goal.objects.filter(user=user).values(
                "id", "title", "description", "deadline", "status", "created_at"
            )
        ),
        "tasks": list(
            Task.objects.filter(user=user).values(
                "id", "title", "date", "start_time", "end_time", "status", "priority", "fail_reason", "goal_id", "habit_id", "goal__title", "created_at"
            )
        ),
        "habits": list(
            Habit.objects.filter(user=user).values(
                "id", "title", "weekdays", "starts_on", "start_time", "end_time", "priority", "active", "goal_id", "goal__title"
            )
        ),
        "notes": list(DayNote.objects.filter(user=user).values("date", "text", "mood")),
        "focus_sessions": list(FocusSession.objects.filter(user=user).values("id", "task_id", "date", "minutes", "created_at")),
        "tags": list(Tag.objects.filter(user=user).values("id", "name")),
        "task_tags": list(Task.tags.through.objects.filter(task__user=user).values("task_id", "tag_id")),
        "habit_tags": list(Habit.tags.through.objects.filter(habit__user=user).values("habit_id", "tag_id")),
        "subtasks": list(SubTask.objects.filter(task__user=user).values()),
        "milestones": list(Milestone.objects.filter(goal__user=user).values()),
        "assistant_conversations": list(AssistantConversation.objects.filter(user=user).values("id", "created_at", "updated_at")),
        "assistant_messages": list(AssistantMessage.objects.filter(conversation__user=user).values("id", "conversation_id", "role", "content", "created_at")),
        "assistant_drafts": list(AssistantDraft.objects.filter(user=user).values("id", "conversation_id", "payload", "accepted_at", "created_task_id", "created_at")),
    }
    response = JsonResponse(data, encoder=DjangoJSONEncoder, json_dumps_params={"ensure_ascii": False, "indent": 2})
    response["Content-Disposition"] = 'attachment; filename="growthplanner-data-v2.json"'
    response["Cache-Control"] = "private, no-store"
    return response


IMPORT_LABELS = {
    "fa": {"goals": "هدف", "milestones": "نقطهٔ عطف", "habits": "عادت", "tags": "برچسب", "tasks": "تسک",
           "subtasks": "ریزکار", "focus_sessions": "جلسهٔ تمرکز", "notes": "یادداشت"},
    "en": {"goals": "goals", "milestones": "milestones", "habits": "habits", "tags": "tags", "tasks": "tasks",
           "subtasks": "subtasks", "focus_sessions": "focus sessions", "notes": "notes"},
}


def _import_summary(result, lang):
    labels = IMPORT_LABELS["en" if lang == "en" else "fa"]
    parts = [f"{count} {labels[key]}" for key, count in result.created.items() if count and key in labels]
    joiner = ", " if lang == "en" else "، "
    created = joiner.join(parts) or ("nothing new" if lang == "en" else "رکورد تازه‌ای نبود")
    kept = result.skipped.get("notes", 0)
    if lang == "en":
        text = f"Import finished: {created}."
        return text + (f" {kept} existing day notes were kept." if kept else "")
    text = f"ورود انجام شد: {created}."
    return text + (f" {kept} یادداشت روزهایی که قبلاً نوشته بودی دست‌نخورده ماند." if kept else "")


@login_required
@require_POST
def import_data(request):
    """Merge an uploaded JSON export into this account (additive, all-or-nothing)."""
    lang = getattr(request, "ui_lang", "fa")
    form = DataImportForm(request.POST, request.FILES)
    if not form.is_valid():
        messages.error(request, "Choose an export file and confirm the import." if lang == "en"
                       else "یک فایل خروجی انتخاب کن و ورود را تأیید کن.")
        return redirect("accounts:settings")
    upload = form.cleaned_data["file"]
    try:
        if upload.size > MAX_IMPORT_BYTES:
            raise DataImportError("حجم فایل بیش از ۵ مگابایت است.", "The file is larger than 5 MB.")
        payload, digest = parse_upload(upload.read())
        result = import_account_data(request.user, payload, digest)
    except DataImportError as exc:
        prefix = "Import failed; nothing was changed." if lang == "en" else "ورود انجام نشد و چیزی تغییر نکرد."
        messages.error(request, f"{prefix} {exc.message(lang)}")
        return redirect("accounts:settings")
    messages.success(request, _import_summary(result, lang))
    return redirect("accounts:settings")


@login_required
def delete_account(request):
    """Confirm-then-delete the account and everything owned by it (cascades via FKs).

    The password is requested again so a hijacked session alone cannot destroy the data.
    """
    form = AccountDeleteForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        user = request.user
        logout(request)
        user.delete()
        messages.success(request, "حساب کاربری‌ات با موفقیت حذف شد.")
        return redirect("accounts:login")
    return render(
        request, "accounts/confirm_delete_account.html",
        {"form": form},
        status=400 if request.method == "POST" else 200,
    )


class VerifiedEmailPasswordResetForm(PasswordResetForm):
    """Reset links only go to addresses the account owner has confirmed."""

    def get_users(self, email):
        return (user for user in super().get_users(email) if email_verification.is_verified(user))


class ManagedPasswordResetView(PasswordResetView):
    """Do not pretend that production console output is delivered email."""

    form_class = VerifiedEmailPasswordResetForm
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['password_reset_disabled'] = not settings.PASSWORD_RESET_ENABLED
        return context

    def post(self, request, *args, **kwargs):
        if not settings.PASSWORD_RESET_ENABLED:
            return self.render_to_response(self.get_context_data(), status=503)
        return super().post(request, *args, **kwargs)
