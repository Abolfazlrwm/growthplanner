# Security Policy

## Reporting a vulnerability

Please do **not** open a public issue for a security vulnerability.

Use GitHub's **private vulnerability reporting**: open this repository's
**Security** tab and choose **Report a vulnerability**. Reports stay
private until you decide to disclose, and no email setup is required on
either side.

## Supported versions

| Version | Supported |
|---|---|
| 1.8.x | Yes |
| 1.7.x | Security fixes until 1.9.0 |
| < 1.7 | No |

## What to include

- A short description of the issue and its impact
- Steps to reproduce (or a minimal proof of concept)
- The version or commit you tested against

## Response expectations

This is a small, single-maintainer project: triage usually happens within
a few days, fixes for confirmed vulnerabilities ship as soon as they are
ready, and coordinated disclosure is welcome.

## Hardening in place

Strict per-request-nonce CSP, shared sign-in throttling (per address and per account),
expiring and revocable API tokens that die with the password, email ownership checks
before reset links are sent, owner-scoped queries everywhere, and request ids on every
response. `/privacy/` in the app describes what is stored and sent.
