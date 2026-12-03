# Scheduled collection and evaluation

Kubernetes `k8s/jobs.yaml` defines two bounded CronJobs:

- `collection-refresh` runs every six hours, uses the allow-listed collection image, and writes the
  1,500-card JSONL snapshot to the `corpus-artifacts` PVC.
- `retrieval-evaluation` runs every six hours after the collection schedule and writes the 20-query
  regression report to the same PVC.

Both jobs use `Forbid` concurrency, bounded retry/history settings, explicit resource limits, and
non-secret paths. The collection label is the only job label granted public HTTP/HTTPS egress by
the NetworkPolicy; evaluation does not receive internet access.

These manifests are statically validated in CI. A live CronJob success/failure log and PVC-backed
artifact must still be captured from the selected cluster before the scheduled-operation requirement
is marked verified.

The local contract verifier can execute the real retrieval gate without writing a repository result:

```text
python scripts/verify_scheduled_evaluation.py --run-local
```

The live Kubernetes schedule and PVC behavior still require cluster execution.
