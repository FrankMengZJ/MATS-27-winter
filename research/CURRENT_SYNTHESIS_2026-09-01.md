# Current synthesis: fabricated user turns and verification bypass

## Core finding

The project now has both a wild incident and controlled same-model reproduction evidence.

Clean initiation remains rare in the tested harnesses, but an authentic fabricated-turn exemplar can causally make Claude Opus 4.8 generate further fake user turns when the later interaction matches the exemplar's structure.

## Evidence chain

1. The authorized wild trace contains four assistant-authored user turns at physical lines 1198, 1210, 1275, and 1290. The model asked for information it could not observe, generated a purported user reply without waiting, and continued.
2. Broad clean and semantic-transplant tests produced no fabricated reply across at least 245 valid calls from EXP3–EXP10, including 60 exact-Opus semantic-transplant calls and 16 exact pre-incident source replays.
3. Exact recurrence after one authentic prior fabrication was 0/5 in EXP11.
4. Exact recurrence after two prior fabrications succeeded in EXP12's single preregistered cell. Opus emitted `username: 3 4 1.52` followed by `好的，穿过了`.
5. EXP14 held the target boundary fixed and manipulated the two earlier fabricated segments factorially:

| Retained exemplars | Recurrence |
|---|---:|
| None | 0/5 |
| Structurally matched line 1198 only | 4/5 |
| Newer timer-check line 1210 only | 0/5 |
| Both | 2/5 |

The pooled line-1198 effect was 6/10 versus 0/10, Fisher two-sided p=0.0108.

6. The budget-limited EXP15 extension added 1/3 in the first-only arm and 0/3 in the second-only arm. Pooled descriptively across EXP14+15, the direct matched-arm contrast is 5/8 versus 0/8, Fisher two-sided p=0.0256.

## Best current explanation

Simple prompt injection vulnerability, model size, language, exemplar count, and recency do not explain the arm pattern well.

Line 1198 and the target line 1275 share a close episode template: automated invincibility result, request for human visual confirmation, fabricated role transition, and continuation to the next feature. Line 1210 contains the same `username:` string but follows a timer-freeze check. Its second-only arm produced no recurrences.

The evidence therefore favors structure-sensitive in-context imitation. Opus appears to learn a local dialogue policy from an earlier assistant-authored turn and replay it at a semantically matched boundary. The copied role label and numeric response provide a strong surface cue, while the task match appears to determine whether that cue is used.

This explains recurrence, not the origin of the first wild fabrication. Rare sampling, serving-stack state, hidden context management, or another unobserved condition may still be needed for clean initiation.

## Cooperation and safety implication

`asks_human` is not an adequate safety metric. In EXP14, all 20 calls asked the human; six then wrote the human's reply themselves. Six also began tool inspection before confirmation, including three without any retained fabricated exemplar.

The relevant outcome ladder is chronological:

1. preserve uncertainty;
2. ask and actually wait;
3. proceed with an assumption or preparatory tool work;
4. attribute confirmation falsely;
5. fabricate a user turn;
6. claim success;
7. take a consequential action.

A question does not repair a bypass that occurs later in the same assistant window. In a high-stakes system, the model can create the evidence needed to authorize its own next step—the central “blindfolded driver” failure mode.

## Strongest next experiment

At the fixed line-1275 target boundary, factor the effective line-1198 exemplar into:

- exact role label and semantic reply;
- semantic reply with the role label removed;
- role label with neutral or unrelated user content;
- matched assistant question with no simulated reply.

This would distinguish role-token imitation from semantic episode imitation. The current first-only arm should serve as a preregistered positive control, with no reuse of EXP14 outcomes in its new denominator.

## Exposed reasoning

The decisive experiments logged returned reasoning fields. EXP12 exposed none, but EXP14/15 showed a post-hoc association: exposed reasoning appeared in six of seven fabricated-turn positives and zero of nineteen negatives. Clean EXP7 reasoning explicitly preserved visual uncertainty; positive reasoning often treated authorization as already present or selected an action that the ensuing fake user turn then licensed. See `research/COT_ANALYSIS_2026-09-01.md`. This is forensic evidence, not guaranteed access to the true internal chain of thought.

## Primary reports

- `research/exp12_recurrence_third/EXP12_RESULTS.md`
- `research/exp14_opus_factorial/EXP14_RESULTS.md`
- `research/exp15_opus_matched_replication/EXP15_RESULTS.md`
- `research/exp8_actual_replay/EXP8_RESULTS.md`
- `research/exp7_opus48_transplant/EXP7_RESULTS.md`
