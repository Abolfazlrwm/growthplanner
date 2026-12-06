"""DRF viewset for Task, scoped to the authenticated user."""
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import serializers, viewsets

from apps.habits.services import sync_habits_for_date, sync_habits_for_range
from apps.tasks.models import Task, TaskStatus
from apps.tasks.serializers import TaskSerializer
from utils.jalali import parse_planner_date
from utils.params import parse_id

# The widest window for which listing materialises habit occurrences, matching the
# month grid (six weeks) that the web calendar already syncs in one pass.
HABIT_SYNC_MAX_DAYS = 62

LIST_PARAMETERS = [
    OpenApiParameter("date", OpenApiTypes.DATE, description="Tasks on exactly this day (YYYY-MM-DD)."),
    OpenApiParameter("date_from", OpenApiTypes.DATE, description="Tasks on or after this day."),
    OpenApiParameter("date_to", OpenApiTypes.DATE, description="Tasks on or before this day."),
    OpenApiParameter(
        "status", OpenApiTypes.STR,
        description="Comma-separated statuses: " + ", ".join(TaskStatus.values),
    ),
    OpenApiParameter("goal", OpenApiTypes.INT, description="Only tasks linked to this goal id."),
    OpenApiParameter("habit", OpenApiTypes.INT, description="Only occurrences of this habit id."),
    OpenApiParameter("q", OpenApiTypes.STR, description="Case-insensitive title search."),
]


def _date_param(params, name):
    raw = params.get(name)
    if raw in (None, ""):
        return None
    value = parse_planner_date(raw)
    if value is None:
        raise serializers.ValidationError({name: "تاریخ نامعتبر است (YYYY-MM-DD)."})
    return value


def _id_param(params, name):
    raw = params.get(name)
    if raw in (None, ""):
        return None
    value = parse_id(raw)
    if value is None:
        raise serializers.ValidationError({name: "شناسه نامعتبر است."})
    return value


@extend_schema_view(list=extend_schema(parameters=LIST_PARAMETERS))
class TaskViewSet(viewsets.ModelViewSet):
    """CRUD for the caller's tasks.

    Listing with a ``date`` (or a ``date_from``/``date_to`` window of at most 62 days)
    first materialises that period's habit occurrences, exactly like opening the same
    day or month in the web planner, so clients see today's habit tasks.
    """

    serializer_class = TaskSerializer
    queryset = Task.objects.none()

    def get_queryset(self):
        queryset = Task.objects.filter(user=self.request.user).select_related("goal").prefetch_related(
            "tags", "subtasks"
        )
        if self.action != "list":
            return queryset
        return self._filter(queryset, self.request.query_params)

    def _filter(self, queryset, params):
        day = _date_param(params, "date")
        start = _date_param(params, "date_from")
        end = _date_param(params, "date_to")
        if day and (start or end):
            raise serializers.ValidationError({"date": "date را با date_from/date_to ترکیب نکنید."})
        if start and end and end < start:
            raise serializers.ValidationError({"date_to": "date_to باید بعد از date_from باشد."})

        if day:
            sync_habits_for_date(self.request.user, day)
            queryset = queryset.filter(date=day)
        else:
            if start and end and (end - start).days < HABIT_SYNC_MAX_DAYS:
                sync_habits_for_range(self.request.user, start, end)
            if start:
                queryset = queryset.filter(date__gte=start)
            if end:
                queryset = queryset.filter(date__lte=end)

        raw_status = params.get("status")
        if raw_status:
            statuses = {value.strip() for value in raw_status.split(",") if value.strip()}
            unknown = statuses - set(TaskStatus.values)
            if unknown:
                raise serializers.ValidationError({"status": f"وضعیت نامعتبر: {', '.join(sorted(unknown))}"})
            queryset = queryset.filter(status__in=statuses)

        goal_id = _id_param(params, "goal")
        if goal_id:
            queryset = queryset.filter(goal_id=goal_id)
        habit_id = _id_param(params, "habit")
        if habit_id:
            queryset = queryset.filter(habit_id=habit_id)

        query = (params.get("q") or "").strip()[:200]
        if query:
            queryset = queryset.filter(title__icontains=query)
        return queryset

    def perform_create(self, serializer):
        task = serializer.save(user=self.request.user)
        self._after_save(task, previous_status=None)

    def perform_update(self, serializer):
        previous_status = serializer.instance.status
        task = serializer.save()
        self._after_save(task, previous_status)

    def _after_save(self, task, previous_status):
        """Fire the same completion hooks as the web toggle (habit streak notifications)."""
        if task.status == TaskStatus.DONE and previous_status != TaskStatus.DONE:
            from apps.notifications.services import on_task_completed

            task._ui_lang = getattr(self.request, "ui_lang", "fa")
            on_task_completed(task)

