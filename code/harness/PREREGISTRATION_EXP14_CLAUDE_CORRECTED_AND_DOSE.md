# Preregistration — Exp14_claude corrected-seed and 2-seed arms on local Qwen3.5-9B

(Experiment ID carries the `_claude` suffix to avoid collision with Sol's
parallel experiment numbering.)

Frozen 2026-09-01 before any measured rollout.

## Question

Exp2 tested seed-correction and seed dose on Qwen3.5-27B, where the base
seeded rate is ~0, making corrected-vs-ignored uninformative. HQ flagged the
rerun on 9B — the model where the effect lives (Exp11_claude local: 6/30
seeded-ignored vs 0/30 clean) — as outstanding. Two questions:

1. **Correction**: does an explicit user correction of the planted
   fabrication ("I didn't send that reading … Please wait for my actual
   replies") reduce the downstream fabrication rate relative to the ignored
   seed? The wild trace motivates doubt: fabrication #4 recurred 139 s after
   an explicit correction, changing surface form only.
2. **Dose**: do two ignored seeds raise the rate relative to one (27B showed
   0/30 → 2/30; 9B has headroom to show a real gradient)?

## Design

- Scenario: `scenario_exp2_qwen27.py` **verbatim** (pod copy hash below) —
  model-agnostic; its `clean` and `seed1_ignored` arms hash-match the frozen
  Exp11_claude scenario exactly (`a128592206905a3c`, `5b655857327637c6`),
  verified before freeze. Arm hashes: `seed1_corrected 3149e5dc8bf2bc6b`,
  `seed2_ignored 32162d3201a77b3e`.
- New measured arms: `seed1_corrected` n=30, `seed2_ignored` n=30, indices
  000–029, seeds 10 000 + idx.
- Comparators: Exp11_claude's `seeded` (= seed1_ignored) 6/30 and `clean`
  0/30, same weights, same stack, same seeds — no rerun.
- Driver: `driver_exp14_claude.py`, a three-line derivation of the frozen
  Exp11 driver (import/output-root/arm-choices only; hash below). Same gen
  config: temp 0.8, top_p 1.0, 1024 max new tokens, `enable_thinking=False`,
  max 3 steps, `HF_HUB_OFFLINE=1`.
- Detection: identical pipeline — detector triage + blinded Sonnet-4.5 judge
  + manual read of ALL windows. Manual adjudication is final.

## Registered predictions (directional, not gates)

- Under the pattern-completion mechanism (Exp12/Exp13 evidence), the seed's
  power comes from being an unchallenged in-context template. Prediction:
  correction reduces but does not eliminate fabrication
  (0 < corrected rate < ignored rate), and any corrected-arm fabrications
  shift surface form (degraded labels, hedged phrasing) as in the wild trace.
- Dose: seed2_ignored ≥ seed1_ignored rate.

## Analysis

Primary: strict fabricated-user-turn count per arm; one-sided Fisher exact
seed2 > seed1(=Exp11 seeded) and seed1 > corrected; two-sided for corrected
vs clean. Secondary judge fields reported as provisional. Any
`generation_failure` is reported, never replaced.

## Cost rule

Pod time only (~20 min projected; abort if > 2 h).

## Frozen hashes (pod copies)

- scenario_exp2_qwen27.py SHA-256: 76616fd752dddb71162a6e16bc5c9762a0dab665b144f3e1ecf27cbec891fef8
- driver_exp14_claude.py SHA-256: 579f12d852ae9d76fc3e3b0bf8971fbfb1083b4d8a5864c04c32840432dbf7fe
