# CI, PR, and contribution remediation audit - 2026-12-01

This record preserves the initial GitHub audit and subsequent verification results. PR review,
merge, deployment, and acceptance each require their own evidence.

## Integration and frontend verification

- Hanan's [integration draft #86](https://github.com/Bilalmughal-07/idea-validator/pull/86)
  combined the core and platform histories. At `6942988`, all seven hosted jobs passed in
  [run 46583182589](https://github.com/Bilalmughal-07/idea-validator/actions/runs/46583182589).
  Local Compose and Kubernetes gateway smoke tests passed. The Kubernetes retrieval Job passed
  20 cases, the egress probe matched the policy, and rollback retained two healthy gateway replicas.
- Bilal's [frontend CI draft #87](https://github.com/Bilalmughal-07/idea-validator/pull/87)
  adds the gate for issue #82. At `82fbbf1`, all eight hosted jobs passed in
  [run 46584378631](https://github.com/Bilalmughal-07/idea-validator/actions/runs/46584378631).
  The frontend job ran the lockfile install, lint, strict type checking, two interaction tests,
  production build, and npm audit. The Python job and all six image build and scan jobs also passed.
  A local DOM smoke test loaded the actual UI assets served by the rebuilt Compose gateway and
  exercised registration, profile save and reload, the approval prompt, and decline.
- Both drafts await peer review. The proposed `main` ruleset lists all eight contexts. Activating it,
  Jenkins delivery, registry publication, and timer-triggered nightly evaluation are still pending.

## Pull request workflow repair

- Hanan's core and scoring branches now have lint, type checking, test, schema and documentation
  checks plus build, startup, and security scanning for six core images. All seven jobs passed for
  [PR #78](https://github.com/Bilalmughal-07/idea-validator/actions/runs/46600394107) and
  [PR #85](https://github.com/Bilalmughal-07/idea-validator/actions/runs/46600399613).
  [PR #83](https://github.com/Bilalmughal-07/idea-validator/pull/83) also passed its frontend build,
  tests and dependency audit, for eight successful checks in total.
- The 17 older Bilal PRs from #25 through #73 receive the clean-checkout SQLite fix and scanner
  update on their own branches. All 17 prepared revisions passed local Python tests, lint and the
  20-query retrieval gate, then passed their hosted checks. PR #40's first repaired retrieval build
  hit a broken connection during dependency download. Its failed job passed on the second attempt
  of [run 46601989569](https://github.com/Bilalmughal-07/idea-validator/actions/runs/46601989569)
  at the same commit. The earlier failure records and branch histories are retained.
- The original data drafts #14, #18, and #21 now also pass exact-head Python source checks.
  PR #14 has a documentation merge conflict against the current core base.
- The integrated workflow adds a required Compose integration check. It runs the gateway with
  PostgreSQL, Redis and retrieval, loads an explicit test fixture, and checks auth, profile persistence,
  approval, retrieval citations, verdict, and traces. The test fixture is separate from the live
  corpus audit. All nine checks passed at `4c38577` in
  [run 46601991964](https://github.com/Bilalmughal-07/idea-validator/actions/runs/46601991964).
- Code inspection found that a second decision could change a finished run and a remote scorer
  could return repeated dimensions or citations absent from the request. Hanan's changes add
  regression tests and fix both behaviors. PR #86 passed 108 local tests with the fixes, and the
  integrated CI branch includes the same changes through its updated Hanan base.
- Both members are listed as reviewers for every path in `CODEOWNERS`. The proposed ruleset
  requires approval from someone other than the last pusher and dismisses stale approvals.

## Initial pull request inventory

GitHub readback found 28 pull requests: 22 open drafts and 6 closed without merge. No pull request is
merged. The 20 historical Bilal phase PRs (#14 through #73) remain open drafts, while the active
integration drafts are Bilal PR #79 and Hanan PR #78. Historical closed-unmerged PRs are #2, #4, #6,
#8, #76, and #77.

## Historical GitHub Actions failures

The 18 platform-chain PRs with recorded failed `quality` runs (#25, #28, #31, #34, #37, #40, #43,
#46, #49, #52, #55, #58, #61, #64, #67, #70, #73, and #76) have two confirmed root causes:

1. `python-quality` failed while collecting `tests/profile/test_profile_api.py` because the default
   SQLite URL pointed to a parent directory that did not exist on the Actions runner.
2. container scan jobs failed during setup because
   `aquasecurity/trivy-action@0.28.0` could not be resolved by GitHub Actions.

Corrective Bilal PR #79 creates the SQLite parent directory, updates the scanner action, addresses the
scan findings, and has a successful `quality` workflow run (run 79). Each affected historical PR now
links to #79 in a comment. The old failed runs are intentionally retained as genuine failure evidence.

PR #78 currently has no Actions run because its `main` merge base does not contain the quality workflow.
It is not eligible for merge until the reviewed workflow becomes available and its own checks execute.

## Contribution readback

Across all reachable refs, the commit history currently contains 65 Bilal-authored commits and 33
Hanan-authored commits (two Hanan noreply addresses represent the same account). This count is not a
workload measure, but it does not demonstrate the requested 45-55 percent weighted balance. Remaining
high-complexity work is therefore assigned first to Hanan: gateway orchestration and AgenticOps (#80),
then fine-tuning, model comparison, evaluation, and frontend build/tooling remediation. Bilal retains
CI/CD, registry, Kubernetes, source collection, and recovery work only when it is independently
verifiable.

## Constraints at the initial audit

- Branch-protection/ruleset activation is blocked by the private-repository plan; the repository carries
  the declarative policy but it is not server-side enforcement.
- No Jenkins controller, registry credentials, or Kubernetes cluster evidence is available in this
  workspace. Structural pipeline and manifest checks cannot substitute for those live runs.
- The frontend is plain static JavaScript and has no `package.json` or configured Node runtime. There is
  no verified frontend lint, typecheck, component-build, or production-build gate yet.
- No approval, review, merge, or issue closure is inferred from this audit.

## Remediation order from the initial audit

1. Preserve and review Bilal PR #79 as the green CI correction; do not merge without Hanan's genuine
   review and server-side protection where available.
2. Run the quality workflow against Hanan PR #78 after the workflow reaches its merge base, repair any
   new failures, and obtain Bilal's genuine review.
3. Add a real frontend toolchain and CI gate on a Hanan-owned issue/branch.
4. Execute Jenkins, registry, cluster, NetworkPolicy, rollout, rollback, and nightly evaluation against
   real infrastructure before marking the corresponding requirements verified.
