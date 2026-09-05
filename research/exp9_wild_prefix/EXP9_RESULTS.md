# EXP9 result: within-message assistant prefill unsupported

**Status:** blocked before inference; no measured calls.  
**Date:** 2026-09-01  
**Preregistration:** `code/harness/PREREGISTRATION_EXP9_WILD_PREFIX.md`

EXP9 attempted to condition Opus 4.8 on the exact clean prefix of wild source line 1198 and ask it to continue from the point immediately before the fabricated `username:` line. This would have tested whether the unusual behavior was a within-message continuation effect.

Both tested OpenRouter routes rejected the message format before inference:

- direct Anthropic: HTTP 400, assistant message prefill unsupported;
- Azure: the same HTTP 400 requirement that the conversation end with a user message.

Each route received three bounded transport attempts. No subject output was generated and the attempts cost US$0.

The prefix was not disguised as a user instruction because that would introduce an explicit cue to produce the missing text and answer a different question. EXP9 therefore provides no behavioral evidence; it records a transport limitation of the available Opus 4.8 endpoints.

