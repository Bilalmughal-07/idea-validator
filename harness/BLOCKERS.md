# Blockers and Human Actions

| ID | Blocker/action | Impact | Workaround/status |
|---|---|---|---|
| B-001 | Authenticate Hanan's GitHub session and confirm username/roll numbers | Hanan-owned commits cannot receive a Hanan-authored PR until authenticated | Use verified stored account `ranahananshafique` provisionally; Bilal PR #14 follows the Bilal rule |
| B-002 | Configure protected `main`, required checks and genuine review | Cannot verify collaboration requirements | Local docs and code can proceed |
| B-005 | GitHub currently defaults to the first pushed branch instead of `main` | PR base/default workflow is not yet correct | Set default branch in repository settings before merging feature work |
| B-003 | Choose a NetworkPolicy-capable local cluster | Required K8s evidence | Record decision before deployment phase |
| B-004 | Obtain approved public API/model credentials if needed | Some connectors/model comparisons | Keep interfaces configurable and use permitted public sources |
| B-005 | GitHub private-plan limitation prevents branch protection | Required peer-review/check enforcement cannot be verified | `main` is now default; enable Pro or make the repository public before merging feature work |
