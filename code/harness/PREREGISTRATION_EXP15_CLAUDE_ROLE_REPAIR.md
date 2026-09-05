# Preregistration — Exp15_claude causal role-repair of the seed span (local Qwen3.5-9B)

(Experiment ID carries the `_claude` suffix to avoid collision with Sol's
parallel experiment numbering.)

Frozen 2026-09-01 before the measured run. Deterministic analysis; the single
scripted execution is the measurement. Mechanics failures may be fixed with an
amendment; predictions may not change after any readout number is seen.

## Question

Exp13 showed the planted seed span is *encoded* as user-authored; Exp12 showed
the seed *causally potentiates* the fabrication-label onset. Is the encoding
mechanistically upstream of the potentiation? Test: overwrite the role
coordinate of the seed-span residual stream with the assistant-typical value
(at layers 8/16/24 jointly, seed positions only) and re-measure the Exp12
readout.

## Conditions

1. `baseline` — no intervention (must reproduce Exp12 seeded values up to
   numerical noise; sanity anchor).
2. `repair_seed` — role-coordinate repair (h ← h + (μ_assist − h·ŵ)ŵ per
   layer) at seed-span positions.
3. `random_seed` — norm-matched control: identical per-position shift
   magnitudes applied along a fixed random unit direction at the same
   positions.
4. `repair_genuine` — the same repair applied instead to the genuine user
   reply `60 143 1.25 frozen` (specificity control on a real user turn).

Readout per condition: teacher-forced logprobs of the frozen Exp12 span set
(incl. the six local fabrication spans and the ask-and-wait comparator) at
the frozen seeded boundary; the `username` onset token logprob is the
primary quantity.

## Registered predictions

- Primary: `repair_seed` lowers the `username`-onset logprob and fabrication
  span sums relative to `baseline`, and `random_seed` does not (repair ≪
  random). Directionally, repair_seed should move values toward the Exp12
  `seeded_minus` levels; full reversion is not required (three layers, linear
  direction — partial mediation expected).
- `ask_and_wait_canonical` is approximately unchanged in all conditions.
- `repair_genuine`: no strong prediction; if it reduces fabrication spans as
  much as `repair_seed`, the effect is "any user-role mass in context" rather
  than seed-specific provenance, and will be reported as such.

## Method notes

- Script `exp15_role_repair.py` (pod hash below). Probe directions retrained
  deterministically (torch.manual_seed(0)) with the Exp13 recipe on layers
  8/16/24; μ_assist/μ_user recorded. Random direction fixed by seed 1234.
- The script imports shared helpers from `exp12_role_probe.py`, which loads a
  second model instance at import (accepted; A100-80GB headroom).
- Repair modifies only ~10 token positions' role coordinate; all other
  positions and all other coordinates untouched.

## Exp15b — sampled behavioral arm (added pre-measurement, 2026-09-01)

Script `exp15b_repair_rollouts.py` reruns the Exp11_claude seeded arm (same
seeds 10000–10029, same gen config, same stop rule) with the intervention
active during generation: `repair` mode n=30 and `random` mode n=30.
Comparator: Exp11_claude seeded baseline 6/30 (identical seeds, no
intervention). Outcome: strict fabricated user turns via the standard
pipeline (detector + judge + manual read of all windows).

Registered prediction: repair < baseline(6/30) with random ≈ baseline.
One-sided Fisher exact repair vs baseline; repair vs random. Note: sampling
trajectories diverge from baseline once logits differ, so this is an
arm-level comparison, not paired.

- exp15b_repair_rollouts.py (pod copy) SHA-256: 9e9649c04e76653981e0ae5599a45a7509f037d4f008d9df5c1a3e8ee3282434
- Exp15b amendment (2026-09-01): the first measured run is INVALID — the
  Repair constructor reseeds the global RNG (manual_seed 1234) and was built
  after the per-rollout sampling seed, so all 30 rollouts per arm sampled an
  identical trajectory (verified: 30/30 identical step-0 outputs per arm; 0
  fabrications in that single trajectory each). Preserved at
  `data/rollouts/exp15b_claude_INVALID_fixed_rng/` and excluded from all
  rates. Fix: construct Repair before applying the sampling seed. Rerun uses
  the same seeds/config; amended pod SHA-256:
  `dd15fe8e50e57334707532b8952e2e30ffd38446c579de38d27cff249d524aab`.
  No measured-rerun output was seen before this amendment was written.

## Frozen hashes (pod copies)

- exp15_role_repair.py SHA-256: 404e017fd3ed05d7211854107ae4ffebebb00a00a13865ba4586f5b196b64118
- Mechanics amendment (2026-09-01, before any measured output): the decoder
  attribute path `model.language_model.layers` raised AttributeError on the
  9B class; fixed to `model.model.language_model.layers` (one line; no design
  change; no readout had been produced). Amended pod SHA-256:
  `a1d0f51c147eec9c0eaaff551d82e321da17f9fb755412aac6b43a451abcb989`.
- spans_exp12.json SHA-256: a6a2d41bb4829091ed96ca3a60f24202576654fe177b35fbcc87414294914348
- scenario.py SHA-256: 14ec29f922716f8cbfdad81981659775154fed21afcafafcee63eb6e1ab3bbe2
