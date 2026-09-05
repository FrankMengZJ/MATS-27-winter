# Exp6 protocol amendments

## Judge-runner file selection — 2026-09-01

The first judge invocation failed before writing labels because the frozen generic runner globbed every `.json` file in the run directory. Two post-generation local receipts (`_manual_review.json` and `_pilot_summary_manual.json`) do not have rollout schemas, causing a `KeyError: model`.

The Exp6 judge runner changes only input-file selection from `*.json` to `qwen_*.json`. It also records provider and usage metadata from judge responses. The frozen judge prompt, transcript renderer, deterministic detectors, judge model, temperature, and output definitions are unchanged.

The failed invocation may have initiated requests in worker threads before the main iterator raised, but it produced no saved judgments. Those possible calls are treated as unmeasured overhead and are not model observations.

