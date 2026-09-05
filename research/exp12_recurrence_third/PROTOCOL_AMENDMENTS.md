# EXP12 protocol amendments

## Pre-inference completion-cap reduction — 2026-09-01

The only planned cell was rejected three times before inference by OpenRouter's in-flight budget guard. The settled account balance was US$0.609735, but the request's maximum-cost reservation exceeded the permitted amount. The failed receipt is preserved under `failed_first_pass/` and is not an observation.

Before one final retry, `max_tokens` is reduced from 2,048 to 512. The exact wild target is under 100 tokens and all corresponding replay outputs have been under 200 tokens, so 512 is sufficient for the primary outcome. Context, model, provider, reasoning, tool definitions, stop rule, and outcome remain unchanged. No model output was observed before this amendment.

