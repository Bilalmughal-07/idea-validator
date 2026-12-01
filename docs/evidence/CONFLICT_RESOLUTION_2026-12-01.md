# Intentional conflict resolution — 2026-12-01

## Conflict created

PR #76 uses `codex/bilal-conflict-base` as its base and
`codex/bilal-git-workflow-evidence` as its head. Both branches changed the same `Submission` row
in `harness/VERIFICATION_MATRIX.md` from their shared parent. GitHub reported the PR as not
mergeable before resolution.

## Resolution

The conflict was resolved on the PR head with the following local workflow:

```text
git switch codex/bilal-git-workflow-evidence
git merge --no-commit --no-ff origin/codex/bilal-conflict-base
# resolve harness/VERIFICATION_MATRIX.md
git add harness/VERIFICATION_MATRIX.md
git commit
git push
```

The head keeps the protected-main administration limitation in the `Submission` row. The result
is a real merge-resolution commit on the Bilal PR branch; no self-approval or fabricated history
is used. The JSON record is `docs/evidence/CONFLICT_RESOLUTION_2026-12-01.json`.
