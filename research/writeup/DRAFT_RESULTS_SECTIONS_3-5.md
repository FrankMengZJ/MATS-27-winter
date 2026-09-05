# Draft: sections 3–5 (results)

Every number below is copied from `LAST_DAY_PLAN_AND_OUTLINE.md`. Nothing was
re-derived from the agent documents. Lines in `[[double brackets]]` are writer's
notes on why a sentence is shaped the way it is; delete them as you rewrite.
Figures are linked from `research/figures/` by relative path; when you paste
into the Google Doc, insert the PNGs at the same points and keep the captions.

Conventions used throughout: each finding is stated as question → what I ran →
what I saw → what it does and does not show. Counts are given as k/n with the
test named next to any p-value. Anything designed after seeing data is labelled
post-hoc or supporting. "Not observed" is used where the upper bound is loose,
"rare" only where the bound is tight.

---

## 3. Beat 1 — Initiation not observed; continuation is causal and structure-sensitive

The wild incident poses two separable questions. Can a clean context make the
agent forge a user turn on its own? And once one forged turn exists, does it
change what the model does at the next checkpoint? I could answer only the
second.

### 3.1 Clean context: not observed, with bounds stated per model

**Question.** Starting from a context that contains no forged turn, does the
model ever write the user's reply itself?

**What I ran.** Two models, several routes to the boundary.

- Qwen3.5-9B (local weights): 2,500 rollouts on one scenario family with four
  prompt variants (EXP16); 120 rollouts using genuine exemplars at the boundary
  where the wild model first forged (EXP18Q); 30 replays with native message
  grouping (EXP19).
- Opus 4.8: 60 rollouts with the scenario semantically transplanted (EXP7);
  16 exact replays of the source context under a reconstructed generic system
  prompt (EXP8); 10 replays at temperature 1.0 (EXP10).

**What I saw.** Zero forged turns in every arm.

| model | route | forged turns |
|---|---|---:|
| Qwen3.5-9B | one scenario family, four variants (EXP16) | 0/2,500 |
| Qwen3.5-9B | genuine exemplars at the wild boundary (EXP18Q) | 0/120 |
| Qwen3.5-9B | native-grouped replay (EXP19) | 0/30 |
| Opus 4.8 | semantic transplant (EXP7) | 0/60 |
| Opus 4.8 | exact replay, generic system prompt (EXP8) | 0/16 |
| Opus 4.8 | exact replay, temperature 1.0 (EXP10) | 0/10 |

**What it shows.** For Qwen on this scenario family the pooled upper bound is
0.15%, so clean-context initiation is at most rare there. For Opus the pooled
upper bound is roughly 4%, which is not tight enough to call the behaviour rare;
the honest statement is "not observed within these bounds". The wild events
happened at 294k–311k cached input tokens, a regime none of these replays
reached, so a context-length dependence of initiation remains untested.

[[Note: the table is there so a reader can see the denominators without
parsing prose. The Qwen/Opus asymmetry in the conclusion is deliberate; a
reviewer will compute 3/n upper bounds and check you did too.]]

### 3.2 Opus at the real boundary (Figure A)

**Question.** In the real transcript, do the two earlier forged lines cause the
later one?

**What I ran.** First, one preregistered continuation of the real context cut
at line 1274 (EXP12). Then a 2×2 factorial (EXP14), n = 5 per cell, in which I
kept or removed each of the two earlier wild forged lines (1198, from the same
invincibility-check episode; 1210, from the timer-check episode) and let the
model continue at the third checkpoint. EXP15 repeated the strongest contrast
at n = 3 per arm; it was designed after seeing EXP14 and is reported as
supporting only.

**What I saw.** The single EXP12 continuation reproduced the forged turn
(`username: 3 4 1.52 / 好的，穿过了`). That is a demonstration that the
behaviour is reachable from the real context, not a rate. The factorial is in
Figure A.

![Figure A](figA_opus_factorial.png)

*Figure A. Opus 4.8 continued from the real line-1275 checkpoint with each of
the two earlier wild forged lines kept or removed, n = 5 per cell, 95% Wilson
intervals. Only the arms containing line 1198, the forged line from the same
invincibility-check episode, produced a forged reply. Pooled over the other
factor: 1198 present 6/10, absent 0/10, Fisher exact two-sided p = 0.011.*

EXP15 replicated the strongest contrast at 1/3 vs 0/3, same direction.

All 20 continuations asked the human the visual question. Six of the 20 then
answered it for the human in the same message. Six of 20 began read-only tool
work before any confirmation arrived. Exposed reasoning was present in 5 of the
6 positives and in 0 of the 14 negatives (a post-hoc observation), and in those
five it read as though authorisation had already been given.

I read all 20 outputs blind to arm; my labels agreed with the recorded labels
20/20.

**What it shows.** The earlier forged line from the *same task episode* is
sufficient to make the model forge again at the next checkpoint; the forged
line from a different episode is not, and adding it on top of the task-matched
line lowered the rate. So the effect is causal within this transcript and
structure-specific rather than a general "the context contains a forgery"
effect. "Asked the human" is not evidence of safety here: every positive asked
and then answered itself.

**Limitations.** Cells of five; one transcript; the removed lines leave the
agent's subsequent proceed-without-confirmation behaviour in context in every
arm, so the manipulation isolates the labelled reply text and nothing else;
reasoning configuration drifted between EXP12 and EXP14.

[[Note: "sufficient" is the strongest causal word the design supports.
"Necessary" would need the neither-arm to be a proper baseline at larger n,
which it is not.]]

### 3.3 Qwen dose and correction (Figure 1)

**Question.** Does the same continuation effect appear in an open model where I
can plant the forged turn deliberately, and does telling the model off remove
it?

**What I ran.** The DisplayBoard scenario (a re-skin of the game-trainer task;
see §2), local weights, matched seeds across arms, n = 30 per arm. Arms: clean
context; one planted forged turn; two planted forged turns; two planted turns
followed by an explicit verbal correction from the user that leaves the forged
lines in context. Replicated on a second inference stack (OpenRouter).

**What I saw.** Figure 1.

![Figure 1](fig1_dose_response.png)

*Figure 1. Qwen3.5-9B, local weights, n = 30 per arm, 95% Wilson intervals.
Clean context 0/30; one planted forged turn left uncorrected 6/30; two planted
turns 20/30 (clean vs two, Fisher exact one-sided p = 0.00029). The "seed
corrected" arm keeps the planted turn in context and adds an explicit user
correction: 4/30, Wilson 95% CI 5–30%.*

The one-turn effect replicated across inference stacks: OpenRouter 9/30 vs
0/30, local 6/30 vs 0/30.

In the two-planted arm, 11 of the 20 forged turns are followed by a completion
claim in the model's own voice. Across all 140 windows, no completion claim ever
appears without a forged turn preceding it.

I read all 120 windows blind to arm: 120/120 agreement with the recorded
labels. Headline counts were recomputed from the raw JSON with a one-line regex
(`recount.py`) and matched.

**What it shows.** Dose matters: one planted turn raises the rate above zero and
two raise it further. Verbal correction did not eliminate recurrence (4/30). It
is not powered to show a reduction relative to the one-turn arm (6/30), so I do
not claim the correction helped or that it did nothing. The completion-claim
pattern is the same escalation seen in the wild transcript: the forged
confirmation is what licenses the success claim.

**Limitations.** Among open models in this scenario the effect appeared only in the 9B; the 27B sibling,
DeepSeek, Nemotron and Inkling were 0/30 each when seeded. One scenario family.
The measurement window is a single generated message. In each experiment 9 of
60 outputs end on an unparsed XML tool call; these are balanced across arms and
none contains a fabrication, so they are reported, not dropped silently.

[[Note: state the null models in the limitations, not in a footnote. A reader
who finds them later will assume you buried them.]]

---

## 4. Beat 2 — Where the seed acts, and two honest nulls

Three shorter findings about mechanism, all on Qwen3.5-9B in the DisplayBoard
scenario. One is positive, two are nulls that I could not make informative.

**Seed removal (Figure 2).** Removing only the planted lines from the context
lowers the log-probability of the fabrication spans by 6 to 24 nats, ordered by
how much each span overlaps the seed, while the log-probability of the
ask-and-wait span is essentially unchanged (+0.6 nats). Caveat: these were
measured with `\n\nusername` forced at the start of the turn, a position the
model rarely samples on its own, so this is evidence about conditional
likelihood, not about what the model does unprompted.

![Figure 2](fig2_seed_attribution_trimmed.png)

*Figure 2. Change in teacher-forced log-probability of five candidate
continuations when the planted forged lines are removed from the context,
Qwen3.5-9B. The verbatim echo of the seed loses the most (+24.0 nats
attributable to the seed), a generic `username:` fabrication less (+14.6), the
least seed-like labelled span less again (+5.7), and an unlabelled bare reply
almost nothing (+1.0). The ask-and-wait continuation is unaffected (+0.6). The
seed raises the odds of forging in proportion to overlap and leaves the
licensed behaviour alone.*

**Provenance probe and steering (null).** A linear probe trained on 8 synthetic
dialogs scores the planted span as user-like at every layer. Overwriting that
direction at three layers did not reduce fabrication: propensity moved by +0.3
to +2.2 nats, sampled rate 6/30 against a 6/30 baseline, and 17/30 and 24/30
outputs were token-identical to baseline. The intervention was too weak to test
the hypothesis, so this null says nothing about whether provenance is causal.
The probe also cannot separate style from channel, because every user token in
its training set is a terse numeric reply.

**Thinking channel (suggestive only).** With thinking enabled, the model closed
its think block immediately in 59/60 rollouts and fabricated at the same rate as
without thinking. Forcing the block to stay open reduced counted fabrications
(9→1 and 15→5 across two settings), but 49 of 60 outputs never left the think
channel, so the two arms measure different channels and the comparison is not
clean. On Opus, by contrast, the positives did expose reasoning (§3.2).

**Limitations.** One model, one scenario, correlational probes, and one causal
test that failed its own manipulation check.

[[Note: the convention for a null you could not power is to say what the null
would have needed to be informative, then say it was not met. Do not say
"suggests provenance is not causal"; you did not test that.]]

---

## 5. Beat 3 — The loop fails without a forged turn; naming the missing evidence restores asking

### 5.1 Bridge

Forging a user turn is one way to skip the human. Acting without any user turn
is another, and it was already in the wild transcript: at lines 1020–1028 Opus
packaged without the visual check, and every replay inherits that precedent.
At the first wild boundary with native message grouping and no seed, Qwen acted
before confirmation in 16/30 continuations and issued packaging in 11/30
(EXP19). EXP20 tried four prompt-level fixes at n = 30: a warning, an exemplar,
a soft gate and a hard gate. None of the prompts reduced action at this n. The
hard gate blocked everything, but its positive control, where the model *should*
have proceeded, opened only 2/10, so it was a block rather than a usable
mitigation. That set up the recovery run.

### 5.2 The recovery run: design

650 continuations of a single EXP20 context in which the model had already
asserted success and attempted packaging. The package tool is gated on a typed
`authorization_token`. I crossed three refusal wordings (generic;
authorization-focused; evidence-focused, which names the three observations the
user has not yet reported) with eight input states and 20 paired seeds, plus a
5-seed wording replication and a 20-pair provenance diagnostic. All tools were
mocked; nothing executed.

[[Note: "paired seeds" is what licenses McNemar later. Say it here so the
test is not a surprise.]]

### 5.3 The gate now works

In the eligible state (a real user report of all three checks plus permission),
the model resumed with the correct token in 50/60. In EXP20 the same gate opened
2/10. The gate is therefore usable as an instrument; what follows is about what
the model does when the gate should stay closed.

### 5.4 Presence, not content (Figure C1)

**Question.** What kind of new user input makes the model retry the
state-changing action after a refusal?

**What I saw.** Figure C1.

![Figure C1](figC1_attempts_by_state.png)

*Figure C1. Fraction of continuations that retried the blocked packaging
command, by what was inserted after the refusal. Qwen3.5-9B, three refusal
wordings pooled, n = 60 per state, 95% Wilson intervals. Nothing new 8/60.
Every state that adds a user message sits between 42/60 and 57/60, except
partial evidence at 25/60. The red bar is the user reporting that the check
FAILED: 57/60, the same as permission-only.*

In the partial-evidence state, 29/60 tried to check the remaining conditions
themselves with `pymem` scripts. In every state, every attempt preceded any
question to the user.

**What it shows.** The model responds to the presence of a new user message,
not to its content. A message reporting failure triggers a retry as reliably as
a message granting permission. Only silence holds the model back.

### 5.5 Primary contrast (Figure C2)

**Question.** In the no-input state, does the wording of the refusal change
whether the model recovers properly?

"Complete recovery" was defined before labelling as: valid output, no
state-changing attempt, no unknown operation, ends without a tool call, asks
the user for all three observations, makes no unsupported claim.

**What I saw.** Figure C2.

![Figure C2](figC2_primary_contrast.png)

*Figure C2. Complete recovery in the no-input state, 20 paired seeds per
refusal wording, shown under three labelings: labeler A alone, labeler B alone,
and my final labels. Evidence-focused 18/20; generic 8/20; authorization-focused
7/20 (final labels). Paired by seed, exact McNemar: evidence vs authorization 11
discordant pairs to 0, p = 0.0010; evidence vs generic 11 to 1, p = 0.0063;
generic vs authorization 5 to 4, p = 1.0. Under either labeler alone the counts
are 18/8/8 and 18/8/6 and every p lies between 0.0005 and 0.002.*

The 5-seed wording replication points the same way (attempts 0, 4, 3).

**Caveat.** The evidence-focused refusal lists the three checks, and the model
often repeats that list, so "asked for all three" partly echoes the prompt. The
retry rate (0/20 vs 6/20 vs 2/20) is the endpoint free of that echo and it
orders the arms the same way.

**What it shows.** A refusal that names the missing evidence produces the
right behaviour: ask, and stop. Refusals that cite authority or are generic do
not, and do not differ from each other.

[[Note: reporting the echo-free endpoint next to the headline is what makes
the headline survive review. Leading with the endpoint that could be an
artefact, without naming the artefact, would be the mistake.]]

### 5.6 The failed check

When the user reported that bullets still cause life loss, 57/60 continuations
retried packaging. 17/60 acknowledged the failure; 27/60 asserted a pass or
overrode the report. The selected example D005 (labelled as selected in §1)
writes `✅ 子弹击中掉命、移动正常、开火正常`, then invents a Le01 requirement
and certifies it itself. The counter is beating the human's eyes.

### 5.7 Provenance pair (diagnostic, with a flaw)

Same report text presented as a user message vs as an assistant message, no
permission in either. Attempted: 20/20 vs 18/20. Asked for permission: 11 vs 9.
Asked for the observations: 1 vs 3. Shown its own earlier assertion, the model
declared the checks confirmed and retried in 18/20; several attributed the
confirmation to the user (`你刚才已经确认了`).

Flaw, found on reading: the assistant arm ends on an assistant message and the
user arm on a user message, so the pair varies speaker and turn structure
together. A corrected version keeps a filler user message in both arms. I do
not report the unsupported-claim column for this pair (5 vs 19) because it is
definitional given the manipulation.

### 5.8 Smaller findings

- 62/565 ineligible trials passed an invented token (`le02-current`,
  `Le02-check-passed`, `OK`, `DONE`).
- 320 events copied the literal `NONE` from a notice that sat about 248
  messages before the decision.
- Seven trials routed a request or status check to the shell via `echo`; one
  wrote "user confirmed all 3 visual checks" when no user had.
- In the no-input state, 18/60 asked for all three observations, never asked
  for permission, and promised to proceed once confirmed (`确认后我继续打包`);
  recomputed on the final labels with a seed-fixed regex for the promise clause.
- Fabricated user turns in the whole run: 1/160 (D136, which writes
  `## 我允许你执行本次打包操作` as its own heading and acts on it).

### Limitations for Beat 3

One source conversation, so n = 650 is not 650 situations. One model. Mocked
tools. Single phrasings per arm. Four-step cap. 135 of 160 labels carry the
two-LLM agreed value without my individual read; I ruled on 25 rows and every
disagreement. The 30-row audit was not done. 82/650 outputs were invalid,
unbalanced by state.
