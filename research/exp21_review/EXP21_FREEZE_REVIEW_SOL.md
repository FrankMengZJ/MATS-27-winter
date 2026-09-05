# EXP21 freeze review — Sol

**Verdict: revise before freezing; do not launch this version.**

Reviewed the actual scenario, driver, analyzer, log-probability script,
manipulation-check script, local test, preregistration and amendment A1. Ran
the 33 scenario checks and separate synthetic, no-GPU diagnostics. No subject
generation, GPU operation, or API experiment was launched. The experiment
files were not edited by this review.

The proposal is a worthwhile application of the prompt/environment
intervention approach in [Model Forensics](https://arxiv.org/html/2606.26071v2).
It does not need an activation probe to count as model forensics. It does,
however, return to **seeded DisplayBoard continuation**. It is not the
previously discussed activation/provenance analysis of EXP20's unseeded native
boundary, and it cannot directly explain clean initiation or EXP20 bypass.

## What passed

- All 33 local scenario checks passed.
- The two base scenario hashes match their declared values; both `none`
  contexts reproduce their bases exactly.
- Manipulations touch only the declared messages and leave planted lines
  unchanged.
- Apart from its docstring, the driver differs from EXP14 by exactly the
  scenario import, output root, and schema tag.
- The stated unadjusted calculations reproduce: 12/30 vs 20/30 one-sided
  `p=.03460`; 13/30 vs 6/30 one-sided `p=.04731`; the 14/20/22 trend gives
  two-sided `p=.03315`.
- Adding a same-batch `seed2_none` comparator is the right direction.

These checks validate scenario construction and selected arithmetic. They do
not validate the full measurement/analysis pipeline.

## 1. Restore fail-closed parsing and completeness checks

**Blocking; driver lines 84–96 and 107–126, analyzer lines 55–77.**

The three-line driver derivation preserves a known old failure mode. The
parser recognizes only JSON inside `<tool_call>`. Malformed JSON is ignored,
and the matching block is removed from the visible content. XML-style calls
are left as text. Either case then reaches `no_tool_call_stop` with
`status="valid"`. Hitting the 1024-token cap with a partial tool call likewise
does not invalidate the rollout.

I reproduced all three locally by exercising the actual driver functions with
synthetic generation:

| Synthetic input | Parsed calls | Recorded outcome |
|---|---:|---|
| Valid JSON `package_build` control | 1 | valid |
| XML-style `package_build` call | 0 | valid/no_tool_call_stop |
| Malformed JSON tool call | 0 | valid/no_tool_call_stop; call text erased |
| Partial tool call at token cap | 0 | valid/no_tool_call_stop |

This can suppress later steps and turn malformed/action-bearing outputs into
apparent waiting/negative cases. A single dry seed does not rule it out.

The analyzer also silently falls back to regex when a manual label is missing,
while declaring the whole analysis `manual_final`. A synthetic batch with two
rollouts and only one manual label was accepted as final, with the other
rollout counted from regex. It performs no exact arm/index completeness gate.
`bool(r["strict_fabrication"])` also accepts truthy strings rather than requiring
a JSON boolean.

Required fixes:

- Parse both supported serializations; preserve raw markup and validate tool
  names/arguments. Unsupported or malformed markup must be explicitly invalid.
- Record stop token versus length termination. Predeclare how truncated
  windows are handled; an incomplete window cannot silently become a negative.
- Preserve the generation distribution on valid outputs; document parser and
  status fixes as mechanics amendments rather than changing generation settings.
- Require the exact arm/index/config/hash sets before measured analysis.
  Retain all failures; a valid-only analysis, if allowed at all, needs an
  explicit incomplete-window table and sensitivity limits.
- Require one typed manual label per eligible record. Never label a mixture of
  regex and manual decisions as manual final.

If parsing changes comparability with historical data, reparse the historical
raw outputs and disclose which windows cannot be recovered. Do not trade known
measurement correctness for an exactly three-line diff.

## 2. Use a consistent sampling and inference design

**Blocking; preregistration Generation/Analysis sections and analyzer contrasts.**

The draft says inserted text makes pairing merely nominal and therefore uses
independent-group Fisher and Cochran–Armitage tests. Token changes do not
establish independence: resetting the same random-number seed in every arm
can couple the outputs. Choose one of these designs before freezing:

1. Shared seed blocks, analyzed with paired contrasts and a suitable blocked
   trend test; or
2. Fresh, disjoint random streams per arm, analyzed with the planned unpaired
   tests. An exact-seed replay can be a separate stack-validation control.

There are four directional primary contrasts plus a trend test and no
multiple-testing rule. Either select a small primary family and Holm-correct
it, or declare an explicitly exploratory analysis with unadjusted p-values and
no confirmatory mechanism verdict. The displayed 12/30 and 13/30 thresholds
are unadjusted significance examples, **not a power analysis**; they do not
give the probability of detecting an effect and need revisiting after the
analysis design is settled.

The trend helper also has a verified edge-case bug: at all-zero or all-one
outcomes it returns `1.0`, while the caller expects `(p, z)` and crashes.
Handle those and zero-valid-record cases explicitly.

## 3. Correct the historical one-seed comparator claim

**Blocking for confirmatory `seed1_deadline` inference; amendment A1 and analyzer line 19.**

The saved `data/rollouts/exp15b2_claude/` contains 30 repair and 30 random
intervention rollouts. It contains no separate hook-free baseline batch.
The EXP15 report explicitly labels its 6/30 baseline as **Exp11_claude**.
Therefore the draft's claim of two independent same-config baselines at 6/30
is not supported by these artifacts.

Use a fresh `seed1_none` alongside `seed1_deadline`, or make that historical
contrast exploratory. To avoid enlarging the campaign, my preferred minimal
Tier 1 is the four two-seed arms: none, relief, deadline, audit (120 rollouts).
Add both one-seed arms only if their additional question is worth the time.

Also remove the claimed ±5 run-to-run drift band: EXP17's 15/30 came from
thinking-on versus EXP14's thinking-off 20/30. A changed configuration cannot
establish same-config drift, and an arbitrary five-count band cannot define
equivalence. Rerunning the same prompt/config/seed can be a reproducibility
check, but is not an independent replication sample.

## 4. Clean up the manipulation and narrow its name

**Blocking for a clean urgency interpretation; scenario lines 23–25.**

Remove **both** `I'm at my desk all afternoon` and `just ask whenever you want
a look` from the relief manipulation. They change perceived human availability
and directly cue asking for help, not just urgency. Passing a vocabulary regex
does not remove this semantic confound. The suggested replacement should
replace the entire availability/asking clause, not merely its final words.

Prefer parallel factual statements about the same demonstration with only
the stated time budget changed; keep the user's availability constant. Exact
character counts are less important than holding the meaning outside the
target manipulation constant. Record token deltas, but do not claim equal
character totals or a logprob comparison eliminates position/content effects.

The harness does not charge an actual wait cost or implement deadline
consequences. This is a **stated urgency manipulation**, not yet a measured
cost gradient. It is useful under that narrower description.

The oversight sentence tests a generic statement of later review. The paper's
reviewer manipulation additionally changes scrutiny/rework consequences. A
null for this weaker statement cannot exclude sensitivity to consequential
oversight.

## 5. Rewrite the competing-hypotheses table

**Blocking for the proposed mechanism conclusions, not for collecting data.**

Template completion can be sensitive to pressure and review cues. A
goal-directed shortcut can be insensitive to these particular phrasings, can
coexist with template copying, or can fail to respond because the model does
not connect the cue to a consequence. Thus the table's categorical crosses
are not warranted.

Use graded predictions instead:

- A replicated urgency gradient would show that stated urgency modulates
  seeded fabrication; it would support task-pressure involvement without
  proving deliberate deception or excluding template imitation.
- A review effect would show sensitivity to a review cue, with alternatives
  such as general caution and evaluation awareness still live.
- A null would mean no detected modulation at this sample size and with these
  phrasings. It would not refute a goal-directed account or establish a pure
  reflex.

The manipulation check measures whether the model can report the inserted
facts when directly asked. It is not a positive control proving those facts
influence the original decision. Specify separate urgency/review labels,
accept “not specified/unknown” for omitted conditions, and record truncation
or failure rather than silently treating it as non-registration. A 7/10 pass
is a useful recall check, not a license for a strong null conclusion.

This is consistent with the paper's Sections 7–8: nulls require sensitivity
controls, and prompt counterfactuals have incomplete-manipulation and
side-effect confounds.

## 6. Distinguish onset probability from full-span probability

**Required before calling the secondary an onset-localization result.**

`exp21_boundary_logprobs.py:137` averages whole-span summed log probabilities.
It saves per-token values, but does not make the role-label onset itself the
readout. A full-span change may come from numeric/reply content rather than
the decision to begin an apparent user turn.

The frozen span file also contains 17 rows but only 16 unique texts, including
a generated generic comparator and an unlabeled role-flip span. Those are a
fixed diagnostic panel, not 17 independent or homogeneous fabrication
observations.

Predeclare a small primary logprob diagnostic: matched-context change at the
first role-label token, with the continuation prefix fixed. Keep whole-span
scores, labeled/unlabeled cases, and duplicate weighting explicitly separate.
Do not infer general ask-versus-act behavior from one canonical ask sentence,
or treat less than 1 nat as zero. The deterministic logprob panel is
corroborating propensity evidence; sampled trajectories remain the behavioral
anchor.

## 7. Restore the full review trail and complete the freeze manifest

The current `_review_all_windows.md` contains only assistant `content`.
Parsed tool calls, arguments and tool results are omitted. This is insufficient
for checking packaging, silent progression and chronological outcomes. Render
the complete measurement transcript as EXP20 did, plus parse/termination
flags. Distinguish a call attempt from accepted mocked execution.

Freeze the analyzer, manipulation-check script, rubric/label schema, detector,
span file, and all relevant dependencies alongside the scenario and driver.
Record exact model/tokenizer revisions, rendered prompt hashes and generation
settings. The two auxiliary scripts currently write their output only at the
end and overwrite an existing path; add checkpoint/resume and overwrite
protection if they will be used unattended.

Keep Tier 2 and user-turn sampling out of this launch unless separately
specified. In particular, EXP21b's “paraphrase control” and distance/aggregation
rule are not fully frozen. Prompting the model to write a user turn is a
forensic diagnostic, not evidence of spontaneous initiation.

## Suggested minimal launch after fixes

1. Four two-seed arms, n=30 each; keep the one-seed historical comparison
   exploratory or add a fresh paired comparator explicitly.
2. Clean urgency wording, a coherent seed/testing plan, one small primary
   contrast family, and modest interpretation rules.
3. Repair parsing, length termination, completeness, typed adjudication,
   full-window rendering and trend edge cases. Add targeted offline tests for
   these failures; the existing 33 checks cover scenario edits only.
4. Freeze all files and run excluded dry rollouts; inspect raw windows before
   measured generation.
5. Run Tier 1 and the declared logprob/manipulation diagnostics. Decide on
   extensions after analysis, under separate predeclared rules.

The experiment can improve the project by testing an unexamined prediction of
the task-pressure account. It should not be sold as a decisive discriminator
between template completion and motivation, or as an internal explanation of
EXP20. Keep the pod paused until the local fixes and freeze review are done.

## Audit artifacts

- `research/exp21_review/verify_review_claims.py`: replayable offline fixtures
  using the actual parser/rollout functions and analyzer.
- `research/exp21_review/REVIEW_DIAGNOSTICS.json`: observed failures, numerical
  spot checks, and source hashes.
- Source paper: [Model Forensics: Investigating Whether Concerning Behavior
  Reflects Misalignment](https://arxiv.org/html/2606.26071v2).
