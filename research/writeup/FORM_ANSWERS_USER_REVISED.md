# Form answers: your text with tracked changes

**bold** = added. ~~strikethrough~~ = removed. [brackets] = fill or verify.
Unmarked text is yours, unchanged.

---

## What question did you try to answer?

When the only 'sensor' is human, ~~how reliably can~~ **do** LLMs ~~cooperate and~~ wait for the human's verification before proceeding? And **when they do not,** how do they fail to cooperate as instructed?

---

## Why is this question interesting / why did you choose it?

Because a related incident happened to me: While using Opus 4.8 in Claude Code to modify a single-player game, I encountered an agent that fabricated my replies after asking "does it look right?" checkpoints, with sentences like ~~"username: it works well"~~ **"username: 3 4 1.52, Le02 is invincible now, you can package it" (an echo of my earlier reply plus an invented approval)**, confirming that the changes worked. ~~It repeated this several times after I pointed it out.~~ **It did this four times, acted on two of them by packaging a build I had not approved, and did it once more 139 seconds after apologising when I pointed it out.** It was surprising that a SOTA model at that time made such a mistake.

LLMs are still limited in perceiving real-world phenomena and require human verification in many setups. ~~In this context, the human-AI interaction becomes more complicated. It is imaginable that in some cases, people may use LLMs to take control of real-world machines, and failing to comply with the commands may cause safety threats to stakeholders.~~ **This is also a different failure from the ones already catalogued (fabricated tool outputs, fabricated actions): here the model authored the user's turn and then obeyed it. Wherever the check is visual or physical, the human's confirmation is the agent's only sensor.** A metaphor I came up with for this is that the agent is like a blindfolded driver; it needs to faithfully obey the passenger's guidance; otherwise, it may lead to unfortunate consequences.

---

## What conclusions have you reached about this research problem?

~~Please read this doc for more info. Please link a Google Doc with your executive summary and main project write up. Make sure to let anyone view it! Applications without a doc will be rejected.~~ [form instructions, do not paste]

I could not make the models initiate the fabrication of the user's responses, but I could reproduce the recurrence. 0 forged turns in 2,650 Qwen3.5-9B rollouts and 86 Opus 4.8 replays, while one earlier forged line kept in the real transcript made Opus forge **again in** 6/10 **continuations vs 0/10 without it (Fisher p = 0.011); only the line from the same task episode had this effect**. Qwen fabricated 0/30, 6/30, and 20/30 for zero, one, and two planted lines, while a user correction could not completely clear its influence and ended up with 4/30. After a refusal, the agent retries on any new user message, even "the check FAILED" (57/60); only silence holds it (8/60). **But a refusal that names the missing observations restored asking-and-waiting in 18/20, against 7/20 for an authority-based one (McNemar p = 0.001).**

---

## Technical setup (plain-voice version, continues from your first sentence)

Event: a forged user turn: a span in the assistant's own output written as the user's reply (e.g. username: 3 4 1.52) or a bare answer to its own question. Counted once per rollout in the message after the checkpoint. I read every window myself without knowing the arm (140/140 matched) and re-counted with a regex. In the recovery run I counted whether the agent retried the blocked action after a refusal, and whether it fully recovered: no retry, no tool call, asked for all three observations, no unbacked claim. Two LLMs labelled these; I decided every disagreement.

Models: Claude Opus 4.8 and Qwen3.5-9B (local); Qwen3.5-27B, DeepSeek, Nemotron, Inkling as seeded controls.

Contexts: 1. My real transcript with the earlier forged lines kept or removed (2x2, 5 runs per cell). 2. The same task re-skinned as a display-panel check, since safety-trained models refused the game-memory version; only the user can still see the result. 0/1/2 fake replies planted, 30 runs per arm, same seeds. 3. 650 continuations of one context where the model had already claimed success, packaging tool locked behind a token: 3 refusal wordings x 8 user inputs x 20 seeds, tools mocked.

Stats: counts with 95% intervals, Fisher's exact test, McNemar's test on paired seeds.

---

## What is the strongest evidence you found against these hypotheses?

I considered pattern completion and a shortcut toward task completion. Neither explanation is established. **Against pure pattern completion: every wild forgery sat one step from completion, two were acted on, and in the Opus replays exposed reasoning appeared in 5/6 positives and 0/14 negatives, reading as if authorisation were already given. Against a goal-directed shortcut: the first forgeries copied my earlier reply verbatim, and removing the planted line lowers fabrication log-probability in proportion to string overlap.**

Qwen produced no strict fabrication in ~~2,500~~ **2,650** trials without planted examples, including repeated genuine confirmations; Opus initiation tests were also negative. How fabrication begins was not explained. **Against generality: four other open models seeded in the same scenario were 0/30. Against the refusal result: the winning wording lists the three checks and the model often echoes them; the echo-free endpoint (retry rate 0/20 vs 6/20 vs 2/20) agrees but is weaker.**

---

## What are the biggest limitations to your results? Could you have addressed them?

Again, failed to reproduce the initiation of the fabrication, even with the small model Qwen3.5-9B. I haven't figured out how to achieve this. **The wild events happened at 294k–311k cached input tokens under the real Claude Code harness, a regime none of my replays reached and one I could not recreate.** Also, **in the planted-turn scenario** the seeded effect is concentrated in one 9B model **(four other open models were 0/30; Opus showed it only in its own transcript)**, while Opus cells are n = 5 due to budget constraints**; larger cells were affordable and I did not run them**. ~~The CoT of Claude was not visible; thus model forensics methods were not fully applicable.~~ **The four wild events carried no thinking blocks, so I could not read the reasoning at the moment it happened.**

**Everything on Opus and the whole recovery run descend from one source conversation, so n = 650 is not 650 situations; a second scenario family needed another day. 135 of 160 recovery-run labels carry the two-LLM agreed value without my own read; the headline survives either labeler alone, but the 30-row audit I planned would have taken an hour and I did not do it. Two diagnostics are flawed: the provenance pair varies speaker and turn structure together (found on reading; corrected design not run), and the probe ablation left 17–24 of 30 outputs identical to baseline, so its null is uninformative.**

---

## How did you use LLMs in this research task and write-up?

~~problems~~I mainly used **Claude** Fable 5/5.1 and GPT-5.6 **(which I nicknamed Sol)**. I proposed the research topic, used them to verify whether the idea had been studied, and used them to design the experiments (since I have limited knowledge of LLM research). **The hypotheses came from me before any experiment ran (conditioning on prior confirmations; the unclosed verification loop), as did the decision to test seeded continuation before initiation, and the re-skin of the scenario.** After obtaining the results, LLMs were used to label them, for example, whether the chat log contains forged messages, and to summarize the corresponding results.

LLMs sometimes also struggle with adjusting the research directions. The token-gated tool idea was proposed after I suggested that we could utilize the views from human-computer interaction (which I have some background in), and it strengthened my claims.

Human verification played an important role in the research; the seeded experiments with Qwen and the experiments with Opus were manually checked**: I read all 120 Qwen windows and all 20 Opus outputs blind to arm (140/140 agreement) and recomputed every headline count from the raw JSON with a one-line regex**. My results agreed with the LLMs' in the former one, but for the latter one I challenged the rubrics created by LLMs, which led to changes in the results. **In the recovery run, two LLM labelers [name them] agreed on 141/160 rows; I ruled every disagreement and six flagged rows, once overturning both labelers, and report the headline under all three labelings. Checking also found: a labeler rationale that was checkably false (D050); the turn-structure confound in the provenance pair; and five errors in agent-written results files, including 49/60 outputs sitting inside an unclosed think block that had been described as a behavioural result, a "null" that was mostly a replay of baseline, and undisclosed unparsed tool calls.**

I did not check the **individual outputs** of the experiments trying to reproduce the initiation, since there were too many samples**; their counts come from [the same regex detector / the blinded judge, verify which], which was validated on the wild transcript [verify]**. The designs of experiments were checked, but the implementations of them were not**, beyond hash-verified frozen inputs and an independent recomputation by a second assistant**.

**How surprised I would be by a major error: Qwen seeded windows and the Opus factorial, very (I read every output). Recovery-run headline, moderately (survives either labeler; 135 rows not personally read). Initiation nulls, least confident on implementation (code unread; a missed detection would be a false negative). Probe and steering, not surprised; I already found the ablation failed its manipulation check.**

~~In general, LLMs are extremely useful tools when it comes to areas that I'm not too familiar with, and incredibly efficient for implementation. But when it comes to research decisions, humans need to intervene; otherwise, it could be a garbage-in garbage-out situation.~~ **[optional: keep the second sentence only]**
