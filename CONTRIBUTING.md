# Contributing to GrowthPlanner

Thanks for considering a contribution! This project follows a few simple
rules that keep it healthy. Please read this before opening a pull request.

## How to contribute

1. **Open an issue first** for anything bigger than a typo — describe the
   problem or the feature so we can agree on the approach before code is written.
2. **Fork the repo** and create a topic branch from `main`:
   `git checkout -b feat/my-change`
3. **Make your change** with focused commits (one logical change per commit).
4. **Add or update tests** for anything you change. A fix without a test
   that reproduces the bug will likely be asked for one.
5. **Run the checks below locally** and make sure they pass.
6. **Open a pull request** with a short description: what changed, why,
   and how you tested it.

## Project setup & checks

GrowthPlanner is a Django project:

```bash
pip install -r requirements-dev.txt     # app requirements + ruff, pip-audit, coverage
python manage.py migrate
python manage.py seed_demo                # a sample account with two months of data
python manage.py test --noinput
ruff check .
```

CI additionally runs `pip-audit -r requirements.txt`, `manage.py check`, a
migration drift check (`makemigrations --check --dry-run`), OpenAPI validation
(`spectacular --validate --fail-on-warn`), the suite under coverage, a production
`collectstatic` and a Docker build. The `mobile/` job typechecks, audits and
exports the Expo app. Run at least the tests, ruff and the Django checks locally
before pushing.

Every bug fix should come with a regression test that fails without the fix.

## Ground rules

- Keep the public behavior stable unless the issue explicitly calls for a change.
- Match the existing code style; don't mix reformatting with functional changes.
- Write commit messages in the imperative mood, e.g. `fix: handle empty payload`.
- New dependencies need a justification in the PR description.

## Reporting bugs

Use the bug report issue template and include reproduction steps, the
expected behavior, and your environment. The more reproducible the report,
the faster the fix.
