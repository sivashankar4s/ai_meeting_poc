# Quickstart: Validate the Comparison

| Check | Do | Expect |
|---|---|---|
| Swap provider | Change `.env`, run an interview | Same behaviour, no code change |
| Bad config | Unknown provider | Clear startup error |
| Dry run | Command without `--yes` | Estimate only, no calls |
| LLM compare | Run both models | Side-by-side agreement, latency, cost |
| Fairness | Inspect inputs | Identical for each model |
| Report | Read `docs/feasibility.md` | All FR-030 topics; 10-minute cost with assumptions |
