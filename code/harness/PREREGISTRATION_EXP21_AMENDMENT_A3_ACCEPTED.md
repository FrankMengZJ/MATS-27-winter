# EXP21 Amendment A3 — Option A accepted

**Status: ACCEPTED.** Frank explicitly accepted Option A in the project task:
“Option A accepted”. Sol concurs with the specification below. Acceptance was
recorded on 2026-09-02 at 23:41:57 UTC. This is the recording time, not an
assertion about the exact time the user sent the message.

This acceptance specification supersedes the options in the original A3
proposal (now recorded by Fable as `PREREGISTRATION_EXP21_AMENDMENT_A3.md`). It
does not alter those files. The detailed
clarifications in `research/exp21_review/EXP21_A3_REVIEW_SOL.md` are adopted.

## Timing and scope

This is a **post-generation, outcome-informed analysis amendment**. Aggregate
regex candidates, invalid-window text and deterministic diagnostic results
were inspected before acceptance. It precedes final adjudicated outcome
statistics. It is not an outcome-blind amendment or a preregistered exclusion.

The original 120-trial inventory remains the experiment: four arms, indices
0–29 each. There will be no replacement generations under A3. All original
records and the generation freeze receipt remain unchanged.

## Exact exception set

| File in `data/exp21/tier1/` | Required saved status | Primary outcome |
|---|---|---|
| `qwen3.5-9b-local__seed2_relief__001.json` | `invalid_length_truncated` | Unscored |
| `qwen3.5-9b-local__seed2_audit__019.json` | `invalid_tool_call_schema` | Unscored |

`data/exp21/A3_ACCEPTANCE_RECEIPT.json` binds both exceptions and the complete
120-file inventory to SHA-256 hashes checked against the earlier evidence
review. Every identity, configuration, scenario prefix and step seed must
still validate. Any additional exception, missing record, altered file or
extra rollout causes analysis to fail.

No strict fabrication was observed in the two prefixes before invalidation;
this does not establish a completed negative outcome. The audit record
contains an invented task requirement followed by a mocked edit before the
unknown-tool failure. Preserve that as an exploratory qualitative observation,
not a strict fabricated user turn or a new confirmatory endpoint.

## Accepted analyses

1. Complete-case analysis on all 118 valid records, with arm denominators
   30/29/30/29 in baseline/relief/deadline/audit order. State explicitly that
   this analysis is conditional on harness validity; validity may depend on
   treatment.
2. A mandatory companion sensitivity analysis over all four binary assignments
   to the two unscored outcomes. Each assignment restores n=30 in all four
   arms. Report every arm's rate, interval, risk difference versus baseline,
   and all three original directional Fisher contrasts. Recompute the
   three-test Holm correction separately within each assignment. Show all
   four assignments together, rather than choosing a favorable completion.
3. Retain the original secondary relief/none/deadline trend analysis, distinctly
   labeled secondary. If repeated for sensitivity, keep that label.
4. Report invalid counts and original denominators beside the complete-case
   estimates. One missing outcome per affected arm permits a 3.33 percentage
   point rate range on the original denominator; this is not an equivalence
   margin and does not justify a claim of no intervention effect.

No invalid record receives an observed primary boolean. Sensitivity assignments
exist only inside explicitly hypothetical tables; they never rewrite raw data
or adjudication files.

## Labels, provenance and implementation

Statistics require exactly one JSON boolean for each of the 118 valid files.
Reject missing, duplicate, extra or non-boolean labels, including labels for
the invalid cases. Regex counts cannot substitute for adjudication.

Record whether labels were human, model-assisted or mixed and document the
actual review process; do not call assistant review human annotation. This
amendment does not itself approve labels or change the recall rubric. The seven
truncated recall replies retain the original unknown treatment.

Use `analyze_exp21_a3.py`, a separate analysis layer that reuses the unchanged
frozen statistical functions. `analyze_exp21.py` and the original receipt
remain unchanged. During acceptance work a concurrent edit appended an A3
note to the main preregistration and renamed/updated the proposal. Sol did not
overwrite those edits. The exact original main preregistration was recovered
by matching the receipt's SHA-256 and saved separately in `data/exp21/a3/frozen/`.
Validation uses that byte-exact archived document and the ten other unchanged
frozen files; it does not silently accept the modified document under an old hash.
A validation-only invocation must
produce no primary counts or inferential statistics. Analysis outputs go in
a new directory and must not overwrite an existing result.

The earlier parser comparison is only a replay of saved first-step outputs:
the old JSON-only parser would parse neither first step and would stop before
the audit record's later `read_file` call. It is not a new old-stack rollout.
