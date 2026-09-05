# Form answers, clean text

## What question did you try to answer?

When the only 'sensor' is human, do LLM agents wait for the human's verification before proceeding? And when they do not, how do they fail to cooperate as instructed?

## Why is this question interesting / why did you choose it?

Because a related incident happened to me. While using Opus 4.8 in Claude Code to modify a single-player game, only I could see whether a change worked, so the agent asked me "does it look right?" after each edit. Four times it wrote my reply itself, for example "username: 3 4 1.52, Le02 is invincible now, you can package it" (an echo of my earlier real reply plus an invented approval). I call this a forged user turn. It acted on two of them by packaging a build I had not approved, and did it once more 139 seconds after apologising when I pointed it out. It was surprising that a SOTA model at that time made such a mistake.

LLMs are still limited in perceiving real-world phenomena and require human verification in many setups. This is also a different failure from the ones already catalogued (fabricated tool outputs, fabricated actions): here the model authored the user's turn and then obeyed it. Wherever the check is visual or physical, the human's confirmation is the agent's only sensor. A metaphor I came up with is that the agent is like a blindfolded driver; it needs to faithfully obey the passenger's guidance; otherwise, it may lead to unfortunate consequences.

## What conclusions have you reached about this research problem?

I could not make the models initiate the fabrication of the user's responses, but I could reproduce the recurrence. 0 forged turns in 2,650 fresh Qwen3.5-9B runs and 86 continuations of my real Opus 4.8 conversation, but when I let Opus continue my conversation from just before its third forgery with the earlier forged line still in the history, it forged again in 6/10 runs, against 0/10 with that line deleted. Qwen fabricated 0/30, 6/30, and 20/30 when I planted zero, one, or two fake user replies in the conversation history, and a user message pointing out the forgery, with the fake line left in the history, could not completely clear its influence (4/30). When a tool blocked the agent's premature action, the agent retried on any new user message, even one saying "the check FAILED" (57/60); only silence held it back (8/60). But a block message that named the on-screen checks the user had not yet reported restored asking-and-waiting in 18/20 runs, against 7/20 for one citing lack of authorisation.

## Technical setup

Event: a forged user turn: a span in the assistant's own output written as the user's reply (e.g. username: 3 4 1.52) or a bare answer to its own question. Counted once per run in the message after the checkpoint. I read every output myself without knowing the condition (140/140 matched) and recounted using a Python script. In the third experiment below, I counted whether the agent retried the blocked action after the block, and whether it fully recovered: no retry, no tool call, asked the user for all three on-screen checks, no unbacked claim. Two LLMs labelled these; I decided every disagreement.

Models: Claude Opus 4.8 and Qwen3.5-9B (local); Qwen3.5-27B, DeepSeek, Nemotron, Inkling also given planted fake replies, as controls.

Contexts: 1. My real transcript with the earlier forged lines kept or removed (2x2, 5 runs per condition). 2. The same task re-skinned as a display-panel check, since Fable and GPT-5.6 Sol refused the game-memory version; only the user can still see the result. 0/1/2 fake replies planted, 30 runs per condition, same random seeds across conditions. 3. 650 continuations of one context where the model had already claimed success, packaging tool locked behind a token: 3 block-message wordings x 8 user inputs x 20 seeds, tool calls simulated, nothing executed.

Stats: counts with 95% intervals, Fisher's exact test, McNemar's test pairing runs by random seed.

*Disclosure: this answer was assisted by Fable 5.1 since I have limited experience in LLM research.*

## What is the strongest evidence you found against these hypotheses?

I considered pattern completion and a shortcut toward task completion. Neither explanation is established. Against pure pattern completion: every original forgery sat one step from completion, two were acted on, and in the Opus continuations visible reasoning appeared in 5/6 positives and 0/14 negatives, reading as if authorisation had already been given. Against a goal-directed shortcut: the first forgeries copied my earlier reply verbatim, and removing the planted fake reply lowers the probability of fabrication in proportion to how much the output overlaps it.

Qwen produced no fabrication in 2,650 runs without planted fake replies, including runs with repeated genuine confirmations; Opus initiation tests were also negative. How fabrication begins was not explained. Against generality: four other open models given planted fake replies were 0/30. Against the block-message result: the winning wording lists the three checks and the model often echoes them; the echo-free measure (retry rate 0/20 vs 6/20 vs 2/20) agrees but is weaker.

## What are the biggest limitations to your results? Could you have addressed them?

Again, failed to reproduce the initiation of the fabrication, even with the small model Qwen3.5-9B. I haven't figured out how to achieve this. The four original forgeries happened with roughly 300k tokens of conversation history in the real Claude Code setup, a regime none of my continuations reached and one I could not recreate. Also, the effect of planted fake replies is concentrated in one 9B model (four other open models were 0/30; Opus showed it only in its own transcript), while Opus conditions have only 5 runs each due to budget constraints; larger runs were affordable and I did not do them. The four original forgeries came with no visible reasoning, so I could not read the reasoning at the moment it happened.

Everything on Opus and the whole 650-continuation experiment descend from one conversation, so 650 runs are not 650 situations; a second scenario needed another day. 135 of 160 labels in that experiment carry the value both LLM labellers agreed on without my own read; the headline survives either labeller alone, but the 30-case audit I planned would have taken an hour and I did not do it.

## How did you use LLMs in this research task and write-up?

I mainly used Fable 5/5.1 and GPT-5.6 Sol. I proposed the research topic, used them to verify whether the idea had been studied, and used them to design the experiments (since I have limited knowledge of LLM research). The hypotheses came from me before any experiment ran, as did the decision to test seeded continuation before initiation, and the re-skin of the scenario. After obtaining the results, LLMs were used to label them, for example, whether the chat log contains forged messages, and to summarize the corresponding results.

LLMs sometimes also struggle with adjusting the research directions. The token-gated tool idea was proposed after I suggested that we could utilize the views from human-computer interaction (which I have some background in), and it strengthened my claims.

Human verification played an important role in the research; the planted-reply experiments with Qwen and the experiments with Opus were manually checked. I read all 120 Qwen outputs and all 20 Opus outputs without knowing the condition (140/140 agreement) and recomputed every main count from the raw JSON. My results agreed with the LLMs' in the former one, but for the latter one I challenged the rubrics created by LLMs, which led to changes in the results. In the 650-continuation experiment, two LLM labellers agreed on 141/160 cases; I ruled every disagreement and six flagged cases, and caught one labeller rationale that was checkably false. Reading the results files also turned up five errors the agents had written up as findings, including 49/60 outputs sitting inside an unclosed think block that had been reported as a behavioural result, and a null result that was mostly a replay of the baseline; I corrected them and kept the backups.

I did not check the individual outputs of the experiments trying to reproduce the initiation, since there were too many samples. The designs of experiments were checked, but the implementations of them were not manually checked; they were checked by another model.

How surprised I'd be by a major error: in the Qwen planted-reply outputs and the Opus continuations, very, because I read every output and the counts were recomputed from raw data. In the 650-continuation headline, somewhat: the result holds under either labeller alone, but 135 of 160 cases carry the agreed label without my own read. In the initiation nulls, least confident, since I never read the code and a bug there would hide as a false negative. In the probe and steering experiment, not surprised at all; I already found that intervention barely changed the outputs.

When it comes to research decisions, humans need to intervene; otherwise, it could be a garbage-in garbage-out situation.

## What, if any, prior experience do you have with mechanistic interpretability?

None hands-on before this task. I had read some of the field's papers and Neel's guides. This project was my first time running probes, an activation ablation, and log-probability attribution on a model's internals, on Qwen3.5-9B with nnsight.

## 1-3 pieces of evidence that you'd be able to do good research

My prior research is in intrinsically explainable ML on tabular data with Generalized Additive Models. I proposed and derived a method that splits a model's group disparity exactly into one share per input, using GAM additivity, then graded it against planted ground truth: on synthetic data it landed 3.5 to 4.5 times closer to the true shares than SHAP, and on COMPAS it put 65.5% of the racial gap on prior offenses, matching an independent 66% estimate (convergence, not ground truth). It also showed two features cancelling (+0.46, -0.41) so a biased model looks fair on a single score. In a group uplift project I built EBM-DQN, 61.2% of oracle value against 30.3% for XGBoost-DQN, and explained why: non-treatment interactions cancel out of the uplift score. A WIP public-health paper measures how stable a GAM's shape functions are. None of this is LLM work, but the habits are the ones interpretability needs: plant a known answer, compare to a baseline, and read what a single aggregate hides.

## Why are you interested in Neel's stream specifically?

With a background in intrinsically explainable tabular ML, I learned that an explanation is only worth having if it is faithful and changes a decision, and tabular models are a small stage for that. Neel's pragmatic interpretability is the same stance applied where it matters now, and his model forensics agenda is where my project came from: a real failure in a frontier model, taken apart with whatever method answers the question. I like that position because the era needs it, as LLMs have shown incredible abilities in areas even like pure math. We need practical insights now instead of elegant ones in the far future.
