"""Tests for the token-protected scheduled-jobs endpoint (/jobs/run/)."""
import os
from unittest import mock

from django.test import TestCase, override_settings
from django.urls import reverse

JOBS = ["queue_reminders", "queue_digest", "send_notifications"]


@override_settings(CRON_SECRET_ALT="test-token")
class RunScheduledJobsTests(TestCase):
    def _get(self, token=""):
        headers = {"HTTP_AUTHORIZATION": f"Bearer {token}"} if token else {}
        return self.client.get(reverse("core:run_scheduled_jobs"), **headers)

    @mock.patch("apps.core.views.call_command")
    def test_requires_bearer_token(self, call_command):
        response = self._get()
        self.assertEqual(response.status_code, 401)
        call_command.assert_not_called()

    @mock.patch("apps.core.views.call_command")
    def test_wrong_token_is_rejected(self, call_command):
        response = self._get(token="nope")
        self.assertEqual(response.status_code, 401)
        call_command.assert_not_called()

    @mock.patch("apps.core.views.call_command")
    def test_alt_token_runs_all_commands(self, call_command):
        response = self._get(token="test-token")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual([entry["command"] for entry in data["ran"]], JOBS)
        self.assertTrue(all(entry["ok"] for entry in data["ran"]))
        self.assertEqual(call_command.call_count, len(JOBS))

    @mock.patch.dict(os.environ, {"CRON_SECRET": "vercel-token"})
    @mock.patch("apps.core.views.call_command")
    def test_vercel_cron_secret_is_accepted(self, call_command):
        response = self._get(token="vercel-token")
        self.assertEqual(response.status_code, 200)
        call_command.assert_called()

    @mock.patch("apps.core.views.call_command", side_effect=Exception("db down at 10.0.0.5"))
    def test_command_failure_is_reported_not_raised(self, call_command):
        with self.assertLogs("apps.core.views", level="ERROR") as logs:
            response = self._get(token="test-token")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(sum(1 for entry in data["ran"] if not entry["ok"]), len(JOBS))
        # Only the exception type is returned; the message stays in the server log.
        self.assertEqual({entry["error"] for entry in data["ran"]}, {"Exception"})
        self.assertNotIn("10.0.0.5", response.content.decode())
        self.assertEqual(len(logs.records), len(JOBS))
