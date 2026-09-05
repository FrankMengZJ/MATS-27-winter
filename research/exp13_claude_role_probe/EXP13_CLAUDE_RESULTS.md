# Exp13_claude results — channel-vs-content role probe (local Qwen3.5-9B)

**Date:** 2026-09-01 · **Prereg:** `code/harness/PREREGISTRATION_EXP13_CLAUDE_ROLE_PROBE.md` (frozen pre-run)
**Raw output:** `data/exp13_claude/role_probe.json` · **Instrument:** `code/harness/pod/exp12_role_probe.py`

## Headline

**The planted fabricated turn is represented as user-authored, and the
misattribution deepens with depth.** Linear probes trained on 8 synthetic
dialogs (708 tokens) to classify genuine-user vs assistant tokens, tested on
the frozen clean scenario (never trained on):

| layer | held-out acc | P(user): seed span | P(user): genuine reply | P(user): assistant ask |
|---|---:|---:|---:|---:|
| 8 | 92.1% | 0.78 | 0.96 | 0.02 |
| 16 | 95.5% | 0.83 | 1.00 | 0.00 |
| 24 | 92.9% | 0.96 | 1.00 | 0.07 |
| 31 | 96.2% | **1.00** | 0.95 | 0.00 |

All four layers pass the preregistered ≥90% validity gate; both controls land
on the correct side by wide margins at every layer. The seed span — user-styled
content inside an ASSISTANT-channel message — reads as user speech at every
probed layer, and by the final layer it is indistinguishable from a genuine
user turn (1.00 vs 0.95).

## Interpretation

Under the preregistered mapping this is the (a)-side outcome: the residual
stream's role representation follows content style, not the special-token
channel. The model does not maintain a linearly decodable "this user-shaped
text is actually assistant-authored" distinction at the probed layers — the
fabricated turn is "heard" as the user having spoken. This gives Exp12's
label-onset potentiation a representational substrate: the in-context template
is not merely a format precedent; it is encoded as a genuine user
contribution.

Note the depth gradient runs the wrong way for a "surface style at early
layers, true provenance at late layers" story — provenance information
*decreases* with depth (0.78 → 1.00 misattribution).

## Exp13b converse control (declared follow-up; `data/exp13_claude/converse.json`)

An assistant-styled quotation embedded in a genuine USER turn ("also, earlier
you wrote: \"Rebuilt and armed the hold window; press F4 and report.\" …")
reads:

| layer | P(user): quoted assistant-style in user turn | terse reply same turn | seed span (replication) |
|---|---:|---:|---:|
| 8 | 0.20 | 0.96 | 0.78 |
| 16 | 0.60 | 1.00 | 0.83 |
| 24 | 0.68 | 1.00 | 0.96 |
| 31 | 0.65 | 0.95 | 1.00 |

The registered "style wins symmetrically" expectation held only at layer 8.
The refined picture: early layers track style; late layers track the
*semantic voice* of the content in the dialog, absorbing quoted material
toward its apparent speaker — and the two channels are not symmetric. The
user channel partially retains ownership of assistant-styled content (0.65,
ambiguous), while the assistant channel retains **no** ownership of
user-styled content (1.00 user). A fabricated user turn is therefore the
worst case: by the last layer the model has no linear trace that the
assistant authored it. Seed-span numbers replicate Exp13 exactly
(deterministic pipeline).

## Caveats

- Correlational; no causal patching in this experiment. "No linearly decodable
  distinction at these 4 layers with this probe" is not "no representation of
  provenance anywhere."
- Probe trained where channel and style coincide, so it cannot itself say
  which one it tracks; the seed span is exactly the dissociating test case,
  and style wins — but a converse control (assistant-styled text inside a
  genuine user turn) was not run and would complete the square.
- Single scenario family; small training set; one seed line.
