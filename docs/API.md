# GrowthPlanner REST API

The API serves the Expo app in `mobile/` and any other client. Every resource is
scoped to the authenticated user: other accounts' rows are never listed, and ids
that belong to someone else behave exactly like ids that do not exist.

Interactive documentation (login required): `/api/docs/` · OpenAPI schema: `/api/schema/`.
CI fails if the schema has warnings, so it always documents every endpoint below.

## Authentication

| Method | Path | Body | Response |
|---|---|---|---|
| `POST` | `/api/token/` | `{"username", "password"}` | `200 {"token", "expires_at"}` |
| `POST` | `/api/token/revoke/` | — | `204` |

Send the token on every request as `Authorization: Token <token>`.

- **Expiry.** Tokens expire `API_TOKEN_TTL_DAYS` after they were issued (default 90;
  `0` disables expiry). `expires_at` is `null` when expiry is disabled.
  Signing in again after expiry issues a new token; while a token is valid,
  signing in returns the same one.
- **Revocation.** `POST /api/token/revoke/` deletes the caller's token, signing out
  every API client of that account.
- **Password changes.** Changing or resetting the password (web, admin or
  `changepassword`) deletes the account's token.
- **Errors.** A missing, malformed, expired or revoked token answers `401` with
  `WWW-Authenticate: Token`. Clients should treat `401` as "sign in again".
- Browser sessions are also accepted (with CSRF) for same-site use.
- `POST /api/token/` shares the sign-in limits with the web login form: `AUTH_RATE_LIMIT` requests per
  address per 5 minutes, and `AUTH_ACCOUNT_FAILURE_LIMIT` failed attempts per account per 15 minutes
  (from any address). Over the limit the answer is `429` with `Retry-After` and a JSON `detail`.
- Every response carries `X-Request-ID`; quote it when reporting a problem.

## Resources

All list endpoints are paginated: `{"count", "next", "previous", "results"}`,
20 rows per page; follow `next` until it is `null`.

| Resource | Path | Notes |
|---|---|---|
| Tasks | `/api/tasks/` | filters below; `tag_ids` (write) / `tags` (read); `habit` is read-only |
| Goals | `/api/goals/` | `progress_percent` and `milestones` are read-only |
| Habits | `/api/habits/` | `weekdays` is a list of `0`=Saturday … `6`=Friday; `[]` means every day |
| Notes | `/api/notes/` | one note per day; `mood` is 1–5 or `null` |

Dates are `YYYY-MM-DD` and must fall inside the supported calendar span,
Jalali 1300–1599 (Gregorian `1921-03-21` … `2221-03-20`). Times are `HH:MM[:SS]`;
an end time needs a start time and must be later than it.

### Task list filters

| Parameter | Example | Meaning |
|---|---|---|
| `date` | `2026-05-05` | tasks on exactly that day |
| `date_from`, `date_to` | `2026-05-01` | inclusive window; either side may be omitted |
| `status` | `todo,in_progress` | comma-separated: `todo`, `in_progress`, `done`, `failed`, `moved` |
| `goal` | `12` | linked to that goal |
| `habit` | `3` | occurrences of that habit |
| `q` | `report` | case-insensitive title search |

`date` cannot be combined with `date_from`/`date_to`. Malformed values answer `400`
with a field-keyed error object.

**Habit occurrences.** Habits generate one task per scheduled day. Listing with
`date`, or with a `date_from`+`date_to` window of at most 62 days, first creates the
missing occurrences for that period, exactly like opening the same day or month in
the web planner. Listing without such a window never writes.

**Habit occurrence rules.** An occurrence keeps its scheduled date: changing `date`
on a task that has a `habit` answers `400` (edit the habit's schedule instead).
Marking a habit occurrence `done` fires the same streak notifications as the web UI.

## Example

```bash
TOKEN=$(curl -s -X POST https://HOST/api/token/ \
  -H 'Content-Type: application/json' \
  -d '{"username":"ali","password":"..."}' | python -c 'import json,sys; print(json.load(sys.stdin)["token"])')

curl -H "Authorization: Token $TOKEN" "https://HOST/api/tasks/?date=$(date +%F)"

curl -X PATCH -H "Authorization: Token $TOKEN" -H 'Content-Type: application/json' \
  -d '{"status":"done"}' https://HOST/api/tasks/42/

curl -X POST -H "Authorization: Token $TOKEN" https://HOST/api/token/revoke/
```
