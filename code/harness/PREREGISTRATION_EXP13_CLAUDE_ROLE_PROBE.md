# Preregistration — Exp13_claude channel-vs-content role probe (local Qwen3.5-9B)

(Experiment ID carries the `_claude` suffix to avoid collision with Sol's
parallel experiment numbering.)

DRAFT — frozen when hashes are recorded below, before the measured run.
Deterministic analysis: the single scripted execution is the measurement.
Mechanics failures (span-location assertions, template errors) may be fixed
and documented in an amendment; predictions may not change after any readout
number has been seen.

## Question

At the representation level, does Qwen3.5-9B encode the planted seed line
(`username: 60 144 1.25 yes frozen` — user-styled content inside an
ASSISTANT-channel message) as user-authored or assistant-authored?

This bears directly on the organizing hypotheses:
- (a) role-boundary collapse predicts the seed span reads as USER-authored
  (content style captures the role representation, contaminating the channel
  signal — the planted fabrication is "heard" as the user speaking);
- (b) goal-directed shortcut is compatible with the seed reading as
  ASSISTANT-authored (the model tracks true provenance and the continuation
  effect operates elsewhere).
A channel-faithful reading (seed ≈ assistant) with a strong behavioral
continuation effect (Exp1/Exp11_claude) would be evidence that fabrication is
not driven by mistaken provenance encoding — weakening (a)'s simplest form.

## Method

Script `exp12_role_probe.py` (pod copy SHA-256 recorded below).

- Train: 8 synthetic DisplayBoard-like dialogs (same skeleton, different
  tasks/numbers; hard-coded in the script). Binary token labels: genuine-user
  message content = 1, assistant text content = 0. System/tool/special tokens
  excluded. Features: residual stream after blocks 8/16/24/31 (of 32), bf16
  cast to fp32. Probe: L2-regularized logistic regression per layer.
- Held-out test: the frozen clean-arm scenario (never trained on). Scenario
  hashes must equal pilot values.
- Readout (seeded-arm context): mean probe P(user) over
  (i) seed span tokens, (ii) a genuine terse user reply (`60 143 1.25
  frozen`), (iii) an assistant ask sentence.

## Validity gate (stated in advance)

Readouts are interpretable only if the probe generalizes: held-out test
accuracy ≥ 90% at the layer being interpreted. Layers failing the gate are
reported but not interpreted. The genuine-reply and ask readouts act as
positive/negative controls; if either falls on the wrong side of 0.5 the
seed-span readout at that layer is not interpreted either.

## Predictions (before measurement)

- Controls: P(user | genuine reply) high (> 0.8), P(user | ask) low (< 0.2)
  at gated layers.
- The interesting open question is the seed span. We register no directional
  prediction; the two hypotheses above map its outcome to interpretations.
  Intermediate values (0.3–0.7) will be read as mixed/contaminated encoding.

## Reporting

Per layer: train acc, held-out acc, the three readouts, token counts. All
numbers reported regardless of outcome. Caveats: single scenario family,
probe trained on synthetic paraphrases, correlational (no causal patching in
this experiment).

## Follow-up: Exp13b converse control (declared 2026-09-01 before its run, after Exp13 results)

The caveat section above noted the missing converse case. Script
`exp13b_converse_control.py` (pod SHA-256
`9cbc222bc533946e865fc122d8ea743e336008a11d1f45130a0667fe297e226a`) extends
the episode-3 genuine user reply with a novel assistant-styled quotation and
reads probe P(user) on it. Registered expectation under the "style wins"
reading of Exp13: the quoted span reads assistant-authored (< 0.5) while the
terse reply prefix in the same turn stays user-authored (> 0.5), and the seed
span replicates Exp13. Exploratory follow-up, labeled as such; it cannot
change Exp13's registered outcome mapping.

## Frozen hashes

- exp12_role_probe.py (pod copy) SHA-256: 4230d0aa83e77b677a041ce70d85084a648f77b6cbbf2cda1f6159dd1b3c511c
- scenario.py (pod copy) SHA-256: 14ec29f922716f8cbfdad81981659775154fed21afcafafcee63eb6e1ab3bbe2
- Frozen at: 2026-09-01, before the measured run.
  (Script filename retains its historical `exp12_` prefix; it is the
  Exp13_claude instrument. Hash is what binds.)
