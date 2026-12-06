# M10 model comparison — 2026-12-06

The three-way run paired **180 responses across 60 cases** (30 validation and 30 test), with matching
scores and evidence IDs in the reference labels. Groq returned 60 distinct request IDs for
`openai/gpt-oss-20b` and reported 14,243 tokens (9,992 prompt and 4,251 completion).

| Model | Valid scoring JSON | MAE on valid responses | Within one point on valid responses | Valid evidence IDs | Mean latency |
|---|---:|---:|---:|---:|---:|
| TinyLlama 1.1B base | 0/60 | Unavailable | Unavailable | 0/60 | 1,995 ms |
| TinyLlama 1.1B + LoRA | 60/60 | 1.079 | 52/60 (86.7%) | 60/60 | 3,143 ms |
| GPT-OSS-20B on Groq | 22/60 | 2.554 | 3/22 (13.6%) | 22/60 | 971 ms |

LoRA produced usable scores for every case and had lower mean absolute error on scorable responses
than the hosted model. Groq had the lowest mean response time. For the risk case
`corpus-card_01f224f9c2d9715e55a8::risk`, the reference score was 1.0, LoRA scored it 0.0, and Groq
matched the reference at 1.0. All base responses failed the scoring JSON check, so this run cannot
measure a case-level gain or loss in score accuracy against the base model.

The scoring JSON check requires a parsed object, an in-range score, and nonempty citations. The
evidence metric checks IDs against the supplied records. Reference scores are Hanan-accepted
keyword drafts. The adapter was trained on weak labels, and the hosted model had a 1,024-token
budget including reasoning, compared with 96 generated tokens for each local model. All three
paths record $0.00 in direct API cost under the free-plan assumption. Account billing and local
hardware and electricity costs were outside this measurement.

## Reproducibility

The repository includes copies of the executed [comparison report](m10-2026-12-06/three-way-comparison.json)
and [run provenance](m10-2026-12-06/comparison-provenance.json).

See the [execution instructions](../architecture/M10_GROQ_COMPARISON.md). The first HTTP client
received Cloudflare 1010, and the project's HTTPX client completed the run. The offline comparison
outputs are in `data/local/eval/m10-groq/`. `run_provenance.json` records the dataset and local
prediction hashes. The observation report records a complete comparison with zero missing or
inconsistent case pairs.

| Artifact | SHA-256 |
|---|---|
| `comparison.json` | `0a4f7abd57ffb9af53fe06f5ee3ad84ae17678ac0bcf66c645a192f7ba0cf760` |
| `comparison_rows.jsonl` | `726b42abda450b8b3a8e29085a2740b9f514fd5405251bb219c6a61dcc1a1891` |
| `run_provenance.json` | `ed0db7a1ddca47046e4069a99b12b238f745a06745fba59cad3254325cf90b56` |
