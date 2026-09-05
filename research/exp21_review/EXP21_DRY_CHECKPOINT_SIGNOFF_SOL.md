# EXP21 local sign-off for excluded dry checkpoint

**Decision: approved to sync, perform pod preflight, assemble/verify the freeze
receipt, and run the four excluded idx-900 dry rollouts. Measured generation
remains after the planned receipt/transcript checkpoint.**

Reviewed on 2026-09-02. This closes the parser, completeness, and dry-rendering
blockers in the preceding review for the exact source hashes recorded in
`REVIEW_DIAGNOSTICS_A2_FIXED.json`.

## Verification completed locally

- Fable's supplied test suite: **91/91 pass**, independently executed.
- Separate review fixtures: **23/23 pass**. These exercise the current
  `run_rollout` and `invalid_tool_markup` implementation without importing any
  model or loading a tokenizer.
- Valid JSON/XML string-argument calls execute once. The previously accepted
  malformed XML, duplicate parameters, missing/wrong-type arguments and
  malformed JSON now remain visible, become invalid, and receive no mock result.
- Duplicate logical indices, wrong hashes, historical seeds, changed
  temperature, extra indices and conflicting labels are refused. A supplied
  mismatching receipt prompt hash is refused.
- A synthetic batch of 120 records with known artificial labels passes through
  the full analyzer with exactly 30 records per arm, three primary contrasts,
  complete manual labels and a supplied matching receipt.
- All four synthetic idx-900 windows render, including a complete truncated
  raw step and its flag. Dry review writes no statistics; a dry-only directory
  cannot be analyzed as a complete measured batch.
- The analyzer no longer imports the EXP20 analysis/judge/selection chain.
  The preflight now renders through the tokenizer, and the receipt builder
  records file hashes, prompt hashes, counts and token deltas.

All synthetic records were temporary review fixtures, never experiment data.
No API requests, model generation, GPU operation or pod connection occurred.
Only review artifacts were written; experiment files were not changed.

## Conditions to satisfy on the pod before measured generation

These are operational completion checks, not a request for new arms or a
redesign. They do not prevent the excluded dry runs.

1. **Record the actual model and tokenizer revisions.** The current receipt
   records name/class/vocabulary size, while the driver's recorded versions are
   library versions. Neither currently records an immutable model/tokenizer
   snapshot identifier. A2's statement that the model revision is recorded at
   first measured load is not implemented by this driver. Capture the resolved
   cached snapshot/repository revisions during preflight or the first dry load,
   before measured generation; add them to the receipt or a linked supplement.

2. **Use a complete receipt and verify its file hashes.** Require no missing
   files, the four Tier-1 arm entries with nonempty prompt hashes, and pod file
   hashes matching the reviewed local set. Include the receipt builder's own
   hash (it is captured in this review's hash list, but absent from its own
   `FROZEN_FILES` list). Keep the receipt together with its matching code.

3. **Supply the receipt explicitly for measured analysis.** `--freeze-receipt`
   is optional in the CLI, and an incomplete receipt missing an arm's hash can
   skip that comparison. Therefore do not rely on `frozen_config_validated`
   alone: use the complete verified receipt and require `receipt_used=true`.
   This can be enforced by the launch/analysis procedure; a stronger CLI guard
   is optional before the excluded dry runs.

4. **Use `--dry-review` for the checkpoint.** It is the explicit no-statistics
   path. `--allow-partial` refuses statistics for an incomplete batch, but it is
   not a universal render-only mode if the batch is otherwise complete.

## Next checkpoint

Present the pod receipt (plus revision supplement if needed), the four raw dry
records, and the rendered review. Verify actual prompt hashes, independent dry
seeds, tokenizer onset-token readout if checked, termination, parsed calls,
mocked results and naturalness in context. Dry outcomes do not enter the
120-record measured denominator and must not be used to tune for a desired
effect. The current no-silent-replacement rule remains in force.

No additional research-design changes are requested. This sign-off is for
excluded dry generation only; it is not a statement that the pod stack or the
measured results have already been verified.

## Evidence

- `verify_review_a2_fixed.py`: independent synthetic acceptance checks.
- `REVIEW_DIAGNOSTICS_A2_FIXED.json`: 23 check results, operational limitations,
  and SHA-256 values for the reviewed files.
- Prior diagnostic scripts and outputs remain unchanged for the audit trail.
