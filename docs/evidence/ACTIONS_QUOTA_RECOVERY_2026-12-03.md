# GitHub Actions quota recovery — 2026-12-03

## Observed blocker

The account billing panel reported `2,000 min used / 2,000 min included` for the current
GitHub Actions billing cycle. The panel also stated that usage beyond the included amount is
billable unless a `$0` Actions budget blocks further usage, and showed a reset on 2027-01-01.
This is an external account state. It is not evidence that the repository's quality jobs passed
or failed.

## Local remediation

`.github/workflows/quality.yml` now:

- cancels an older run for the same workflow and pull request/ref when a newer run supersedes it;
- exposes `workflow_dispatch` so the complete quality workflow can be started after quota recovery;
- enables setup-python's pip cache using `requirements-dev.txt` as the dependency key.

All existing pull-request, `dev`, and `main` triggers and mandatory jobs remain present. No job,
assertion, security scan, or failure gate was removed or weakened.

## Verification boundary

Local static inspection can confirm the workflow structure, but it cannot manufacture hosted Actions
minutes. A complete hosted run, selective failed-job rerun, and green required-check evidence remain
pending the billing-cycle reset or an approved Actions budget change.
