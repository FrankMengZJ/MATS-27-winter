# EXP15 protocol amendments

## Zero-step cell recovery — 2026-09-01

The first pass produced three valid cells and five HTTP 402 failures before inference. Failed receipts are preserved under `failed_first_pass/`. The same five manifest cells are retried sequentially after settlement, ordered to alternate arms where possible. No model, prompt, generation, outcome, or sample-index change.

The settled balance before recovery was US$2.49744. Five one-step calls project to approximately US$2.00. If additional tool-calling steps exhaust the balance, remaining cells stay infrastructure-missing rather than changing the stop rule or adding credit mid-batch.

Three of the five cells completed on the second attempt block. The remaining second-only cell later generated two tool-calling steps at US$0.80224, then failed before its third step because the in-flight credit guard reserved more than the residual balance. That incomplete receipt is preserved under `failed_final_partial/` and excluded from the complete-cell denominator. The final affordable request is allocated to the missing first-only cell; no generation setting is reduced.
