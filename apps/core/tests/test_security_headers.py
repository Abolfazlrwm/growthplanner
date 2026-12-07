"""Content-Security-Policy, Permissions-Policy and self-hosted assets."""
import re
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

User = get_user_model()
TEMPLATES = Path(settings.BASE_DIR, "templates")
STATIC = Path(settings.BASE_DIR, "static")
NONCE = re.compile(r"'nonce-([A-Za-z0-9_-]+)'")


class ContentSecurityPolicyTests(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_user("ali", password="pass12345"))

    def policy(self, response):
        return dict(part.strip().split(" ", 1) for part in response["Content-Security-Policy"].split(";"))

    def test_pages_get_a_strict_policy(self):
        policy = self.policy(self.client.get(reverse("core:home")))
        self.assertEqual(policy["default-src"], "'self'")
        self.assertRegex(policy["script-src"], r"^'self' 'nonce-[A-Za-z0-9_-]{16,}'$")
        self.assertNotIn("unsafe-eval", policy["script-src"])
        self.assertEqual(policy["object-src"], "'none'")
        self.assertEqual(policy["frame-ancestors"], "'self'")
        self.assertEqual(policy["form-action"], "'self'")

    def test_every_inline_script_carries_the_request_nonce(self):
        self.client.cookies["lang"] = "en"  # English adds the dictionary script
        response = self.client.get(reverse("core:home"))
        nonce = NONCE.search(response["Content-Security-Policy"]).group(1)
        html = response.content.decode()
        inline = re.findall(r"<script(?![^>]*\bsrc=)(?![^>]*application/ld\+json)([^>]*)>", html, flags=re.IGNORECASE)
        self.assertTrue(inline)
        for attrs in inline:
            self.assertIn(f'nonce="{nonce}"', attrs)

    def test_nonce_changes_per_request(self):
        first = NONCE.search(self.client.get(reverse("core:home"))["Content-Security-Policy"]).group(1)
        second = NONCE.search(self.client.get(reverse("core:home"))["Content-Security-Policy"]).group(1)
        self.assertNotEqual(first, second)

    def test_admin_and_api_keep_only_frame_ancestors(self):
        for url in ("/api/tasks/", "/admin/login/"):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url)["Content-Security-Policy"], "frame-ancestors 'self'")

    def test_permissions_policy(self):
        header = self.client.get(reverse("core:home"))["Permissions-Policy"]
        for feature in ("camera=()", "microphone=()", "geolocation=()"):
            self.assertIn(feature, header)


class SelfHostedAssetsTests(SimpleTestCase):
    def test_templates_do_not_load_third_party_assets(self):
        # Scripts, styles, images and frames only; ordinary outbound links are fine.
        pattern = re.compile(r"""<(?:script|img|iframe)\b[^>]*\ssrc=["']https?://|<link\b[^>]*\shref=["']https?://""")
        offenders = [str(p.relative_to(TEMPLATES)) for p in TEMPLATES.rglob("*.html") if pattern.search(p.read_text(encoding="utf-8"))]
        self.assertEqual(offenders, [])

    def test_no_inline_event_handlers_or_hx_on(self):
        pattern = re.compile(r"\s(on[a-z]+|hx-on[:\w-]*)=")
        offenders = [str(p.relative_to(TEMPLATES)) for p in TEMPLATES.rglob("*.html") if pattern.search(p.read_text(encoding="utf-8"))]
        self.assertEqual(offenders, [])

    def test_vendored_files_exist(self):
        for name in ("vendor/htmx-2.0.4.min.js", "fonts/Vazirmatn-Variable.woff2", "fonts/Vazirmatn-OFL.txt", "css/fonts.css"):
            with self.subTest(name=name):
                self.assertGreater((STATIC / name).stat().st_size, 0)
