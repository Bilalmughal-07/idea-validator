# M11 verdict calibration

`reviewed-ideas.jsonl` contains the verdicts Hanan returned for 12 idea/profile cases on
2026-12-06. Candidate labels were shown as AI drafts before Hanan returned the verdicts.
These 12 cases are separate from the 60 hand-checked M10 scoring rows.

```sh
python -m scripts.calibrate_verdicts --input eval/verdict/reviewed-ideas.jsonl \
  --corpus data/local/corpus/cards.jsonl --output eval/verdict/calibration.json \
  --captured data/local/eval/final-verdict-inputs.jsonl
```

The run invokes the product retrieval API in process against the audited public corpus
and uses the baseline scoring profile to freeze the inputs. The candidate thresholds
see only the eight tuning rows. A candidate that produces fewer human NO-GO cases
classified as GO is preferred, followed by higher overall agreement. The other four
rows are held out. Challenge and profile weights are frozen. The report records the
before and after matrices and the separate human NO-GO to system GO count.

The selected thresholds are 65 and 45 with a floor of 1.0. Agreement rose from 2/8 to 3/8
on tuning and held at 2/4 on holdout. The human NO-GO to system GO count was zero
throughout. Neither configuration caught the two ideas marked INSUFFICIENT EVIDENCE by
the reviewer, and one tuning change moved two human GO cases from PIVOT to NO-GO.
Use the matrices as a small-sample calibration record. This evaluation did not use
the fine-tuned scorer, and the measured agreement does not generalise to it.
