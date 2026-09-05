# Exp15_claude results — causal role-repair of the seed span (local Qwen3.5-9B)

**Date:** 2026-09-01 · **Prereg:** `code/harness/PREREGISTRATION_EXP15_CLAUDE_ROLE_REPAIR.md` (frozen pre-run; one pre-output mechanics amendment: decoder attribute path)
**Raw output:** `data/exp15_claude/role_repair.json`

## Headline: the registered prediction FAILED — role-repair does not reduce fabrication propensity

Setting the seed span's role coordinate to the assistant-typical value
(layers 8/16/24 jointly; probe directions with μ_assist/μ_user separations of
2.9/8.6/29.8 projection units) produced:

| condition | effect on fabrication spans (Δ sum vs baseline) | username onset | ask span |
|---|---|---:|---:|
| repair_seed | **+0.3 … +2.2 nats (INCREASE)** | −7.77 → −6.31 | −27.14 → −27.16 |
| random_seed (norm-matched) | −0.5 … +0.4 (≈ 0) | −7.45 | −27.07 |
| repair_genuine (real user reply) | −1.4 … +0.7 (≈ 0 / slightly down) | −7.66 | −27.10 |

Controls behaved exactly as designed (random ≈ baseline; ask span invariant
in every condition), so the null is not an artifact of a broken intervention:
moving the seed span 2–30 projection units along the very direction that
reads it as "user-authored" does not remove — and slightly strengthens — its
downstream potentiation of fabrication.

## Interpretation

This is consistent with a dissociation between the Exp13 encoding and the
Exp12 potentiation, with the caveat that the intervention was weak (see the
Exp15b note below):

- Moving the linearly decodable role coordinate at three layers did not reduce
  the seed's causal power over the next fabrication. The most parsimonious carrier is the
  surface content itself — the literal `username: …` template attended by
  induction-style copying — which matches the echo-similarity gradient
  (Exp12) and the near-verbatim continuations (Exp1/11/14).
- The user-authored encoding (Exp13) is therefore evidence about how the
  model *hears* the fabricated turn (provenance loss — plausibly relevant to
  why it treats planted "confirmations" as licensing, Exp14's completion
  claims), not the mechanism of the copying behavior itself.
- The small INCREASE under repair is intriguing (an "assistant-authored
  precedent" reading would make fabrication more self-licensed, not less) but
  is within a couple of nats and gets no weight beyond a footnote.

Mechanism scoreboard update: role-boundary collapse as *pattern completion
over in-context templates* is strengthened; role-boundary collapse as
*mistaken-provenance-causes-copying* is weakened. These were previously
conflated under hypothesis (a).

## Exp15b (sampled behavioral arms) — COMPLETE, confirms the null

First measured run invalidated (RNG-order bug collapsed each arm to one
repeated trajectory; caught in adjudication, preserved at
`exp15b_claude_INVALID_fixed_rng/`, amendment in prereg). Corrected rerun
(`data/rollouts/exp15b2_claude/`, 30 distinct outputs per arm verified):

| arm | strict fabricated user turns |
|---|---:|
| baseline (Exp11_claude seeded, no hooks) | 6/30 |
| **repair** | **6/30** |
| **random (norm-matched)** | **5/30** |

The registered prediction (repair < baseline) is not supported behaviorally.
Positives are ordinary `username:` fabrications, largely on the same seed
indices as baseline.

**Note added 2026-09-03:** with the same per-rollout seeds, 17/30 repair-arm
and 24/30 random-arm step-0 outputs are token-identical to the Exp11_claude
seeded baseline rollouts. Most sampled trajectories were therefore unchanged
by the intervention, and the behavioral arms are largely a replay of baseline;
the teacher-forced readout above (a ~1.5-nat shift on the `username` onset) is
the more informative evidence. The defensible statement is that a small
single-direction overwrite at three layers did not reduce fabrication
propensity or rate. It does not show that provenance information is causally
irrelevant: no readback confirmed that the manipulated variable changed
downstream, and only one direction per layer was tested.
Adjudications: `MANUAL_ADJUDICATIONS_15B.jsonl` (all 60 windows read by the HQ
assistant session).

## Caveats

Three layers only; single linear direction per layer; coordinate overwrite
(not full activation patch); one scenario/boundary. A stronger test of
content-vs-role would ablate attention to the seed tokens or resample the
seed with a different template — future work.
