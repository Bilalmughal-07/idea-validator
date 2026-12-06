# U8 claim challenge evidence

Issue: #102. Branch: `feat/bilal/claim-challenge`.

The gateway accepts an idea ID and score dimension for a completed run owned by the signed-in
student. It retrieves the exact score reason and cited evidence from the persisted run, calls M12,
then saves the defend/remove review in M3's run checkpoint. The browser shows a Challenge button
beside each score claim and uses the saved review on subsequent reads. M11's original verdict is
retained; the UI says so explicitly.

Local checks:

- `python -m pytest tests -q`: 140 passed.
- Ruff and mypy passed for the changed Python modules.
- `npm run check:web`: lint, typecheck, 10 component tests, production build passed.
- Gateway tests reject an unauthenticated challenge and client-supplied evidence, exercise a
  defended claim and a removed claim, and confirm reviews persist without rewriting the M11
  verdict.

The isolated Compose project `idea-validator-challenge-102` built all eleven application images
and started the gateway, M3, M12, PostgreSQL, Redis, retrieval, scoring and M11. A disposable
signed-in profile validated an idea against the checked-in one-card fixture. The gateway passed
the stored score claim and its one citation to M12, received `remove`, and stored one review in
M3. Reading the run again returned the same `INSUFFICIENT_EVIDENCE` M11 verdict and the saved
review. After restarting M3, the review remained in PostgreSQL.

The first Compose start exposed a cross-service import in the M3 image. Moving M12's request and
response contracts into `schemas` fixed the startup failure. The failed start log remains part of
the local engineering trace. Hosted CI and peer review are pending. The critic performs deterministic term
presence checking against citations, so its outcome is a bounded evidence review rather than a
semantic proof. A removed claim is hidden in the UI while its immutable M11 score remains visible.
