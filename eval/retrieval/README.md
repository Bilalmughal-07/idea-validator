# Retrieval evaluation

`queries.json` contains the 20 handwritten retrieval queries required by the project guide. Each
case requires a hit containing every expected term and complete evidence citation metadata.

Run the deterministic baseline with:

```text
python -m scripts.evaluate_retrieval
```

The command writes `baseline.json`. The evaluation intentionally includes a regression test with an
empty index; a missing result fails the gate rather than being silently treated as a pass.
