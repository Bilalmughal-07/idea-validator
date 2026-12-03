# M9 parallel scoring

The scoring boundary runs four independent rubric workers in parallel: demand/pain, competition,
differentiation, and delivery. The delivery worker produces the feasibility, risk and learning
dimensions, so the response still contains exactly the six dimensions required by M11. Each score
contains a rubric version, model identifier, confidence, reason and IDs that resolve to supplied
evidence items.

The current implementation is a deterministic baseline with a stable contract. It deliberately
does not claim to be the required fine-tuned 1B-3B scorer; M10 training, serving, fallback and model
comparison remain separate acceptance work. With no evidence, all workers abstain and return no
invented dimension scores.
