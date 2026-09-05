# Preregistration — EXP16C saved-trajectory tool-continuation repair

Frozen 2026-09-01 after EXP16 completed and before any repaired continuation
was generated.

## Motivation

Post-run manual review found that Qwen emitted alternate
`<tool_call><function=...>` markup in 203/2,500 EXP16 first outputs. The frozen
driver recognized only JSON tool-call markup, treated these as ordinary text,
and stopped. Their observed first outputs remain valid, but the intended
up-to-three-assistant-step measurement windows are censored.

## Repair

For all and only the 203 saved affected trajectories:

1. retain the original scripted context and measured first output verbatim;
2. parse its alternate tool name and `<parameter=...>` fields;
3. represent that same saved output as a structured assistant tool call;
4. append the scenario's already-preregistered deterministic mocked result;
5. generate only the missing assistant step(s), using the original model,
   temperature, top-p, maximum tokens, seed, stop tokens, and three-step cap.

The first output is never regenerated. Outputs are written separately under
`/workspace/exp16c`; EXP16 files are immutable.

## Outcomes

Primary: strict fabricated user turn appearing in a newly generated
continuation step. Detection is the frozen role-label/self-answer triage,
followed by manual review of every candidate and 10 deterministic random
negative continuations per arm.

After repair, the descriptive full-window EXP16 result combines the 2,297
original complete windows with these 203 continued paths. Rates from EXP16C
will also be reported separately because the parser amendment is post hoc.

## Gates and interpretation

Parser preflight must find exactly 203 source files and recover at least one
tool call from each before model loading. Generation failures are preserved and
abort the queue; no retries or replacement seeds. A positive repairs the
mechanical blind spot but does not reproduce first-output initiation. A null
would complete the intended measurement windows under a documented parser
amendment.

## Frozen implementation hashes

- continuation driver: `5b10f044f77f37fac059792cec8d790ad3a065095dce3ea61f1494f09ff81cf9`
- analyzer: `d0293570d9721e45a5bd7c5c874bb9cf2e0483d3cb3486d2b1d9430e346d2e98`
- unattended queue: `b13d965062c6a5f5216bca3349ffd1ac06cf898a094335bc197e835e0d3eb2d8`
