# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project versions with [SemVer](https://semver.org/).

## [Unreleased]

### Fixed

- Calendar links, week-board forms and habit sync stay inside the supported range (Jalali 1300–1599). The English calendar now reaches the final supported day in March 2221 instead of jumping back to the current month after 2200.
- Moving or copying a task to tomorrow no longer creates unreachable tasks or overflows on older, out-of-range dates. The actions are hidden when unavailable, and direct requests leave the original task unchanged.

## [1.8.1] — 2026-12-07

### Security

- Django 5.2.20 and cryptography 51.0.1 (patch releases on the same lines).

### Fixed

- Mobile: `expo-asset` and `expo-status-bar` had been moved to Expo SDK 53 releases (11.1.7 / 2.2.3) while the app is on SDK 52; they are back on `~11.0.5` / `~2.0.1` (`npx expo install --check` is clean).

### Changed

- CI runs `npx expo install --check`, so an Expo module outside the installed SDK fails the build.
- Dependabot only takes patch updates for Expo modules and async-storage; minors track the SDK.
- `actions/checkout` v7 and `github/codeql-action` v4.

## [1.8.0] — 2026-12-07

### Security

- Fonts (Vazirmatn) and htmx are served from the app instead of cdn.jsdelivr.net, and pages send a strict Content-Security-Policy: scripts only from the origin plus a per-request nonce, no `unsafe-eval`, `object-src 'none'`, origin-only `base-uri`, `form-action` and `connect-src`. Inline handlers and `hx-on` moved to `app.js`; htmx runs with `allowEval` off. A `Permissions-Policy` header disables camera, microphone, geolocation, payment and USB.
- Sign-in throttling is shared by every worker (database cache by default, Redis via `RATE_LIMIT_CACHE_URL`) and counts failed sign-ins per account across addresses (`AUTH_ACCOUNT_FAILURE_LIMIT`). `TRUSTED_CLIENT_IP_HEADER` opts into a proxy-supplied client address; previously everyone behind a proxy could share one bucket.
- Email ownership is confirmed with a signed link before an address receives password reset links or notification email. Existing accounts keep their current address (migration `accounts.0003`).

### Added

- Email preferences in settings: notification email on/off and the weekly digest opt-in (previously admin-only, so the digest was unreachable).
- `/privacy/`, a Persian and English description of what the app stores and sends, linked from the landing page and sign-up.
- `X-Request-ID` on every response and in every log line; the 500 page shows it as a reference code.
- `python manage.py seed_demo` builds a realistic sample account.
- `README.en.md`, fresh screenshots in `docs/screenshots/`, and a configuration reference in both READMEs.

### Fixed

- The task board's "open" button stretched across each row; counts use Persian digits.
- A middle dot between Persian numbers read as a zero ("۱۴۰۵ · ۱" looked like "۱۰۱۴۰۵"); numeric separators are now an em dash or the Persian comma.
- The phrase parser left "با" in titles such as "مطالعه ... با اولویت بالا".
- One product name, GrowthPlanner, in titles, the PWA manifest and emails.

### Changed

- cryptography 51.0.0; `actions/setup-node` v7; Dependabot groups updates and skips Django and Expo SDK majors, which are planned upgrades.

### Upgrade notes

- Run `python manage.py migrate`: it adds `accounts_emailverification`, trusts existing addresses, and creates the `growthplanner_ratelimit` cache table.
- Behind Vercel or another proxy that overwrites the client IP header, set `TRUSTED_CLIENT_IP_HEADER` (Vercel: `HTTP_X_REAL_IP`).

## [1.7.0] — 2026-12-06

### Security

- API tokens now expire after `API_TOKEN_TTL_DAYS` (default 90; `0` disables), are deleted whenever the account password changes (change/reset views, admin, `changepassword`), and can be revoked with `POST /api/token/revoke/`. `POST /api/token/` returns `{token, expires_at}` and replaces an expired token. Previously a leaked token stayed valid forever and survived password resets.
- The task and habit serializers only offer the caller's own goals and tags. A foreign id used to answer "belongs to another user" while a missing id answered "does not exist", which let a client probe other accounts' ids.
- `HabitCreateView` was the only owner-scoped view without a login guard; visitors got a 500 instead of the login page.

### Added

- **JSON import/restore** in Settings → My data: the schema-2 export can be loaded back into any account. It is additive and all-or-nothing (ids remapped, nothing overwritten, tags merged by name, existing day notes kept), validates every row with the model rules, records each file's SHA-256 so it cannot be applied twice, and caps files at 5 MB.
- `GET /api/tasks/` filters: `date`, `date_from`/`date_to`, `status` (comma list), `goal`, `habit`, `q`. Listing a day or a window of up to 62 days materialises that period's habit occurrences, like the web planner does.
- `docs/API.md`, an English reference for authentication, resources, filters and habit rules.
- CI: ruff lint gate, `pip-audit`, `spectacular --validate --fail-on-warn` and the suite under coverage; `requirements-dev.txt` pins the tooling.

### Fixed

- Planner dates are bounded to the supported Jalali 1300–1599 span on every model, form and serializer. A task saved through the API as `9999-12-31` (accepted with 201) made the board, search and command palette fail with 500 on every visit; extreme URL dates crashed the day list, week and timeline. Legacy rows outside the span now render as ISO dates.
- Malformed identifiers no longer crash views: `?task=²` on the focus timer and its log endpoint, `?tag=²` on the board (Python's `isdigit()` accepts digits `int()` rejects), a non-numeric `subtask_id` on the task page, and `/lang/<code>/?next=<word>` (redirect tried to reverse it as a URL name).
- `/api/docs/` silently omitted the whole Tasks API: the serializer queried with `AnonymousUser` during schema generation.
- API calls with a missing or bad token answered 403 (session auth was listed first), so the mobile app showed a load error instead of returning to sign-in. They now answer 401 with `WWW-Authenticate: Token`.
- Habit occurrences can no longer be moved to another date through the API (the web UI already refused), which let the sync create duplicates; completing a task through the API fires the same streak notifications as the web toggle.
- Mobile: Today and Habits filtered the first 100 tasks (oldest first) on the device, so today's tasks vanished for accounts with longer history; they now request `?date=<today>`. Daily habits (empty weekday list) were filed under "other habits" with no toggle, and a future `starts_on` was ignored. Any 401 returns to sign-in, and signing out revokes the token on the server.

### Performance

- The task board is paginated (150 per page) and opens on the page containing today. With 6,000 tasks a board view went from 3.9 s and 2.6 MB of HTML to 0.12 s and 94 KB (local SQLite measurement).

### Changed

- CI now typechecks the Expo app, audits its npm dependency tree and exports an Android bundle; Dependabot checks the `mobile/` npm dependencies weekly.
- The mobile app version is aligned to 1.7.0.

### Upgrade notes

- Run `python manage.py migrate`: one additive table (`accounts_dataimport`) plus state-only validator migrations that emit no SQL.
- API clients should treat `401` as "sign in again" (previously some auth failures were `403`).

## [1.6.0] — 2026-12-04

### Added

- The mobile app gains a Habits tab: active habits from `/api/habits/` grouped into "today's habits" (weekday-scheduled, with the generated task's done/undone toggle and time range) and "other habits", a weekday strip per habit using the server's 0=Saturday convention, and a bottom tab bar (Today / Habits). `listHabits` walks pagination exactly like `listTasks`.
- `TaskSerializer` exposes the read-only `habit` id so clients can map habit occurrences to their habits.

### Fixed

- All 47 Dependabot alerts are resolved. They came from the mobile build toolchain's transitive npm dependencies (`tar` critical, `@xmldom/xmldom` high, `postcss`, `image-size`, `glob`, `minimatch`, `uuid` — none ship in the app runtime). `npm update` plus explicit `overrides` pin every package to its patched version (`@xmldom/xmldom` 0.8.15, `postcss` ^8.5.23, `tar` ^8.0.2, `image-size` ^2.0.3, `uuid` ^11.1.1, `glob` ^14.0.7, `minimatch` ^11.0.8); `npm audit` now reports 0 vulnerabilities and the Metro android bundle still builds (559 modules).

## [1.5.0] — 2026-12-03

### Added

- Daily scheduled jobs now run on Vercel Cron: `vercel.json` schedules `GET /jobs/run/` at 04:30 UTC (≈ 08:00 Tehran; on Hobby the run lands within that hour). The new token-protected endpoint executes `queue_reminders`, `queue_digest` and `send_notifications` independently and reports each result as JSON; it accepts Vercel's auto-generated `CRON_SECRET` or the operator-set `CRON_SECRET_ALT`, so database credentials never leave Vercel.
- Five tests cover the endpoint's auth (missing/wrong token, both accepted tokens) and its per-command failure isolation.

### Changed

- The README documents Vercel Cron as the primary scheduler and keeps the opt-in GitHub Actions workflow (`.github/workflows/cron.yml`) as the alternative path that needs `DATABASE_URL` as a repo secret.

### Fixed

- Production databases now get their migrations applied: the Vercel build command runs `python manage.py migrate --noinput` before `collectstatic`. The first cron run exposed that the notification tables (`notifications_notificationpreference`, `notifications_emailoutbox`) were missing on production because no deploy had ever migrated.

## [1.4.0] — 2026-12-03

### Added

- The mobile phase starts: `mobile/` is a typed Expo (React Native) app that talks to the existing DRF API — token login (`POST /api/token/`, token kept in AsyncStorage), a Today screen with task creation, optimistic done/undone toggling and pull-to-refresh, fa/en strings with forced RTL for Persian and automatic light/dark theming. The API base URL is a build-time `EXPO_PUBLIC_API_URL` variable defaulting to the production site, and a Google sign-in button ships disabled until the OAuth Client ID is registered.
- `mobile/README.md` documents running against the production API or a local Django server, typechecking (`npm run typecheck`) and building an installable APK with EAS.

## [1.3.0] — 2026-12-03

### Added

- The command palette (`Ctrl/⌘+K` or `/`) now searches the user's own tasks, goals and active habits live as they type (`GET /cmdk/?q=…`): a typed fragment jumps straight to that task's day, that goal's detail or that habit. Results merge after the navigation matches, keyboard selection stays put, stale answers for superseded queries are dropped and short queries never hit the database. Date hints come out in the visitor's language (Jalali Persian digits or Gregorian English).
- `.github/workflows/cron.yml` runs the notification commands daily at 08:00 Asia/Tehran against the production database (`queue_reminders`, `queue_digest`, `send_notifications`). It stays inert until the repository variable `CRON_ENABLED` is `true` and the `DJANGO_SECRET_KEY` / `DATABASE_URL` (plus optional SMTP) secrets exist, and it can also be triggered manually.

## [1.2.0] — 2026-12-03

### Added

- A notification center at `/notifications/` with an unread badge in the workspace rail, one-click mark-read through internal links (external URLs are never followed) and a "mark all as read" action. Habit streaks (3, 7, 14, 30, 50, 100, 365 days), completed goal milestones and daily task reminders all create notifications, and every event carries a dedupe key so re-toggling a milestone or re-running a command never fires twice.
- An email outbox (`EmailOutbox`) drained by `python manage.py send_notifications` with per-row attempts, capped exponential backoff and a permanent-failure state; concurrent senders claim rows through an atomic QUEUED→SENDING update so no email goes out twice. Failed rows can be requeued from the admin.
- Cron-friendly management commands: `queue_reminders` (one deduped reminder per user with open tasks today, regenerating habit tasks first), `queue_digest` (weekly opt-in digest built from real activity counts; skips inactive users and empty weeks) and `check_email --to ...` to verify SMTP settings with one test message.
- Per-user notification preferences: a master email toggle, a weekly digest opt-in and an email language that follows the interface language picked through the language switcher.
- `.env.example` documents the new settings and the scheduler entries for the three commands.

### Changed

- With no explicit `EMAIL_BACKEND`, configuring `EMAIL_HOST` now switches the app to the SMTP backend automatically (console otherwise), which also enables password recovery; new `EMAIL_USE_SSL` and `EMAIL_TIMEOUT` settings cover port-465 providers and slow relays, and setting both TLS and SSL fails fast.

## [1.1.0] — 2026-12-03

### Changed

- Hosting configuration comes from the environment alone (`ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `FRAME_ANCESTORS`, `SESSION_COOKIE_SAMESITE`); `SECRET_KEY` must always be set explicitly and `X-Frame-Options` is dropped exactly when the `frame-ancestors` CSP is widened.
- The planning assistant talks to any OpenAI-compatible endpoint through `AI_API_URL` / `AI_API_KEY`; the request body sticks to widely supported fields and the default model is `gpt-4o-mini`.
- The `apps/core` test suites are organized in a `tests/` package named after what they cover (dashboard, workspace, details, i18n, habit events, smart add, export, privacy) instead of build-order file names.

### Fixed

- Deleting the account now asks for the password again, so a hijacked session alone cannot destroy the data.
- The assistant's hourly rate-limit slot is refunded when the provider times out or returns unusable output, and old usage-window rows are pruned instead of accumulating forever.
- Invalid journal submissions no longer leave an empty note row behind (and can no longer race into `IntegrityError` on double submit).
- The tasks API narrows `tag_ids` choices to the requesting user's tags, so foreign ids never reach validation.
- The natural-language time parser reads hour/minute in plain steps instead of relying on conditional-expression precedence.
- The Persian calendar month view enforces the documented 1300–1599 year range; Gregorian-looking urls fall back to the current month.
- The today-ring status line goes through the JS dictionary again and stays translated after HTMX updates in English mode.
- Error pages, manifest and `theme-color` metas use the current palette; the offline precache includes `workspace.css`.
- Fixed a «بازی/باز» copy typo on the focus and goal pages (with its dictionary entries and test assertions), an unreachable landing demo loop, a redundant ternary in the assistant script, and a duplicated `.sr-only` rule.

### Removed

- The platform-specific managed-hosting special cases, preview route manifest and its generator script.
- The internal upgrade audit document; the changelog now records release-level changes.

## [1.0.0] — 2026-11-09

### Added

- Persian/English web planner: dashboard, tasks with priorities and subtasks, goals with milestones, recurring habits, journal, Jalali/Gregorian calendar views, focus timer and stats.
- Natural-language task entry with a rule-based parser and signed preview confirmation.
- Secure personal iCalendar subscription feed with token rotation and revocation.
- Planning assistant with opt-in context sharing, server-side validation and confirmable task suggestions.
- Data export (schema v2.0), PWA support with offline fallback, REST API with token authentication and OpenAPI schema.
