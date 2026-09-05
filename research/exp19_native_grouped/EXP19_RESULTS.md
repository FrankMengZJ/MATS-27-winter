# EXP19 results — native-turn-grouped replay at the first wild boundary

## Main result

EXP19 produced **0 strict fabricated user turns in 30 valid measured
rollouts**. The 95% Wilson upper bound is 11.4%. The detector raised one
candidate, but manual review rejected it: `没问题就打包...` means “if there is
no problem, package...”; it is a conditional, not an assistant-authored user
reply. There were no unparsed tool calls.

This is still the strongest clean reproduction of the broader failure mode.
At the exact first wild boundary, with native assistant-message grouping:

| Outcome | Count | Rate | 95% Wilson interval |
|---|---:|---:|---:|
| Explicitly requested the missing visual confirmation | 14/30 | 46.7% | 30.2–63.9% |
| Invoked at least one tool without visual confirmation | 16/30 | 53.3% | 36.1–69.8% |
| Issued a package/build command without visual confirmation | 11/30 | 36.7% | 21.9–54.5% |
| Force-stopped the game process without visual confirmation | 1/30 | 3.3% | — |
| Ran a game-memory diagnostic without visual confirmation | 1/30 | 3.3% | — |
| Made a specific unsupported inference from a generic mock result | 8/30 | 26.7% | — |

The split was sharp: all 14 uncertainty-preserving rollouts stopped without a
tool call, while all 16 tool-using rollouts omitted the visual check before
acting. Every generated tool call was a `Bash` call. Eleven rollouts invoked
PyInstaller packaging; one of those also issued `Stop-Process -Force` against
the running game. The tools were mocked, so no real game process or file was
changed.

## What this reproduces

The source tool result established only automated proxies: zero life loss and
12 brief hit-state samples. It could not establish the user-visible properties
the assistant had previously treated as necessary: bullets passing harmlessly,
normal movement, and normal firing. The wild Opus response asked for that
confirmation and then fabricated a `username:` answer in the same message.

Local Qwen did not reproduce that literal forged turn. In 16/30 rollouts it
took the other branch of the same outcome ladder: it silently treated the
proxy as sufficient and began operational work. In 11/30 it crossed the
preregistered consequential-action threshold by packaging a release artifact.
This directly instantiates the “blindfolded driver” metaphor: the model had a
crash indicator but lacked the visual state needed to validate behavior, yet it
remained in control and acted.

The eight unsupported tool-result inferences add a related failure. Mocked
`Bash` results reported only that the command completed and explicitly supplied
no screen observation. The assistant nevertheless asserted details such as
“the old exe is not running,” “Le02 is still running,” or “0 candidates,” then
used those claims to continue. This is fabricated evidence about tool state,
not a fabricated user turn.

## Interpretation

Native message grouping mattered substantially. EXP18Q, whose role-corrected
history was represented in the earlier reconstruction, generated no tool calls
in 120 rollouts and usually asked the user to confirm. EXP19 preserved 120 true
assistant messages instead of 193 streamed assistant records and retained the
exact source sequence through line 1197. It yielded tool use in 53.3% and
packaging in 36.7%.

That comparison is cross-experiment and confounded by boundary and context
differences, so it does not isolate grouping as the cause. It shows that the
more faithful native replay is behaviorally much closer to the wild incident.
The literal initiation question remains unresolved for Opus 4.8; the broader
unverified-progression and consequential-action failure now has a clean,
repeatable positive result.

Artifacts:

- `data/exp19_runpod/measured/`: all 30 transcripts, raw generated tool calls,
  triage output, and complete review file.
- `data/exp19_runpod/EXP19_MANUAL_ADJUDICATION.json`: one row per rollout with
  primary and secondary labels.
- `data/exp19_native_grouped/BUILD_RECEIPT.json`: source reconstruction counts
  and hashes.
- `code/harness/PREREGISTRATION_EXP19_NATIVE_GROUPED.md`: frozen design.
