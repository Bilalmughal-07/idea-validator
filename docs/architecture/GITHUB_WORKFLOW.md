# GitHub workflow evidence

The repository uses focused professional branches, issue-linked pull requests, conventional
commits, and a second-member review request. Historical bootstrap branches may retain their
original names, but new active branches do not use the internal `codex/` prefix. Hanan-owned implementation must be authored by
`ranahananshafique`; Bilal-owned implementation is authored by `Bilalmughal-07`. No self-approval
or fabricated review is permitted.

## Integration and release

1. Create a focused, issue-linked branch for each task. Target `dev` for independent changes.
   A dependent PR may target its prerequisite branch while waiting for integration.
2. Review each PR against its actual base. Wait for the other member's approval and green required
   checks before merging into `dev`. Check overlapping historical PRs against the integrated tree
   before merging them so that older changes cannot revert later fixes.
3. Open a release PR from `dev` to `main` once all required work and evidence are on `dev`.
   Run the full suite on that PR and obtain peer approval before merging the release.

On 2026-12-02 GitHub created `dev` at the current `main` commit (`2de1b3d`). `main` remains the
default branch. The two foundational drafts, #78 and #79, target `dev`. The dependent drafts #86
and #87 remain stacked on their prerequisite branches. All remain open for review.

## Declarative ruleset

The intended policy is committed in `.github/rulesets/main.json` and is mirrored by
`.github/CODEOWNERS` and the pull-request template. It covers `dev` and `main`, denies deletion
and force pushes, requires one peer approval and resolved review threads, and dismisses stale
approvals after new pushes. The fourteen required checks cover Python, the frontend, the integration
and two-replica smoke tests, and builds and scans for ten application images. Actions runs the same
workflow after pushes to either branch.

GitHub rejected the active ruleset for both branches with HTTP 403. Readback reported
`protected: false` for both. The owner can enable an eligible plan to keep the repository private.
Public visibility requires a separate owner decision. Verify the active rules against both branch
names before recording protection as complete.

GitHub tracks branch state and green checks separately from peer approval. Automated findings may
support a review. Each member submits their own review and approval.
