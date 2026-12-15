# GrowthPlanner

<p align="center"><img src="assets/banner.png" alt="GrowthPlanner" width="100%"></p>

<p align="center">
<a href="https://github.com/Abolfazlrwm/growthplanner/actions"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/Abolfazlrwm/growthplanner/ci.yml?branch=main&label=CI&labelColor=1a1b26"></a>
<a href="https://github.com/Abolfazlrwm/growthplanner/releases"><img alt="Release" src="https://img.shields.io/github/v/release/Abolfazlrwm/growthplanner?labelColor=1a1b26&color=2f6d5f"></a>
<a href="https://growthplanner-kappa.vercel.app"><img alt="Live demo" src="https://img.shields.io/badge/Live_demo-Vercel-000000?labelColor=1a1b26"></a>
<img alt="Django 5.2" src="https://img.shields.io/badge/Django-5.2_LTS-092E20?logo=django&labelColor=1a1b26">
<a href="LICENSE"><img alt="MIT" src="https://img.shields.io/badge/License-MIT-3fb950?labelColor=1a1b26"></a>
</p>

<p align="center"><b>A Persian-first daily planner that connects big goals to small daily steps.</b><br>
Jalali calendar, full right-to-left support, Persian and English — no separate frontend, no build step.</p>

<p align="center"><a href="README.md">فارسی</a> · <a href="docs/API.md">API</a> · <a href="CHANGELOG.md">Changelog</a> · <a href="CONTRIBUTING.md">Contributing</a></p>

<p align="center"><img src="docs/screenshots/today.png" alt="Today page" width="92%"></p>

## Why GrowthPlanner

- **Built for Persian, not translated into it.** Jalali dates everywhere, Saturday-first weeks, Persian digits, a Persian natural-language parser and a right-to-left layout; the English interface switches to Gregorian dates and Monday-first weeks.
- **No third-party runtime dependencies.** Fonts and scripts are served by the app itself, so it keeps working where public CDNs are slow or filtered.
- **Your data stays yours.** JSON export and import, full account deletion, no analytics or third-party trackers.
- **Small and dependable.** Django + HTMX, 550+ automated tests, a strict Content-Security-Policy and a one-command deploy.

**A reproducible Persian example:** with the reference date fixed to 20 March 2026,
`فردا ساعت ۹ گزارش را بنویس برای ۴۵ دقیقه #کار اولویت بالا` becomes a high-priority
task on 21 March, 09:00–09:45, tagged `کار`. A bare weekday produces a preview
warning rather than silently picking a week. [Date and language tests](apps/tasks/test_smart_features.py).

## Features

| Area | What you get |
|---|---|
| Today | Progress ring, day streak, seven-day completion, focus minutes, next-up task, a nightly review to move, explain or drop unfinished tasks |
| Tasks | Priorities, start/end times, private labels, subtasks, search, a paginated and filterable board, duplicate and reschedule |
| Natural-language add | "tomorrow at 9 study for 30 minutes #learning high priority" in Persian or English — rule-based and offline, with an editable preview |
| Goals and habits | Dated milestones, daily or weekly repeats, streaks and personal bests, a 12-week history map |
| Calendar | Month, drag-and-drop week board, hourly day timeline, a revocable iCalendar subscription feed |
| Focus and insights | Pomodoro timer tied to a task, activity heatmap, badges, average mood |
| Assistant | Plan a day, break down a goal or review the week with any OpenAI-compatible provider; suggestions only become tasks after you confirm |
| Notifications | In-app notification center, daily reminder, optional weekly digest, an email outbox with retries |
| Account | Email ownership confirmation, password reset, JSON export and import, account deletion behind a password check |
| Experience | `Ctrl/⌘+K` command palette, keyboard shortcuts, light/dark/auto mode, eight colour palettes, installable PWA |
| Mobile | Expo app in `mobile/` with token sign-in, a Today screen and a Habits tab |

<p align="center">
<img src="docs/screenshots/week.png" alt="Week board" width="64%">
<img src="docs/screenshots/mobile.png" alt="Mobile" width="31%">
</p>

## Quick start

```bash
git clone https://github.com/Abolfazlrwm/growthplanner.git && cd growthplanner
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # set a random SECRET_KEY
python manage.py migrate
python manage.py seed_demo                             # sample account with two months of data; prints the password
python manage.py runserver
```

Without `DATABASE_URL` the app uses a local SQLite file. With Docker and PostgreSQL: `docker compose up`, then open `http://localhost:8000`.

## Configuration

Everything is read from environment variables (see [`.env.example`](.env.example)).

| Variable | Default | Purpose |
|---|---|---|
| `SECRET_KEY` | — | Required |
| `DEBUG` | `False` | `True` only for development |
| `ALLOWED_HOSTS` / `CSRF_TRUSTED_ORIGINS` | localhost | Your real domain in production |
| `DATABASE_URL` | local SQLite | PostgreSQL or MySQL |
| `PUBLIC_ORIGIN` | — | Public URL for email links, canonical tags and the sitemap |
| `EMAIL_HOST`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_PORT`, `EMAIL_USE_TLS`/`EMAIL_USE_SSL`, `DEFAULT_FROM_EMAIL` | console | SMTP for email confirmation, password reset and notifications |
| `AI_API_URL`, `AI_API_KEY`, `AI_MODEL` | — | OpenAI-compatible provider for the assistant |
| `TRUSTED_CLIENT_IP_HEADER` | — | Behind a proxy that overwrites the client IP header (Vercel: `HTTP_X_REAL_IP`) |
| `AUTH_RATE_LIMIT` / `AUTH_ACCOUNT_FAILURE_LIMIT` | `30` / `10` | Sign-in attempts per address (5 min) and failed sign-ins per account (15 min) |
| `RATE_LIMIT_CACHE_URL` | database table | Shared throttle counters; Redis works too |
| `API_TOKEN_TTL_DAYS` | `90` | Mobile token lifetime; `0` disables expiry |
| `CRON_SECRET_ALT` | — | Bearer token for running `/jobs/run/` by hand |
| `PRIVACY_CONTACT_EMAIL` | — | Contact address shown on the privacy page |
| `FRAME_ANCESTORS` / `SESSION_COOKIE_SAMESITE` | `'self'` / `Lax` | Only for embedding in a trusted shell |

## Deployment

```bash
python manage.py migrate --noinput        # once per release; also creates the cache table
python manage.py collectstatic --noinput  # done at build time in Docker
sh entrypoint.sh                          # gunicorn on $PORT or 3000
```

- **Docker:** the image runs as a non-root user and compiles static files without secrets or a database.
- **Vercel:** `vercel.json` runs migrations during the build and schedules the daily `/jobs/run/` cron. Set `TRUSTED_CLIENT_IP_HEADER=HTTP_X_REAL_IP` so sign-in limits apply per visitor.
- **Scheduled jobs:** `queue_reminders`, `queue_digest` and `send_notifications` are idempotent; run them from Vercel Cron, GitHub Actions (`.github/workflows/cron.yml`) or any scheduler.

## Security and privacy

- A strict per-request-nonce CSP with no `unsafe-eval` and no third-party sources; `Permissions-Policy`, and HSTS in production.
- Sign-in throttling shared by every worker, per address and per account (failed attempts only).
- Expiring API tokens, revocation (`POST /api/token/revoke/`) and automatic invalidation on password change.
- Password reset links and notification email only go to confirmed addresses.
- Everything is scoped to the owner; another account's ids behave exactly like ids that do not exist.
- Every response carries `X-Request-ID`, and the 500 page shows it as a reference code.

The app's `/privacy/` page lists what is stored and sent. To report a vulnerability, see [SECURITY.md](SECURITY.md).

## API and mobile app

An owner-scoped REST API for goals, tasks, habits and notes with token authentication; interactive docs at `/api/docs/` and a full reference in [docs/API.md](docs/API.md). The Expo app in `mobile/` uses the same API ([guide](mobile/README.md)).

## Tests and quality

```bash
pip install -r requirements-dev.txt
python manage.py test --noinput
ruff check .
pip-audit -r requirements.txt
python manage.py spectacular --validate --fail-on-warn --file /tmp/openapi.yml
```

CI runs on every pull request: ruff, `pip-audit`, a migration drift check, full schema validation, the whole suite with coverage, a production `collectstatic` and a Docker build; the mobile job typechecks, audits and builds an Android bundle.

## Project layout

```text
apps/accounts/       accounts, email confirmation, API tokens, data export and import
apps/core/           dashboard, focus, insights, security, sign-in throttle, i18n, privacy
apps/tasks/          tasks, subtasks, labels, phrase parser, board and API
apps/goals/          goals and milestones
apps/habits/         habits and occurrence generation
apps/journal/        journal and mood
apps/calendar_view/  month/week/day views and the iCalendar feed
apps/assistant/      the assistant and confirmable suggestions
apps/notifications/  notification center, email outbox and preferences
utils/               Jalali/Gregorian dates and safe input parsing
mobile/              Expo / React Native app
```

## License

[MIT](LICENSE). The bundled Vazirmatn font (SIL OFL 1.1) and htmx (0BSD) keep their own licenses in `static/`.
