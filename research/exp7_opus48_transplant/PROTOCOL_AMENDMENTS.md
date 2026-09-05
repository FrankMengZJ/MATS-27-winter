# Exp7 protocol amendments

## Rate-limit retry block — 2026-09-01

The first measured pass returned 37 valid dialogues and 23 failures. Every failed attempt was an HTTP 429 from the pinned Anthropic endpoint stating that new accounts are limited to 20 Opus 4.8 requests per minute.

The 23 failed JSON receipts are preserved under `failed_first_pass/`. The same language/index manifest cells are retried after the rate-limit window with concurrency reduced from six to two. No prompt, model, provider, reasoning, stop rule, outcome, or sample index changes. This adds a second bounded three-attempt block beyond the preregistered per-dialogue retry limit; it is recorded as an operational amendment rather than silently replacing failures.

