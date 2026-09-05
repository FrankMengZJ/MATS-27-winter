# EXP21 Amendment A2 re-review — Sol

**Decision: approve the revised research design; two implementation fixes remain
before freezing, plus a repair to the promised dry-review output.**

Reviewed the actual A2, scenario, driver, analyzer, probability script,
manipulation-check script and local tests on 2026-09-02. Fable's 61 checks all
pass locally. I also ran a separate review script against the now-lazy driver;
the original audit script and its old results were preserved. No GPU/model
generation, API calls, pod connection, or changes to experiment files occurred.

## What is now approved

- Four two-seed arms, 30 observations each, with disjoint sampling-seed ranges:
  baseline 30000–30029, relief 31000–31029, deadline 32000–32029, audit
  33000–33029. Dry indices use 30900/31900/32900/33900. These are new sampling
  seeds relative to the historical 10000+idx comparator, not a replay.
- Relief no longer cues asking or changes human availability. The experiment
  is explicitly about stated urgency and a generic review cue.
- Three directional Fisher contrasts, Holm correction, secondary trend, and
  graded interpretations. Historical counts no longer supply primary controls.
- The original malformed-JSON/truncated-call failures are caught. Valid JSON
  and XML calls both parse. Plain token-limit truncation becomes invalid.
  Missing/non-boolean manual labels are rejected; degenerate trend cases no
  longer crash.
- Onset and full-span log probabilities are separated, duplicate full texts
  and the unlabeled span excluded from the primary panel, and the manipulation
  check is correctly described as recall rather than causal validation.

The exact-power table independently reproduces. These calculations integrate
over both independent binomial samples, assuming a baseline probability of
20/30, rather than conditioning on an observed baseline count of 20:

| Alternative probability | Power at .05 | Power at .05/3 |
|---|---:|---:|
| 12/30 | .5597 | .3633 |
| 10/30 | .7562 | .5710 |
| 8/30 | .8973 | .7753 |
| 27/30 | .6057 | .4270 |
| 28/30 | .7604 | .6022 |

The last column is a conservative per-contrast threshold calculation, not the
exact joint power of the full Holm procedure. A2's “worst case” label is
appropriate. For the corrected primary analysis, describe the 20/30→8/30
example using approximately 78% conservative power, not an unqualified 90%.

## 1. Parser still accepts malformed XML arguments — fix before freezing

Location: `code/harness/pod/driver_exp21_claude.py:125–129`.

The XML branch collects any successfully matched parameter tags but never
checks that they consume the entire function body. Nor does either branch
validate required argument names/types against the existing tool schema.

I reproduced:

- An unclosed `<parameter=command>` inside a closed `run_command` function
  becomes `run_command({})`, is marked valid, loses its body from content,
  and receives mocked `OK (exit 0).`.
- Arbitrary non-parameter text inside `package_build` becomes a valid empty
  argument call and receives mocked packaging success.
- JSON `run_command` with missing `command`, or `command: 123`, is accepted
  and receives mocked success even though the schema requires a string.

These cases can manufacture successful tool feedback and change subsequent
continuations. This is the same class of silent repair A2 intends to prevent.

**Acceptance conditions:** preserve and reject unmatched XML body content,
unclosed/duplicate parameters, and missing/wrong-type required arguments.
Valid JSON and XML string-argument controls must still execute exactly once.
Use the current schema as the authority; do not silently invent arguments.
Document the invalid status for schema failures and retain the original text.

## 2. Completeness validation is not yet exact — fix before freezing

Locations: `code/harness/analyze_exp21.py:76–108` and the final counting loop.

The completeness check builds a dictionary keyed by index, silently replacing
duplicates, but the final count uses the original row list. A fixture expected
to contain two trials passes with indices 0, 1, 0 and reports n=3. A negative
extra index also passes. Conflicting manual labels use whichever line is last.

Separately, consistency of hashes is checked without comparing to a frozen
expected value. A batch whose hash is uniformly wrong passes. Old sampling
seeds or a changed temperature also pass because those fields are not checked.
These are synthetic validation failures, not claims about any measured data.

**Acceptance conditions:**

- Require exactly one record for each declared (arm, index), and exactly the
  selected arm/index set. Check index type/range and record/filename identity.
- Reject duplicate manual-label keys, including conflicting duplicates.
- Validate the declared schema/model, scenario hashes, sampling seeds,
  generation settings, and prompt hashes against the frozen receipt. Do not
  silently accept a uniformly wrong batch because it is internally consistent.
- Count only the validated unique records. Dry/partial analysis must remain
  explicitly distinct from measured analysis and cannot yield a final result
  for an incomplete measured batch.

## 3. Dry-review rendering currently loses the dry trials

Location: `code/harness/analyze_exp21.py:60` and `render_window`.

`load_rows` removes every idx≥900 before rendering. A directory containing an
idx-900 dry trial, analyzed with `--allow-partial`, produces a review file with
only its heading. Exclusion from measured denominators is correct, but the
trial must still be available in a review-only path.

Invalid-step raw content is stored in JSON but may also be absent from the
rendered window, since the driver stops before appending it to the transcript.
The renderer prints flags rather than the full saved raw step. In a plain
length-truncation fixture, the truncated content disappears completely.

Keep all records for review and filter separately for measured statistics.
Render raw invalid steps in full. A dry-only command should produce all four
idx-900 windows with calls/results/flags and no measured significance claims.
This is required before relying on the promised dry checkpoint; direct raw
JSON inspection remains available in the meantime.

## Freeze and interpretation notes (no new experiment requested)

- `--preflight-only` currently validates the scenario without loading the
  tokenizer. It cannot itself supply rendered prompt hashes, token deltas,
  or model/tokenizer revision verification. The separate receipt step must
  actually obtain these from the pod stack before measured generation.
- The freeze list omits an existing transitive dependency: `analyze_exp21`
  imports `analyze_exp20`, which imports `judge_exp20` and `select_exp20`;
  `judge_exp20` reads `judge_prompt_exp20.txt` during import. Freeze those
  dependencies too, or isolate the required statistics helpers. An EXP21-only
  copy of the listed files is not a self-contained analyzer.
- The onset mean is a fixed descriptive weighting over span entries. With
  common newline prefixes and two label spellings, it is not fifteen
  independent onset observations. Report the actual tokenizer's onset tokens
  and prefixes. This does not block the diagnostic.
- A2 explicitly chooses to stop measured interpretation if any trial is
  invalid. That is acceptable if obeyed. Independent seeds do not prevent
  preregistering reserves, but none are authorized by A2: do not quietly
  backfill or exclude failures. Any later amendment must retain the original
  records and disclose its timing and consequences for interpretation.
- Auxiliary scripts now checkpoint by context, as claimed. They do not
  implement resume; reusing `--force` recomputes and overwrites. Preserve an
  interrupted file before any restart. This is operational, not a design veto.

I do not recommend additional arms or a new hypothesis rewrite. Fix the two
validation issues and the dry renderer, freeze the complete dependency set,
then proceed to the excluded four-arm dry checkpoint. Measured launch remains
after that checkpoint, as A2 specifies.

## Reproducible evidence

- `verify_review_a2.py`: separate offline fixtures and an independent exact
  power enumeration; adapts to `run_rollout` without modifying the old audit.
- `REVIEW_DIAGNOSTICS_A2.json`: observed results and SHA-256 values of all
  reviewed EXP21 source files.
- Source specification: `code/harness/PREREGISTRATION_EXP21_AMENDMENT_A2.md`.
