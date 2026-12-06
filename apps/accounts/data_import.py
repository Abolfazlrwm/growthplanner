"""Restore a GrowthPlanner JSON export (schema 2.x) into the signed-in account.

The import is additive and all-or-nothing:
- every row is created fresh for the current user, with ids remapped, so files
  from another account or another server are safe to load;
- nothing that already exists is changed or deleted; tags merge by name and a
  day that already has a journal note keeps it;
- one transaction: any invalid row rolls back the whole import;
- the SHA-256 of the file is recorded, so the same file cannot be applied twice.

Assistant conversations are not restored: they are a provider transcript, and
their drafts reference tasks that the import recreates under new ids.
"""
import datetime as dt
import hashlib
import json
from dataclasses import dataclass, field

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from apps.goals.models import Goal, Milestone
from apps.habits.models import Habit
from apps.journal.models import DayNote
from apps.tasks.models import FocusSession, SubTask, Tag, Task

from .models import DataImport

MAX_IMPORT_BYTES = 5 * 1024 * 1024
SUPPORTED_MAJOR_VERSION = "2"
# Generous ceilings for one personal account; they bound transaction size and time.
ROW_LIMITS = {
    "goals": 2_000, "milestones": 10_000, "habits": 1_000, "tags": 2_000, "tasks": 30_000,
    "subtasks": 30_000, "focus_sessions": 30_000, "notes": 10_000,
    "task_tags": 60_000, "habit_tags": 10_000,
}


class DataImportError(Exception):
    """A user-facing reason the file was rejected; nothing was written."""

    def __init__(self, fa: str, en: str):
        super().__init__(en)
        self.fa, self.en = fa, en

    def message(self, lang: str) -> str:
        return self.en if lang == "en" else self.fa


@dataclass
class ImportResult:
    created: dict = field(default_factory=dict)
    skipped: dict = field(default_factory=dict)

    def as_dict(self):
        return {"created": self.created, "skipped": self.skipped}


def _rows(payload, key):
    rows = payload.get(key, [])
    if rows is None:
        return []
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise DataImportError(f"بخش «{key}» باید فهرستی از رکوردها باشد.", f"Section “{key}” must be a list of records.")
    if len(rows) > ROW_LIMITS.get(key, 0):
        raise DataImportError(
            f"تعداد رکوردهای «{key}» بیش از حد مجاز ({ROW_LIMITS[key]:,}) است.",
            f"Too many “{key}” records (limit {ROW_LIMITS[key]:,}).",
        )
    return rows


def _date(value, *, required=False):
    if value in (None, ""):
        if required:
            raise ValueError("missing date")
        return None
    if not isinstance(value, str):
        raise ValueError("date must be a string")
    return dt.date.fromisoformat(value[:10])


def _time(value):
    if value in (None, ""):
        return None
    if not isinstance(value, str):
        raise ValueError("time must be a string")
    return dt.time.fromisoformat(value)


def _text(value, default=""):
    if value is None:
        return default
    if not isinstance(value, str):
        raise ValueError("text must be a string")
    return value


def _bool(value, default=False):
    if value is None:
        return default
    if not isinstance(value, bool):
        raise ValueError("flag must be true or false")
    return value


def _int_or_none(value):
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _validated(instance, section, index):
    """Run model field validation (lengths, choices, date bounds, ownership checks)."""
    try:
        instance.full_clean(validate_unique=False, validate_constraints=False)
    except ValidationError as exc:
        fields = ", ".join(sorted(exc.message_dict)) if hasattr(exc, "message_dict") else ""
        raise DataImportError(
            f"رکورد {index + 1} در «{section}» نامعتبر است ({fields}).",
            f"Record {index + 1} in “{section}” is invalid ({fields}).",
        ) from exc
    return instance


def _check_time_range(start, end, section, index):
    if end is not None and (start is None or end <= start):
        raise DataImportError(
            f"رکورد {index + 1} در «{section}»: ساعت پایان باید بعد از ساعت شروع باشد.",
            f"Record {index + 1} in “{section}”: the end time must be after the start time.",
        )


def parse_upload(raw: bytes):
    """Decode an uploaded export; returns (payload dict, sha256 hex)."""
    if len(raw) > MAX_IMPORT_BYTES:
        raise DataImportError("حجم فایل بیش از ۵ مگابایت است.", "The file is larger than 5 MB.")
    try:
        payload = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise DataImportError("فایل JSON معتبر نیست.", "The file is not valid JSON.") from exc
    if not isinstance(payload, dict):
        raise DataImportError("ساختار فایل خروجی GrowthPlanner نیست.", "This is not a GrowthPlanner export.")
    version = payload.get("schema_version")
    if not isinstance(version, str) or version.split(".")[0] != SUPPORTED_MAJOR_VERSION:
        raise DataImportError(
            "نسخهٔ این فایل پشتیبانی نمی‌شود؛ فقط خروجی نسخهٔ ۲ قابل ورود است.",
            "Unsupported export version; only version 2 exports can be imported.",
        )
    return payload, hashlib.sha256(raw).hexdigest()


def import_account_data(user, payload, sha256) -> ImportResult:
    """Apply a parsed export to `user`; raises DataImportError and writes nothing on failure."""
    sections = {key: _rows(payload, key) for key in ROW_LIMITS}
    try:
        with transaction.atomic():
            # Claimed first, so a concurrent upload of the same file loses immediately.
            record = DataImport.objects.create(user=user, sha256=sha256)
            result = _apply(user, sections)
            record.summary = result.as_dict()
            record.save(update_fields=["summary"])
    except IntegrityError as exc:
        if DataImport.objects.filter(user=user, sha256=sha256).exists():
            raise DataImportError(
                "این فایل قبلاً وارد شده است؛ ورود دوباره رکوردها را تکراری می‌کرد.",
                "This file was already imported; importing it again would duplicate every record.",
            ) from exc
        raise DataImportError(
            "داده‌های فایل با قواعد برنامه سازگار نیستند؛ چیزی وارد نشد.",
            "The file breaks the planner's data rules; nothing was imported.",
        ) from exc
    return result


def _apply(user, sections) -> ImportResult:
    result = ImportResult()

    def created(key, count=1):
        result.created[key] = result.created.get(key, 0) + count

    def skipped(key, count=1):
        result.skipped[key] = result.skipped.get(key, 0) + count

    try:
        # Tags merge by normalised name with the account's existing labels.
        tag_map = {}
        for index, row in enumerate(sections["tags"]):
            name = " ".join(_text(row.get("name")).split())
            if not Tag.normalize(name):
                skipped("tags")
                continue
            tag = Tag(user=user, name=name)
            tag.normalized_name = Tag.normalize(name)
            _validated(tag, "tags", index)
            tag, was_created = Tag.objects.get_or_create(
                user=user, normalized_name=tag.normalized_name, defaults={"name": name},
            )
            if was_created:
                created("tags")
            if _int_or_none(row.get("id")) is not None:
                tag_map[row["id"]] = tag

        goal_map = {}
        for index, row in enumerate(sections["goals"]):
            goal = Goal(
                user=user, title=_text(row.get("title")), description=_text(row.get("description")),
                deadline=_date(row.get("deadline"), required=True), status=_text(row.get("status"), "active"),
            )
            _validated(goal, "goals", index).save()
            created("goals")
            if _int_or_none(row.get("id")) is not None:
                goal_map[row["id"]] = goal

        milestones = []
        for index, row in enumerate(sections["milestones"]):
            goal = goal_map.get(row.get("goal_id"))
            if goal is None:
                skipped("milestones")  # its goal is not in the file (CASCADE semantics)
                continue
            completed_at = row.get("completed_at")
            milestone = Milestone(
                user=user, goal=goal, title=_text(row.get("title")), due_date=_date(row.get("due_date")),
                is_completed=_bool(row.get("is_completed")),
                position=_int_or_none(row.get("position")) or 0,
            )
            if milestone.is_completed and isinstance(completed_at, str):
                milestone.completed_at = dt.datetime.fromisoformat(completed_at)
            milestones.append(_validated(milestone, "milestones", index))
        Milestone.objects.bulk_create(milestones)
        created("milestones", len(milestones))

        habit_map = {}
        for index, row in enumerate(sections["habits"]):
            start, end = _time(row.get("start_time")), _time(row.get("end_time"))
            habit = Habit(
                user=user, title=_text(row.get("title")), weekdays=_text(row.get("weekdays")),
                starts_on=_date(row.get("starts_on")), start_time=start, end_time=end,
                priority=_text(row.get("priority"), "medium"), active=_bool(row.get("active"), True),
                goal=goal_map.get(row.get("goal_id")),
            )
            _validated(habit, "habits", index).save()
            created("habits")
            if _int_or_none(row.get("id")) is not None:
                habit_map[row["id"]] = habit

        habit_tag_rows = []
        for row in sections["habit_tags"]:
            habit, tag = habit_map.get(row.get("habit_id")), tag_map.get(row.get("tag_id"))
            if habit is None or tag is None:
                skipped("habit_tags")
                continue
            habit_tag_rows.append(Habit.tags.through(habit_id=habit.pk, tag_id=tag.pk))
        Habit.tags.through.objects.bulk_create(habit_tag_rows, ignore_conflicts=True)

        task_map = {}
        for index, row in enumerate(sections["tasks"]):
            start, end = _time(row.get("start_time")), _time(row.get("end_time"))
            _check_time_range(start, end, "tasks", index)
            task = Task(
                user=user, title=_text(row.get("title")), date=_date(row.get("date"), required=True),
                start_time=start, end_time=end, status=_text(row.get("status"), "todo"),
                priority=_text(row.get("priority"), "medium"), fail_reason=_text(row.get("fail_reason")),
                goal=goal_map.get(row.get("goal_id")), habit=habit_map.get(row.get("habit_id")),
            )
            _validated(task, "tasks", index).save()
            created("tasks")
            if _int_or_none(row.get("id")) is not None:
                task_map[row["id"]] = task

        task_tag_rows = []
        for row in sections["task_tags"]:
            task, tag = task_map.get(row.get("task_id")), tag_map.get(row.get("tag_id"))
            if task is None or tag is None:
                skipped("task_tags")
                continue
            task_tag_rows.append(Task.tags.through(task_id=task.pk, tag_id=tag.pk))
        Task.tags.through.objects.bulk_create(task_tag_rows, ignore_conflicts=True)

        subtasks = []
        for index, row in enumerate(sections["subtasks"]):
            task = task_map.get(row.get("task_id"))
            if task is None:
                skipped("subtasks")
                continue
            subtask = SubTask(
                user=user, task=task, title=_text(row.get("title")),
                is_completed=_bool(row.get("is_completed")), position=_int_or_none(row.get("position")) or 0,
            )
            subtasks.append(_validated(subtask, "subtasks", index))
        SubTask.objects.bulk_create(subtasks)
        created("subtasks", len(subtasks))

        sessions = []
        for index, row in enumerate(sections["focus_sessions"]):
            session = FocusSession(
                user=user, task=task_map.get(row.get("task_id")), date=_date(row.get("date"), required=True),
                minutes=_int_or_none(row.get("minutes")),
            )
            sessions.append(_validated(session, "focus_sessions", index))
        FocusSession.objects.bulk_create(sessions)
        created("focus_sessions", len(sessions))

        existing_note_dates = set(DayNote.objects.filter(user=user).values_list("date", flat=True))
        notes = []
        for index, row in enumerate(sections["notes"]):
            note = DayNote(
                user=user, date=_date(row.get("date"), required=True), text=_text(row.get("text")),
                mood=_int_or_none(row.get("mood")),
            )
            if note.date in existing_note_dates:
                skipped("notes")  # never overwrite a day the account already wrote about
                continue
            existing_note_dates.add(note.date)
            notes.append(_validated(note, "notes", index))
        DayNote.objects.bulk_create(notes)
        created("notes", len(notes))
    except (ValueError, TypeError) as exc:
        raise DataImportError(
            "یک مقدار تاریخ، ساعت یا متن در فایل قالب درستی ندارد؛ چیزی وارد نشد.",
            "A date, time or text value in the file is malformed; nothing was imported.",
        ) from exc
    return result
