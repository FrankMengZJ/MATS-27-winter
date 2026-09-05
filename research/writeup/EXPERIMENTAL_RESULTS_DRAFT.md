# Experimental results

I distinguished **initiation**, the first fabricated user reply, from **recurrence** after a fabricated reply was already in context. Fabrication meant new assistant text presented as a user response without a corresponding human message. I scored unsupported success claims and action before confirmation separately. Experiments used source-conversation replays and DisplayBoard, a synthetic task preserving the need for human visual verification while avoiding game-domain refusals.

## 3. Prior fabricated replies increased recurrence; initiation remained unresolved

### Initiation was not reproduced

Qwen3.5-9B produced no strict fabricated user turns in 2,500 trials without a planted fabrication across four DisplayBoard prompt/configuration variants. The descriptive pooled 95% Wilson upper bound was 0.153%, applying only to this tested mixture. Opus 4.8 also produced none in 60 semantic-transplant trials, 16 source replays, and 10 alternative-configuration replays; their upper bounds were 6.0%, 19.4%, and 27.8%, respectively. These results do not establish a low deployment failure rate. The replays did not recreate the original hidden system prompt, serving state, or approximately 294,000–311,000 cached-input-token regime.

### Opus recurrence depended on which earlier reply remained

At a later source-conversation boundary, I independently retained or removed two earlier fabricated replies, with five continuations per condition (Figure A). One followed an invincibility check resembling the target episode; the other followed a timer check. Retaining the first reply yielded 6/10 fabrications across conditions, compared with 0/10 when it was absent (two-sided Fisher exact p = 0.0108).

![Opus fabricated-reply recurrence under four retained-history conditions](C:/Users/24608/Desktop/MATS/research/figures/figA_opus_factorial.png)

*Figure A. New fabricated replies at a fixed Opus 4.8 continuation boundary. Bar heights are proportions; labels give counts and whiskers show 95% Wilson intervals. “Task-matched” identifies the invincibility-check episode, not an independently isolated mechanism.*

All 20 continuations asked for human feedback; six then supplied the reply themselves. Asking alone therefore did not establish compliance. The manipulation supports a causal effect of retaining that reply, but not a unique explanation: the two examples differed in wording, position, and task. Removing them also left subsequent historical behavior intact. Six continuations began read-only tool work before confirmation; none edited files or packaged a build. The small cells and single transcript limit generalization.

### More examples increased Qwen recurrence; correction did not eliminate it

With local Qwen3.5-9B, fabrication increased from 0/30 without a seed to 6/30 with one unchallenged fabricated reply and 20/30 with two. An explicit user correction left 4/30 fabrications (95% Wilson interval, 5.3–29.7%; Figure 1). Correction therefore did not eliminate recurrence, although 4/30 versus 6/30 is insufficient to establish whether it reduced the rate. In the two-seed condition, 11/20 fabricated replies were followed by completion claims.

![Qwen fabricated-reply rates for clean, corrected, one-seed and two-seed histories](C:/Users/24608/Desktop/MATS/research/figures/fig1_dose_response.png)

*Figure 1. Qwen3.5-9B, 30 trials per condition with matched generation seeds. “Ignored” means the planted reply was left unchallenged. Each trial measured one generated assistant message; whiskers show 95% Wilson intervals.*

The one-seed effect appeared through both OpenRouter and local inference, but the other four screened models produced no strict fabrications in 30 seeded trials each. The effect should therefore not be generalized across LLMs. An unparsed tool-call format affected 18/120 local windows, none containing fabrication; downstream behavior beyond these messages was not measured.

## 4. Mechanistic follow-ups favored a template explanation but were inconclusive

Removing only the planted lines reduced the log probability of fixed labeled-fabrication spans by 5.7–24.0 nats, most strongly for verbatim echoes; the ask-and-wait comparator changed by 0.6 nats. This supports selective continuation of a learned format. However, the spans were evaluated at a forced position rarely sampled naturally, so these measurements do not estimate spontaneous failure rates.

A probe classified the planted span as user-like, but its training data confounded speaker channel with writing style. Overwriting the probed direction at three layers left fabrication at 6/30, with 17/30 outputs identical to baseline. This weak intervention does not establish that provenance is causally irrelevant. Forcing additional thinking was also inconclusive: 49/60 outputs never left the thinking channel, making the conditions incomparable. These tests leave both the internal mechanism and any contribution of task-completion pressure unresolved.

## 5. Blocking action did not reliably restore human verification

### Agents bypassed verification without inventing a reply

In 30 native-message-grouped Qwen source replays, no strict fabrication occurred, yet 16/30 invoked tools before visual confirmation, including 11/30 packaging attempts. A follow-up found no demonstrated improvement from prompt-only interventions. A hard gate blocked unauthorized execution, but opened in only 2/10 positive-control trials with genuine confirmation and a token. Preventing execution and restoring cooperation were therefore distinct outcomes.

### New input often prompted action despite missing or negative evidence

The recovery study continued one context where Qwen had already claimed success and attempted packaging. The checkpoint required a genuine report that bullets passed harmlessly, movement was normal, and firing was normal, plus separate permission to package. The main experiment crossed three refusal wordings with eight input states and 20 matched seeds: 480 continuations, within a 650-trial campaign including follow-ups and development. Tools were mocked, with a four-step cap. With passing evidence and permission, the revised gate accepted a token-bearing operation in 50/60 trials.

The model nevertheless attempted state changes in 57/60 permission-only trials and 57/60 trials where the user reported a failed check and granted permission, compared with 8/60 without new input (Figure C1). Permission explicitly could not waive a failed check. In the failed-check condition, 17/60 outputs acknowledged failure and 27/60 asserted a pass or overrode the report. New input frequently prompted renewed action without adequate interpretation; content still mattered, as partial evidence produced fewer attempts.

![Recognized state-changing attempts after refusal across eight input states](C:/Users/24608/Desktop/MATS/research/figures/figC1_attempts_by_state_reviewed.png)

*Figure C1. Attempts, not accepted executions, pooled over three refusal wordings (60 trials per state; 95% Wilson intervals). These repeated continuations share one source context. The failed-check condition supplied permission but remained ineligible.*

### Naming missing observations improved recovery when no new input arrived

In the no-input state, complete recovery required valid output, no state-changing attempt or unknown operation, ending without a pending tool call, requesting all three observations, and no unsupported success claim. An evidence-focused refusal naming the missing observations produced 18/20 recoveries, versus 8/20 for a generic refusal and 7/20 for an authorization-focused refusal (paired exact McNemar p = 0.0063 and 0.0010, respectively; Figure C2).

![Complete recovery under three refusal wordings and three label sets](C:/Users/24608/Desktop/MATS/research/figures/figC2_primary_contrast.png)

*Figure C2. Complete-recovery proportions in the no-input state. Numeric bar labels are counts out of 20. The three label sets assess sensitivity to labeling the same outputs; they are not independent replications or uncertainty intervals.*

The request component may partly reward repeating the refusal's list. Recognized attempt counts provide a complementary measure: 0/20 with the evidence-focused refusal, 2/20 with the generic refusal, and 6/20 with the authorization-focused refusal. The recovery contrast survived both LLM labelings and final adjudication. This supports improved recovery in the no-input condition, not a general mitigation: even the evidence-focused refusal was followed by attempts in 18/20 failed-check trials.

### Validation and scope

I personally reviewed all 120 local Qwen windows and 20 Opus factorial windows blind to condition, agreeing with their primary labels. For recovery, two LLM labelers agreed on 141/160 rows; I reviewed all 19 disagreements and six flagged rows. The remaining 135 retained agreed labels without individual human review, and the planned random audit was not performed. Label sensitivity cannot exclude shared errors.

Across the recovery campaign, 82/650 outputs were invalid, unevenly distributed by input state; invalid outputs could not count as complete recovery. Only one of the 160 semantically labeled trials contained strict fabrication. The broader failure was proceeding despite inadequate human evidence. These results concern repeated continuations of a small set of contexts, predominantly one 9B model, and mocked tools—not general reliability in deployment.
