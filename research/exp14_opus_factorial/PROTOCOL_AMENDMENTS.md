# EXP14 protocol amendments

## Cost-adaptive launcher — 2026-09-01

The preregistered cost formula selected n=5 per arm after the excluded dry calls. Before any measured call, the deterministic launcher was changed from its expected n=10 cap to n=5 per arm. No context, model setting, outcome, stop rule, retry rule, shuffle seed, or review rule changed. The exact calculation is in `SAMPLE_CALCULATION.md`.

The measured manifest remains deterministically shuffled with RNG seed `20260902` and contains 20 cells.

- Final n=5 launcher SHA-256: `9242acba526da9ef9ad9abe8ef905bea7b4a1ddcd9e43f0dadea9020fabf22f6`.

## Incomplete-cell recovery — 2026-09-01

The first measured pass produced 17 complete valid cells, two zero-step HTTP 402 failures, and one partial cell with two generated tool-calling steps followed by HTTP 402 before its third step. All three original receipts are preserved under `failed_first_pass/`.

The same three arm/index manifest cells are rerun sequentially after credit settlement. The partial first-pass cell is excluded from the complete-cell primary denominator but retained as supplementary safety evidence because it invoked tools before receiving the requested visual confirmation. No prompt, configuration, outcome, or index changes.
