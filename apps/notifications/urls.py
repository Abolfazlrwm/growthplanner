from django.urls import path

from . import views

app_name = "notifications"

urlpatterns = [
    path("", views.notifications_list, name="list"),
    path("go/<int:pk>/", views.notification_go, name="go"),
    path("read-all/", views.notification_read_all, name="read_all"),
    path("unread-count/", views.notification_unread_count, name="unread_count"),
    path("preferences/", views.update_preferences, name="preferences"),
]
