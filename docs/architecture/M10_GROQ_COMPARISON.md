# Hosted comparison with Groq

Groq exposes a standard chat API, so the comparison does not need a separately
deployed `/score` service. This runner is for offline evaluation; it does not change
the production scorer's custom `/score` contract or Kubernetes egress rules.

## One-time account step

1. Sign in at https://console.groq.com/keys and create an API key.
2. Use the Free plan. Do not enable paid billing for this evaluation.
3. Save the key as `GROQ_API_KEY=...` in the ignored repository `.env` file.

The verified API endpoint is `https://api.groq.com/openai/v1/chat/completions`.
The default model is `openai/gpt-oss-20b`, listed in Groq's free-plan table on
2026-12-06 with 30 requests/minute, 1,000 requests/day and 8,000 tokens/minute.
The runner paces requests and retries bounded transient errors; actual account
limits remain those reported by the provider.

## Run

```powershell
& 'C:/ProgramData/anaconda3/python.exe' -m scripts.compare_hosted_groq `
  --dataset data/evaluation/scoring_examples_real.jsonl `
  --local-rows data/local/eval/m10_base_finetuned_rows.jsonl `
  --output-dir data/local/eval/m10-groq
```

It sends only the idea, dimension, public evidence snippet and evidence IDs.
Expected scores and human-review metadata are not sent to Groq. Credentials are
never saved in prediction artifacts. Successful predictions are flushed after
every request; reruns resume them only with matching input hashes and model.

Outputs: `hosted_predictions.jsonl`, `comparison_rows.jsonl`, `comparison.json`,
and `run_provenance.json`. The full comparison passes only with paired cases and
consistent reference labels for all three models. No hosted requests were run
without the account key.

## Interpretation

The local evaluator's JSON-valid metric checks a parsed object, a score in range
and nonempty citations; it does not prove full scorer-schema validity. The hosted
runner uses the same metric. The hosted reasoning model receives a 1024-token
budget (including reasoning), while the local models used 96 generated tokens;
latency must be interpreted with this difference. Dollar cost is zero only when
the account uses Groq's free plan; local hardware/electricity is excluded.
The reference labels are Hanan-accepted deterministic drafts, and the 240 training
labels are weak labels. This is a small project evaluation, not independent
evidence of general scoring accuracy.

Sources verified: [Groq quickstart](https://console.groq.com/docs/quickstart),
[free-plan limits](https://console.groq.com/docs/rate-limits),
[GPT-OSS-20B](https://console.groq.com/docs/model/openai/gpt-oss-20b).
