# GitHub Requirements

- [ ] Repository is accessible to markers and contains README, code, workflows, Jenkinsfile, k8s, data/scripts, rubrics and eval sets.
- [ ] `main` is protected against direct pushes and requires green checks plus one other-member review.
- [x] Declarative protected-main policy is committed in `.github/rulesets/main.json` with CODEOWNERS and PR template.
- [ ] One implementation issue exists per phase and is linked to its phase PR.
- [ ] Branches are focused and named professionally with member/area convention; new active branches do not use the internal `codex/` prefix.
- [ ] Commits use meaningful conventional messages and accurately reflect authorship.
- [x] Both members author commits; cross-review is requested and remains pending.
- [ ] An intentional conflict is created, resolved in a PR and captured with genuine evidence.
- [ ] No self-approval, fake reviews, fabricated history or bypass of branch protection occurs.

## Current readback — 2026-12-01

- [x] Focused professional active branches, conventional commits, issue-linked PRs, and review
  requests are in use; older historical branches retain their original names.
- [x] Bilal-owned PRs are authored by `Bilalmughal-07`; Hanan-owned PR #78 is authored by
  `ranahananshafique`.
- [x] `main` is the default branch. [ ] Protection remains pending because GitHub returned HTTP 403
  requiring Pro for private-repository branch protection; the readback is recorded in
  `docs/evidence/GITHUB_WORKFLOW_STATE_2026-12-01.json`.
- [x] Both members have authored PRs: Bilal PR #79 and Hanan PR #78; peer review remains pending.
- [x] Intentional conflict evidence is recorded in Bilal PR #79 and GitHub reports it mergeable.

The declarative policy cannot be activated server-side while this private repository is on a plan
that returns HTTP 403 for rulesets/branch protection. Treat the policy file as configuration intent,
not as proof of enforcement.
