from django.urls import path

from . import views, discovery

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("robots.txt", discovery.robots, name="robots"),
    path("sitemap.xml", discovery.sitemap, name="sitemap"),
    path("review/", views.review, name="review"),
    path("stats/", views.stats, name="stats"),
    path("cmdk/", views.cmdk_search, name="cmdk_search"),
    path("lang/<str:code>/", views.set_language, name="set_language"),
    path("focus/", views.focus, name="focus"),
    path("focus/log/", views.focus_log, name="focus_log"),
    path("privacy/", views.privacy, name="privacy"),
    path("healthz/", views.healthz, name="healthz"),
    path("jobs/run/", views.run_scheduled_jobs, name="run_scheduled_jobs"),
    path("offline/", views.offline_page, name="offline"),
    path("sw.js", views.service_worker, name="service_worker"),
]
