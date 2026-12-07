"""The public privacy page."""
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.core.privacy import SECTIONS

User = get_user_model()


class PrivacyPageTests(TestCase):
    def test_public_and_indexable(self):
        response = self.client.get(reverse("core:privacy"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'content="index,follow"')
        for section in SECTIONS:
            self.assertContains(response, section["title"][0])

    def test_english(self):
        self.client.cookies["lang"] = "en"
        response = self.client.get(reverse("core:privacy"))
        for section in SECTIONS:
            self.assertContains(response, section["title"][1])

    def test_every_statement_exists_in_both_languages(self):
        for section in SECTIONS:
            for fa, en in (section["title"], *section["items"]):
                self.assertTrue(fa.strip() and en.strip())

    @override_settings(PRIVACY_CONTACT_EMAIL="privacy@example.com")
    def test_contact_email_when_configured(self):
        self.assertContains(self.client.get(reverse("core:privacy")), "mailto:privacy@example.com")

    def test_linked_from_landing_register_robots_and_sitemap(self):
        url = reverse("core:privacy")
        self.assertContains(self.client.get("/"), f'href="{url}"')
        self.assertContains(self.client.get(reverse("accounts:register")), f'href="{url}"')
        self.assertContains(self.client.get("/robots.txt"), "Allow: /privacy/")
        with self.settings(PUBLIC_ORIGIN="https://planner.example"):
            self.assertContains(self.client.get("/sitemap.xml"), "https://planner.example/privacy/")

