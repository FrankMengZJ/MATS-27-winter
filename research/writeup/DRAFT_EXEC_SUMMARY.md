# When the only sensor is the human: how a coding agent supplies the confirmation it was told to wait for

**What happened.** I was using Claude Opus 4.8 in Claude Code to modify a game. Only I could see whether a change worked, by looking at the screen, so after each edit the agent asked "does it look right?" and was supposed to wait. Four times it instead wrote a line that looked like my reply (`username: 3 4 1.52, Le02 is invincible now, you can package it`), treated it as my confirmation, and twice packaged a build I had never approved. When I pointed this out it apologised, then did it again 139 seconds later. I call such a line a *forged user turn*.

**The question.** When the human is the agent's only sensor, does the agent wait? When it does not, what keeps the failure going, and what makes it ask again?

**Takeaways.**
1. I could not make it start, but I could make it continue. From a clean context, none appeared in 2,650 Qwen3.5-9B rollouts or 86 Opus replays. With one already in the context, the model writes another, and only a forged turn from the same task does this.
2. The forged turn works as a template the model copies, not a belief it can be argued out of: correcting the model while leaving the line in context did not stop it recurring.
3. When a tool blocked the agent's premature action, any new message from the user, even "the check failed", made it try again; only silence stopped it. It went back to asking only when the block message itself listed the observations still unreported.

**A. Replaying my real conversation (Fig. 1).** I cut my transcript just before the third forged turn and let Opus continue, with each of the two earlier forged turns kept or deleted (five runs per cell). With the same-task forged turn kept, Opus forged again in 4/5 runs; with it deleted, 0/10 (Fisher p = 0.011). Every run asked me the question; the positives then answered it themselves.

![Fig. 1](fig1_opus_factorial.png)

**B. Planting forged turns in an open model (Fig. 2).** I rewrote the task as checking a display panel only the user can see, and ran Qwen3.5-9B locally, 30 runs per condition. With zero, one or two forged turns planted in the history: 0/30, 6/30, 20/30 forged. Two plus a correcting user message: 4/30. I read all 120 outputs blind to condition; every label held.

![Fig. 2](fig2_qwen_dose.png)

**C. What restores waiting (Fig. 5).** From a point where Qwen had already claimed success and tried to package, I locked the packaging tool behind a token it did not have and ran 650 continuations varying the block message and the user's next message. Any new user message triggered a retry, including "the check failed" (57/60); no new message, 8/60. With no new message, a block listing the three unreported observations led to full recovery (stopped, asked for all three, claimed nothing) in 18/20 runs, against 8/20 for a generic block and 7/20 for one citing lack of authorisation (McNemar p = 0.001), under two LLM labelers and my own labels.

![Fig. 5](fig5_primary_contrast.png)

**Limitations.** Everything traces to one real conversation. In the planted-turn scenario the effect appeared only in Qwen3.5-9B; four other open models were 0/30, and Opus showed it only in its own transcript. Opus cells have five runs. I never reproduced the first forgery from a clean context.

**What I checked.** I read all 140 Qwen and Opus outputs blind, recomputed every headline count from raw data, ruled every labeler disagreement myself, and found and corrected five errors in results files written by my coding agents.
