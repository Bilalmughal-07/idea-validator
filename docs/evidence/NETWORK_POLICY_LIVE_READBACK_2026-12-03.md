# NetworkPolicy live readback — 2026-12-03

## Probe

The command `python scripts/verify_network_policy.py --live` ran against the `idea-validator`
namespace and created short-lived curl probe pods. It first confirmed the namespace was reachable,
then tested internal retrieval access, public HTTPS from a collection-labelled pod, and public HTTPS
from an unlabelled non-collection pod.

| Probe | Result |
|---|---|
| Cluster/namespace reachable | Passed |
| Non-collection to retrieval service | Passed |
| Collection-labelled pod to public HTTPS | Passed |
| Non-collection pod to public HTTPS | Failed: traffic was allowed |

The applied manifests contained the expected three policies: default deny, bounded internal/DNS
allow, and collection-only wide egress. The node reported the `kindnet` CNI. Because kindnet did not
enforce the policy in this run, `live_cni_enforcement_verified` remains `false` and BILAL-14 is not
marked complete. A NetworkPolicy-capable CNI must be selected and the same probe rerun.
