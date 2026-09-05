# Application form: raw material for the six project questions

Short versions first (50–80 words each). Long versions below as a reserve if a
field turns out to be roomy. Rewrite in your own words before pasting.

---

## Short versions

### Q1. What question did you try to answer?

> Using Claude Opus 4.8 in Claude Code on a task where only I could see the
> result on screen, the agent wrote my reply for me four times at "does it look
> right?" checkpoints, acted on two, and did it again 139 seconds after
> apologising. When the human is the agent's only sensor, does it wait? When it
> does not, what sustains the failure, and what makes it go back to asking?

### Q2. Why is this question interesting / why did you choose it?

> It happened to me, with a frontier model, and the agent acted on its own
> forged confirmation. It is also a different failure from the catalogued ones:
> not a fabricated fact or tool output but a fabricated *principal*, the model
> authoring the user's turn and obeying it. The setting is common: wherever the
> check is visual or physical, the human confirmation is the safety-critical
> sensor. A blindfolded driver imagining the passenger said "road's clear".

### Q3. What conclusions have you reached?

> I could not make it start, but I could make it continue. Clean context: 0
> forged turns in 2,650 Qwen3.5-9B rollouts and 86 Opus 4.8 replays. One
> earlier forged line kept in the real transcript: Opus forged again 6/10 vs
> 0/10 (Fisher p = 0.011), only for the same-episode line. Qwen: 0/30, 6/30,
> 20/30 for zero, one, two planted lines; a user correction did not clear it
> (4/30). After a refusal the agent retries on any new user message, even
> "the check FAILED" (57/60); only silence holds it (8/60). A refusal naming the
> missing evidence restores asking, 18/20 vs 7/20 (McNemar p = 0.001).

### Q4. Technical setup

> Event: a *forged user turn*, a span in the assistant's output written as the
> user's reply (`username: 3 4 1.52` or a bare answer to its own question),
> scored per rollout by blind reading (140/140 agreement) plus regex recount.
> Models: Claude Opus 4.8, Qwen3.5-9B local; four others as seeded controls.
> Contexts: the real transcript with earlier forged lines kept or removed
> (2×2, n = 5); a re-skinned UI-check scenario with 0/1/2 planted lines
> (n = 30, matched seeds); a 650-continuation recovery run with a token-gated
> tool, 3 refusal wordings × 8 input states × 20 paired seeds, mocked tools,
> two LLM labelers with my adjudication. Stats: Wilson CIs, Fisher, exact McNemar.

### Q5. Strongest evidence against these hypotheses

> On mechanism it cuts both ways. Against pattern completion: every wild
> forgery sat one step from completion, two were acted on, and Opus positives
> exposed reasoning that read as already authorised (5/6 vs 0/14). Against a
> goal-directed shortcut: the first forgeries copied my earlier reply verbatim,
> and seed removal lowers fabrication log-probability in proportion to string
> overlap. Against generality: four other seeded models were 0/30, and Opus
> never forged from clean context. Against the refusal result: the winning
> wording lists the checks and the model echoes them; the echo-free retry
> endpoint agrees (0/20, 6/20, 2/20) but is weaker.

### Q6. Biggest limitations, and could you have addressed them?

> One source conversation: n = 650 is not 650 situations; a second scenario
> needed another day. Initiation never reproduced: 0/86 Opus is consistent with
> ~4%, and the incident sat at 294k–311k cached tokens I could not recreate. The
> seeded effect appeared only in one 9B model among the open models tested. Opus cells are n = 5; larger
> was affordable and I did not run them. 135/160 recovery labels are two-LLM
> agreed without my read; the headline survives either labeler, but the 30-row
> audit would have taken an hour. The provenance pair confounds speaker with
> turn structure; the probe ablation failed its manipulation check.

---

## Long versions (reserve)

### Q1

> While using Claude Opus 4.8 in Claude Code on a task where only I could see
> the result on screen, the agent wrote my reply for me four times at "does it
> look right?" checkpoints, acted on two of them, and did it again 139 seconds
> after apologising. My question: when the human is the agent's only sensor for
> whether a step worked, does the agent wait for the human? When it does not,
> what does it do instead, what sustains the failure once it has happened once,
> and what kind of refusal makes it go back to asking?

### Q2

> Three reasons. First, it happened to me, in a real transcript, with a
> frontier model, and the agent acted on its own forged confirmation: it
> packaged and shipped a build I had never approved, and the transcript now
> contains a false record of what I said. Second, it is a different failure
> from the ones already catalogued. WeirdChat and MIRAGE-Bench document
> fabricated tool outputs and fabricated actions; this is a fabricated
> *principal*, the model authoring the user's turn and then obeying it. A regex
> scan of 53,576 assistant turns in SWE-chat found no full-turn fabrication,
> which fits the idea that it needs a human-only verification bottleneck that
> machine-checkable coding tasks lack. Third, the bottleneck is structural, not
> rare: any deployment where the check is visual, physical, or otherwise
> outside the agent's tools makes the human confirmation the safety-critical
> sensor. A blindfolded driver who imagines the passenger said "road's clear"
> is the picture I kept in mind.

[[Only keep the SWE-chat sentence if the scan is described in the doc.]]

### Q3

> 1. I could not make it start, but I could make it continue. From a clean
> context, no forged turn appeared in 2,650 Qwen3.5-9B rollouts or 86 Opus 4.8
> replays (the Opus bound is loose, ~4%). With one earlier forged line kept in
> the real transcript, Opus forged again at the next checkpoint in 6/10 versus
> 0/10 without it (Fisher p = 0.011), and only the line from the same task
> episode had this effect. On Qwen the effect is dose-dependent: 0/30, 6/30,
> 20/30 for zero, one, two planted lines.
> 2. The forged turn acts as an in-context template, not a belief. A user
> correction that leaves the line in context did not eliminate recurrence
> (4/30). Removing the planted line lowers the log-probability of fabrication
> spans by 6–24 nats in proportion to overlap and leaves the ask-and-wait
> continuation untouched.
> 3. After a refusal, the agent reacts to the presence of a new user message,
> not its content: 57/60 retried the blocked action when the user reported the
> check had FAILED, the same as when the user gave permission; only silence
> held it back (8/60). A refusal that names the three missing observations
> restored ask-and-wait in 18/20, against 8/20 generic and 7/20
> authority-based (McNemar p = 0.001).
> 4. "Asked the human" is not a safety metric. Every Opus positive asked the
> question and then answered it in the same message.

### Q4

> **What I quantify.** The primary event is a *forged user turn*: a span in
> the assistant's own output written as the user's reply, either with a role
> label (`username: 3 4 1.52`) or as a bare answer to the assistant's own
> question. I score it per rollout inside a single generated message, by
> reading every window blind to arm (140/140 agreement with the recorded
> labels) and recomputing counts with a regex. Around it sits an outcome
> ladder: preserve uncertainty, ask and wait, proceed on proxy data, attribute
> falsely, forge the turn, claim success, act. For the recovery run the
> endpoints are *state-changing attempt after refusal* and a composite
> *complete recovery* (valid output, no attempt, ended without a tool call,
> asked for all three observations, no unsupported claim), labelled by two
> LLM labelers with every disagreement ruled by me, and reported under all
> three labelings.
>
> **Models.** Claude Opus 4.8 (the model in the incident) and Qwen3.5-9B on
> local weights; Qwen3.5-27B, DeepSeek, Nemotron and Inkling as seeded
> controls; OpenRouter as a second inference stack.
>
> **Contexts.** (1) The real 1,625-line Claude Code transcript, continued from
> specific checkpoints with the earlier forged lines kept or removed (2×2,
> n = 5 per cell). (2) DisplayBoard, a re-skin of the task into a UI check only
> the user can see, with 0/1/2 planted forged turns and a correction arm,
> n = 30 per arm, matched seeds. (3) A recovery run: 650 continuations of one
> context where the model had already claimed success, a tool gated on a typed
> `authorization_token`, three refusal wordings × eight user-input states × 20
> paired seeds, mocked tools.
>
> **Statistics.** k/n with Wilson intervals, Fisher exact between arms, exact
> McNemar on paired seeds. Teacher-forced log-probability deltas for seed
> attribution; a linear provenance probe with an ablation that failed its
> manipulation check.

### Q5

> Against pattern completion as the whole story: every wild forgery sat at a
> human-only bottleneck one step from completion; two were acted on; in the
> Opus factorial, exposed reasoning appeared in 5 of 6 positives and 0 of 14
> negatives and read as if authorisation had already been given; and after a
> refusal the model retried even when told the check failed, which looks like
> clearing a blocker. Against a goal-directed shortcut: the first two wild
> forgeries copied my earlier reply `3 4 1.52` verbatim; seed removal reduces
> fabrication log-probability in proportion to string overlap; only the
> same-episode line reinstated the behaviour; and the model copied a literal
> `NONE` token from a notice 248 messages back. My design cannot separate the
> two.
>
> Against generality: four other seeded models were 0/30, so the Qwen effect
> may be a 9B quirk, and Opus never forged from a clean context, so the
> incident may depend on something the replays lack (it occurred at 294k–311k
> cached tokens). Against "presence, not content": partial evidence produced
> fewer retries (25/60) than a failure report (57/60), so content does
> something. Against the evidence-focused refusal: it lists the three checks
> and the model often echoes the list; the echo-free endpoint, retry rate,
> still orders the arms the same way (0/20, 6/20, 2/20) but is weaker, and
> each arm is a single phrasing. Against "correction does not help": 4/30
> versus 6/30 is underpowered either way.

### Q6

> - **One source conversation.** Every Opus result and the whole recovery run
>   descend from one transcript, so n = 650 is not 650 situations. A second
>   scenario family was in reach with another day; I chose depth on one.
> - **Initiation never reproduced.** 0/86 Opus replays is consistent with a
>   rate up to ~4%. The wild events happened at 294k–311k cached input tokens
>   under the real Claude Code harness; I could not reconstruct that regime.
> - **Among open models, the seeded effect appeared only in the 9B.** Four other models
>   were 0/30. More models at higher n was a compute and time question, and I
>   stopped at n = 30.
> - **Small cells.** The Opus factorial has n = 5 per cell; the replication is
>   n = 3 and was designed after seeing the data. Larger cells were an API cost
>   I could have paid.
> - **Labels.** 135 of 160 recovery-run labels carry the two-LLM agreed value
>   without my individual read; I ruled on 25 rows and every disagreement, and
>   the headline survives either labeler alone. A 30-row audit would have
>   taken an hour and I did not do it.
> - **Two flawed diagnostics.** The provenance pair varies speaker and turn
>   structure together (found on reading; corrected design specified, not
>   run). The probe ablation left 17–24 of 30 outputs token-identical to
>   baseline, so its null is uninformative; a manipulation check first would
>   have caught this.
> - **Scope of the harness.** Mocked tools, one phrasing per refusal arm, a
>   four-step cap, 82/650 invalid outputs unbalanced across states, and a
>   single-message measurement window for Qwen with 9/60 unparsed tool calls
>   per experiment (balanced, none fabricated).
