# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project versions with [SemVer](https://semver.org/).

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
