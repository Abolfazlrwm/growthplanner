"""DRF serializers for the tasks API."""
from rest_framework import serializers

from apps.core.api import request_user, scope_related_queryset
from apps.goals.models import Goal

from .models import SubTask, Tag, Task


class TagSerializer(serializers.ModelSerializer):
    """Tags are returned with their owner; task writes use ``tag_ids`` below."""

    class Meta:
        model = Tag
        fields = ["id", "name", "user"]
        read_only_fields = ["id", "user"]


class SubTaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubTask
        fields = ["id", "title", "is_completed", "position", "user", "task", "created_at"]
        read_only_fields = ["id", "user", "task", "created_at"]


class TaskSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    tag_ids = serializers.PrimaryKeyRelatedField(
        queryset=Tag.objects.none(), many=True, source="tags", write_only=True, required=False
    )
    subtasks = SubTaskSerializer(many=True, read_only=True)

    class Meta:
        model = Task
        fields = [
            "id", "user", "title", "goal", "habit", "date", "start_time", "end_time",
            "status", "priority", "fail_reason", "tags", "tag_ids", "subtasks", "created_at",
        ]
        # habit is read-only: habit occurrences are generated server-side by the
        # sync service, and the mobile app uses the id to map tasks to habits.
        read_only_fields = ["id", "user", "habit", "created_at"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Choices only ever include the caller's own goals and tags. This also keeps
        # schema generation (anonymous request) from querying with AnonymousUser.
        user = request_user(self)
        scope_related_queryset(self.fields["goal"], Goal.objects.all(), user)
        scope_related_queryset(self.fields["tag_ids"], Tag.objects.all(), user)

    def validate(self, attrs):
        """Validate the merged time range so PATCH cannot hit the DB check constraint."""
        instance = self.instance
        if instance is not None and instance.habit_id and "date" in attrs and attrs["date"] != instance.date:
            # Same rule as the web UI: an occurrence belongs to its scheduled day. Moving
            # it would let the habit sync generate a duplicate for the original day.
            raise serializers.ValidationError(
                {"date": "رخداد عادت را نمی‌شود جابه‌جا کرد؛ زمان‌بندی عادت را عوض کنید."}
            )
        start = attrs.get("start_time", instance.start_time if instance else None)
        end = attrs.get("end_time", instance.end_time if instance else None)
        if end is not None and start is None:
            raise serializers.ValidationError({"start_time": "برای ساعت پایان، ساعت شروع هم لازم است."})
        if start is not None and end is not None and end <= start:
            raise serializers.ValidationError({"end_time": "ساعت پایان باید بعد از ساعت شروع باشد."})
        return attrs
