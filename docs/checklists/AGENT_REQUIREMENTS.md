# Agent Requirements

- [ ] Orchestrator is a bounded, testable state machine, not an unconstrained prompt.
- [ ] Discover implements niche selection, ideation, gap analysis, skeptic, critic and validation.
- [ ] Validate runs four scorers in parallel and continues only with schema-valid outputs.
- [ ] Scorers cite evidence IDs or abstain; they cannot invent citations.
- [ ] Debate has a maximum of three rounds and drops evidence-defeated ideas.
- [ ] Invalid JSON, timeout, empty source and poisoned page behavior tests replay recorded outputs.
- [ ] All agent/tool/model steps are traced under a run ID.
