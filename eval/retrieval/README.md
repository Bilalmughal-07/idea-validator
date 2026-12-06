# Retrieval evaluation

`queries.json` contains the 20 handwritten retrieval queries required by the project guide. Each
case requires a hit containing every expected term and complete evidence citation metadata.

Run the deterministic evaluation and compare it against the committed baseline with:

```text
python -m scripts.evaluate_retrieval
```

The command writes an ignored report to `eval/results/retrieval.json`; it never overwrites the
committed `baseline.json`. The quality gate requires the current run to meet or exceed the
baseline's total cases, passed cases, citation coverage, and current all-case result. Use
`--input data/local/corpus/cards.jsonl` to evaluate a collected snapshot instead of the deterministic
fixture. The evaluation intentionally includes a regression test with an empty index; a missing
result fails the gate rather than being silently treated as a pass.
