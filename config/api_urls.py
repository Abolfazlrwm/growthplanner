"""API router (foundation for the future mobile app)."""
from django.urls import path
from rest_framework.routers import DefaultRouter
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from apps.accounts.tokens import ObtainExpiringTokenView, RevokeTokenView
from apps.goals.api.views import GoalViewSet
from apps.habits.api.views import HabitViewSet
from apps.journal.api.views import DayNoteViewSet
from apps.tasks.api.views import TaskViewSet

router = DefaultRouter()
router.register("goals", GoalViewSet, basename="goal")
router.register("tasks", TaskViewSet, basename="task")
router.register("habits", HabitViewSet, basename="habit")
router.register("notes", DayNoteViewSet, basename="daynote")

urlpatterns = [
    # POST {"username": ..., "password": ...} -> {"token": "...", "expires_at": ...}; send
    # it back as `Authorization: Token <token>`. Tokens expire after API_TOKEN_TTL_DAYS.
    path("token/", ObtainExpiringTokenView.as_view(), name="api_token"),
    # POST with the token -> 204; the token stops working everywhere.
    path("token/revoke/", RevokeTokenView.as_view(), name="api_token_revoke"),
    path("schema/", SpectacularAPIView.as_view(), name="api_schema"),
    path("docs/", SpectacularSwaggerView.as_view(url_name="api_schema"), name="api_docs"),
] + router.urls
