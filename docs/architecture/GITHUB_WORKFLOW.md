# GitHub workflow evidence

The repository uses focused professional branches, issue-linked pull requests, conventional
commits, and a second-member review request. Historical bootstrap branches may retain their
original names, but new active branches do not use the internal `codex/` prefix. Hanan-owned implementation must be authored by
`ranahananshafique`; Bilal-owned implementation is authored by `Bilalmughal-07`. No self-approval
or fabricated review is permitted.

The current administrative readback is recorded in
`docs/evidence/GITHUB_WORKFLOW_STATE_2026-12-01.json`. `main` exists, but the repository default
branch is `main`. Branch protection could not be enabled because GitHub returned HTTP 403 requiring
Pro for branch protection on this private repository. The repository administrator must enable Pro
or make the repository public, then require green checks plus one other-member review before final
submission.

## Declarative ruleset

The intended policy is committed in `.github/rulesets/main.json` and is mirrored by
`.github/CODEOWNERS` and the pull-request template. It denies deletion and force-pushes on `main`,
requires one other-member approval with resolved review threads, requires the `python-quality`
check, and dismisses stale approvals after new pushes. GitHub returned HTTP 403 when the policy was
read/applied because rulesets and branch protection require Pro for this private repository; the
JSON file is therefore a reviewable policy artifact, not evidence that the server-side ruleset is
active.
