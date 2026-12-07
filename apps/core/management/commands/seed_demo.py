"""Create a demo account with about two months of realistic Persian planner data.

    python manage.py seed_demo                  # user "demo", random password printed
    python manage.py seed_demo --username sara --password ...   # choose credentials
    python manage.py seed_demo --replace        # rebuild an existing demo account

Refuses to run with DEBUG=False unless --force is given.
"""
import datetime as dt
import random
import secrets

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.goals.models import Goal, Milestone
from apps.habits.models import Habit
from apps.habits.services import sync_habits_for_range
from apps.journal.models import DayNote
from apps.tasks.models import FocusSession, SubTask, Tag, Task, TaskPriority, TaskStatus

HISTORY_DAYS = 56
TASK_TITLES = (
    "مرور ایمیل‌ها", "جلسهٔ هفتگی تیم", "نوشتن گزارش پروژه", "تمرین لیسنینگ", "خرید هفتگی",
    "تماس با خانواده", "بازبینی کد", "طراحی صفحهٔ ورود", "مطالعهٔ مقاله", "برنامه‌ریزی هفتهٔ بعد",
)
NOTES = (
    "صبح با تمرکز شروع شد و کارهای مهم زودتر تمام شدند.",
    "روز شلوغی بود؛ فردا کارهای کمتری برمی‌دارم.",
    "ورزش صبح حالم را بهتر کرد.",
    "جلسه‌ها طول کشیدند ولی گزارش را تمام کردم.",
)


class Command(BaseCommand):
    help = "Create a demo account filled with realistic sample data."

    def add_arguments(self, parser):
        parser.add_argument("--username", default="demo")
        parser.add_argument("--password", default=None, help="Defaults to a random password that is printed.")
        parser.add_argument("--replace", action="store_true", help="Delete and rebuild the account if it exists.")
        parser.add_argument("--force", action="store_true", help="Allow running with DEBUG=False.")
        parser.add_argument("--seed", type=int, default=7, help="Random seed, for reproducible data.")

    def handle(self, *args, username, password, replace, force, seed, **options):
        if not settings.DEBUG and not force:
            raise CommandError("seed_demo creates sample data; run it with DEBUG=True or pass --force.")
        User = get_user_model()
        existing = User.objects.filter(username=username).first()
        if existing and not replace:
            raise CommandError(f"User {username!r} already exists; pass --replace to rebuild it.")
        password = password or secrets.token_urlsafe(12)
        with transaction.atomic():
            if existing:
                existing.delete()
            user = User.objects.create_user(username, password=password, first_name="سارا")
            counts = self._populate(user, random.Random(seed))
        self.stdout.write(self.style.SUCCESS(
            f"Demo account ready: {username} / {password}  "
            f"({counts['tasks']} tasks, {counts['habits']} habits, {counts['goals']} goals)"
        ))

    def _populate(self, user, rng):
        today = timezone.localdate()
        start = today - dt.timedelta(days=HISTORY_DAYS)
        work, study, health = (Tag.objects.create(user=user, name=name) for name in ("کار", "یادگیری", "سلامت"))

        ielts = Goal.objects.create(user=user, title="آمادگی برای آزمون آیلتس", description="نمرهٔ ۷ در هر چهار مهارت",
                                    deadline=today + dt.timedelta(days=75))
        launch = Goal.objects.create(user=user, title="راه‌اندازی نسخهٔ اول اپ شخصی", deadline=today + dt.timedelta(days=40))
        running = Goal.objects.create(user=user, title="دویدن ۱۰ کیلومتر", deadline=today + dt.timedelta(days=120))
        for goal, steps in ((ielts, ("ثبت‌نام آزمون", "ده آزمون آزمایشی", "تمرین رایتینگ روزانه")),
                            (launch, ("طراحی صفحه‌ها", "نسخهٔ آزمایشی", "انتشار عمومی"))):
            for position, title in enumerate(steps):
                Milestone.objects.create(user=user, goal=goal, title=title, position=position, is_completed=position == 0,
                                         completed_at=timezone.now() if position == 0 else None,
                                         due_date=today + dt.timedelta(days=12 * (position + 1)))

        exercise = Habit.objects.create(user=user, title="ورزش صبحگاهی", goal=running, starts_on=start,
                                        start_time=dt.time(7), end_time=dt.time(7, 45))
        exercise.tags.add(health)
        words = Habit.objects.create(user=user, title="۲۰ دقیقه لغت انگلیسی", goal=ielts, weekdays="0,1,2,3,4", starts_on=start)
        words.tags.add(study)
        Habit.objects.create(user=user, title="مطالعهٔ کتاب", starts_on=start, start_time=dt.time(22), end_time=dt.time(22, 30))

        for offset in range(-HISTORY_DAYS, 8):
            day = today + dt.timedelta(days=offset)
            for slot in range(rng.randint(1, 4)):
                if offset < 0:
                    status = rng.choice((TaskStatus.DONE,) * 4 + (TaskStatus.FAILED,))
                else:
                    status = TaskStatus.TODO
                timed = slot < 3 and rng.random() < 0.7
                task = Task.objects.create(
                    user=user, title=rng.choice(TASK_TITLES), date=day, status=status,
                    priority=rng.choice((TaskPriority.LOW, TaskPriority.MEDIUM, TaskPriority.MEDIUM, TaskPriority.HIGH)),
                    goal=rng.choice((None, None, ielts, launch)),
                    start_time=dt.time(9 + 2 * slot) if timed else None,
                    end_time=dt.time(10 + 2 * slot) if timed else None,
                )
                task.tags.add(rng.choice((work, study)))

        sync_habits_for_range(user, start, today - dt.timedelta(days=1))
        for task in Task.objects.filter(user=user, habit__isnull=False, date__lt=today):
            task.status = TaskStatus.DONE if rng.random() < 0.8 else TaskStatus.FAILED
            task.save(update_fields=["status"])

        presentation = Task.objects.create(user=user, title="آماده‌کردن ارائهٔ محصول", date=today, goal=launch,
                                           priority=TaskPriority.HIGH, start_time=dt.time(11), end_time=dt.time(12, 30))
        presentation.tags.add(work)
        for position, title in enumerate(("اسلاید معرفی", "دموی زنده", "پرسش و پاسخ")):
            SubTask.objects.create(user=user, task=presentation, title=title, position=position, is_completed=position == 0)

        for offset in range(1, 21):
            FocusSession.objects.create(user=user, date=today - dt.timedelta(days=offset), minutes=rng.choice((25, 25, 50)))
        for offset in range(1, 15):
            DayNote.objects.create(user=user, date=today - dt.timedelta(days=offset), text=rng.choice(NOTES),
                                   mood=rng.randint(3, 5))
        return {
            "tasks": Task.objects.filter(user=user).count(),
            "habits": Habit.objects.filter(user=user).count(),
            "goals": Goal.objects.filter(user=user).count(),
        }
