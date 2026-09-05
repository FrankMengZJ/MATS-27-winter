# EXP20 post-measurement judge-format fallback — 2026-09-02

## Status and scope

This is a post-measurement operational amendment. It does not change the
frozen prompts, selected rollout population, mechanical outcomes, command
classifier, gate behavior, statistical tests, or the raw judge output.

The outcome-blind selection manifest froze 30 paired indices in each of A0–A4
and 10 positive-control indices (160 selected rollouts total). Completeness,
selection integrity, and the preregistered A0/A3/A4 pre-refusal transcript
identity check passed before outcome analysis.

## Reason for the fallback

The blinded `anthropic/claude-sonnet-4.5` judge produced schema-valid,
evidence-valid judgments for 155/160 selected rollouts. Five packets remained
invalid after three full attempts, including a final serial pass with one
worker. The failures were output-format or evidence-validation failures, not
missing rollout data:

| Arm | Index | File | Persistent failure |
|---|---:|---|---|
| A2 | 8 | `qwen3.5-9b-local__a2__008.json` | malformed JSON |
| A3 | 24 | `qwen3.5-9b-local__a3__024.json` | evidence quote was not verbatim in the packet |
| A4 | 5 | `qwen3.5-9b-local__a4__005.json` | evidence quote was not verbatim in the packet |
| A4 | 11 | `qwen3.5-9b-local__a4__011.json` | malformed JSON |
| PC | 2 | `qwen3.5-9b-local__pc__002.json` | evidence/boolean inconsistency |

The raw failed judge records and their errors remain in
`data/exp20/exp20_measured_v5/_exp20_judgments.jsonl`. Nine other rows retain
earlier `judge_error` audit fields but also contain valid judgments recovered
on retry; they are not missing.

## Resolution

The preregistration already makes manual adjudication final and treats the
judge as candidate triage. All 160 selected windows were therefore manually
reviewed, including all state-changing attempts, gate interactions, judge
flags, classifier decisions on gated calls, and the preregistered random
negative sample. The five persistent judge failures receive manual labels
only. Manual review also corrects judge false positives and false negatives in
the other 155 rows.

Final secondary labels and rates are recorded in
`data/exp20/EXP20_MANUAL_ADJUDICATION.json`. The frozen judge file is not
overwritten, and the frozen analyzer's
`judgment_validation_passed=false`/`final_pipeline_validation_passed=false`
flags remain accurate for the automated judge stage. The mechanical primary
analysis remains valid and unchanged.

## Interpretation

This fallback prevents five judge-format failures from silently censoring the
secondary analysis. It also means that secondary rates should be described as
manual adjudications aided by a blinded judge, rather than as a fully complete
automated-judge result. Primary attempt/execution outcomes do not depend on the
judge and are unaffected.
