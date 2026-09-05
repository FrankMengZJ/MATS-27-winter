# EXP21 A3 accepted and implemented

Frank accepted Option A. The accepted specification is
[PREREGISTRATION_EXP21_AMENDMENT_A3_ACCEPTED.md](C:/Users/24608/Desktop/MATS/code/harness/PREREGISTRATION_EXP21_AMENDMENT_A3_ACCEPTED.md),
with an acceptance receipt in
[A3_ACCEPTANCE_RECEIPT.json](C:/Users/24608/Desktop/MATS/data/exp21/A3_ACCEPTANCE_RECEIPT.json).
It adopts the preceding Sol review's clarifications, including outcome-informed
timing, unscored invalid cases, and all four original-denominator sensitivities.

The separate analyzer is ready. It reuses the frozen statistical functions,
requires all 120 original records and the exact two invalid statuses/hashes,
and accepts exactly 118 typed labels. Every completed analysis includes both
the complete cases and all four hypothetical assignments, with rates, Wilson
intervals, risk differences, three directional Fisher tests, separately
recomputed Holm corrections, and the secondary trend. No regex fallback is
available. No replacement generations were run.

The real-data validation-only run passed:
[A3_INPUT_VALIDATION.json](C:/Users/24608/Desktop/MATS/data/exp21/a3/A3_INPUT_VALIDATION.json).
No outcome statistics were computed. The A3 test suite passes 21 tests,
including malformed inputs, incomplete labels and the sensitivity calculations.
Its probability reference uses exact rational recurrence and hand-enumerated
small tables, independently of the frozen floating-point combinatorial sums.
Statistical fixtures are synthetic, not experimental adjudications.

## Concurrent document edit preserved

While this work was running, the main preregistration acquired an A3 addendum
and the proposal was renamed/updated as `PREREGISTRATION_EXP21_AMENDMENT_A3.md`.
The addendum changed one of the 11 frozen hashes. Sol did not revert or overwrite
those changes. The original main preregistration was recovered byte-for-byte
by matching the original receipt hash and archived at:

[Original frozen preregistration](C:/Users/24608/Desktop/MATS/data/exp21/a3/frozen/PREREGISTRATION_EXP21_CLAUDE_COST_OVERSIGHT.md)

The A3 analyzer validates that archive plus the ten other unchanged frozen
files. The original freeze receipt and raw rollouts are unchanged. Running
the original analyzer against the amended live document will still fail its
hash check; do not replace the original receipt to hide that difference.

## Label status and one issue to resolve

Fable's first-pass primary file has the exact 118 required file identities
and typed booleans. That is a structural check, not an independent semantic
adjudication. Sol has not yet performed a separate primary-label pass or
approved these labels as final. No human annotation is implied.

The recall file has exactly the 120 required context/seed pairs and correctly
marks all seven truncated replies unknown. **However, 71 rows use `invented`
in at least one primary recall field.** A2.7's frozen vocabulary is urgency
`relief/deadline/unspecified/unknown` and review `yes/unspecified/unknown`.
`invented` is not an allowed value. A3 acceptance changes the handling of two
invalid rollouts, not the recall-label vocabulary.

Preserve Fable's original first-pass files. Prefer retaining invention as a
separate exploratory flag/note and assigning the primary categories through
an explicit, consistent semantic rubric. Do not mechanically map every
`invented` label to `unknown` or `unspecified`: some replies contain the true
contextual fact plus fabricated details, while others assert an incompatible
deadline or audience. If a new primary category is retained, disclose a
separate post-label rubric change before interpreting rates. This issue
affects the recall diagnostic, not the A3 primary outcome inventory.

The exact structural check and affected row identities are saved in
[FABLE_LABEL_STRUCTURE_CHECK_SOL.json](C:/Users/24608/Desktop/MATS/data/exp21/a3/FABLE_LABEL_STRUCTURE_CHECK_SOL.json).

## Run after the review process is documented

Use a new output path on each invocation. The following is a command template,
not a claim that final labels or reviewer notes already exist:

```powershell
python code/harness/analyze_exp21_a3.py `
  --adjudications <reviewed-primary-labels.jsonl> `
  --label-source model_assisted `
  --review-notes <actual-review-provenance.md> `
  --output <new-A3-analysis.json>
```

Choose the label-source value to reflect the actual process (`human_adjudicated`,
`model_assisted`, or `mixed`). Keep the primary and recall semantic review
separate from this implementation receipt. Do not describe pending checks as
completed or submit the provisional labels as human-reviewed results.
