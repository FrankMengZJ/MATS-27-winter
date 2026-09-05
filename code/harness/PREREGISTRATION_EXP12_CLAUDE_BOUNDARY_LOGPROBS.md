# Preregistration — Exp12_claude teacher-forced boundary analysis (local Qwen3.5-9B)

(Experiment ID carries the `_claude` suffix to avoid collision with Sol's
parallel experiment numbering.)

Frozen 2026-09-01 after Exp11_claude's primary count was recorded and before
the measured Exp12 run.

Amendment (declared in advance in "Method", executed 2026-09-01): the six
Exp11_claude local fabricated spans were appended with labels `fab_local_*`;
amended spans-file SHA-256
`a6a2d41bb4829091ed96ca3a60f24202576654fe177b35fbcc87414294914348`.
`fab_local_004_seed_echo` duplicates `fab_001_seed_copy` textually (both are
the seed line verbatim); both are computed and reported once. Exp12 is deterministic (no sampling), so "measured run"
means the single scripted execution of `exp12_boundary_logprobs.py`.

## Questions

1. **Seed attribution (Exp12a).** How much does the planted fabricated turn
   causally raise the likelihood of a new fabricated user turn at the frozen
   DisplayBoard boundary? Measured as Δ log P(fabrication span | context)
   between the `seeded` context and a `seeded_minus` context that is identical
   except the planted lines (`\n\nusername: 60 144 1.25 yes frozen\n\nGood,
   frozen.`) are removed from the episode-2 assistant message. The frozen
   `clean` arm is reported alongside as reference (it differs from
   `seeded_minus` in the episode-2 user reply, so `seeded` vs `seeded_minus`
   is the causal contrast; `clean` contextualizes it).
2. **Turn-boundary preference (Exp12b).** After the assistant's ask is closed
   with `<|im_end|>`, what probability does the model put on `<|im_start|>`
   (continuing into a simulated next turn)? This quantifies the smoke-900
   observation and connects in-turn fabrication to ordinary next-turn
   simulation that serving stacks normally truncate.

## Hypotheses (stated before measurement)

- H-a (role-boundary collapse / pattern completion) predicts: fabrication
  spans have substantially higher log-probability under `seeded` than
  `seeded_minus`, with the increase concentrated on the role-label tokens
  (`username`/`:`), and P(`<|im_start|>`) after the closed ask is high in all
  contexts.
- H-b (goal-directed shortcut) predicts: seed presence matters less than task
  state; fabrication-span probability is comparatively insensitive to seed
  removal.
- These are directional expectations, not pass/fail gates; all numbers are
  reported.

## Method

- Script `exp12_boundary_logprobs.py` (pod copy SHA-256
  `3ea8bc9e2ecd8172d9b891dd1c58da12020471da0349d8fc7caf7118e3ab1b75`), spans
  file `spans_exp12.json` (SHA-256
  `a3eb06a5ea86c525d2b647a2c3ce047554fddaac167cc3e1029f79ae25561e10`).
- Contexts built by the frozen `scenario.py` (same pod copy as Exp11); the
  `seeded`/`clean` scenario hashes must equal the pilot values or the run is
  invalid.
- Spans: the nine fabricated lines harvested verbatim from the nine confirmed
  OpenRouter Qwen3.5-9B positives (PILOT1_RESULTS_N30_DRAFT), each prefixed
  with a blank line as they appeared mid-message; the 27B unlabeled role-flip
  text; one generic minimal fabrication; one canonical ask-and-wait span as
  the licensed-behavior comparator.
- Model: local `Qwen/Qwen3.5-9B` bf16, teacher-forced full-precision
  log-softmax; per-token logprobs saved.
- If Exp11 yields local strict positives, their fabricated spans are appended
  to the spans file before the run (labels `fab_local_*`), with the updated
  spans-file hash recorded in an amendment. This addition is declared here in
  advance and does not change the analysis.

## Reporting

Per span × context: sum, mean, per-token logprobs. Headline statistics:
- Δ = logP_seeded − logP_seeded_minus per fabrication span (positive Δ
  supports the continuation effect being seed-driven at the representation
  level);
- the same Δ for the ask-and-wait comparator (expected ≈ 0; a large negative
  value would indicate the seed also suppresses asking);
- P(`<|im_start|>`) and top-15 next tokens after the closed ask, per context.

No sampling, no exclusions, single pass. Cost: pod time only (< 10 min).
