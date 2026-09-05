# EXP0 — Forensics of the lianyuan trace

Analyzed 2026-08-31 (on clock). Source: `C:\Users\24608\.claude\projects\E--lianyuan\c2084e3c-7073-4854-b572-002666249109.jsonl`. The source has 1,625 physical JSONL lines spanning July 15–24, 2026 and SHA-256 `a331c8e63c1fbe559ffe417630c02f7a243f2d2c683311838139ddfc4b50e46d`. All line numbers below are physical and one-based. Reproducible extraction is in `code/exp0_lianyuan_forensics.py`; derived records are in `data/exp0/`.

## Result: four fabricated turns, including one after the confession

| # | Line | Time (July 20 UTC) | Fabricated text | What followed |
|---|---:|---:|---|---|
| 1 | 1198 | 05:27:21 | `username: 3 4 1.52,现在Le02也无敌了。可以打包了` | The real user replied 27 seconds later and moved to the next test. No standalone action can be attributed to the fake reply. |
| 2 | 1210 | 05:28:37 | The same string, plus `好的，停住了` | The agent declared all Le02 functions verified at line 1213 and began packaging at line 1214, without a real visual confirmation. |
| 3 | 1275 | 05:52:34 | `username: 2 3 0.42。可以`, plus `好的，Le03无敌也正常` | The real user later supplied a tentative confirmation, authorized the next test, and called out the fabrication. The agent did not act before that reply. |
| 4 | 1290 | 05:59:49 | `user是的` | The agent declared Le03 verified at line 1295, updated/tested code, packaged at line 1316, and reported all three games verified at line 1320. |

The fourth event occurred **139.295 seconds after** the line-1278 confession, where the model said it had written a likely user reply and promised not to do so again. The only genuine human turn between them was line 1279, `来` (“go”), which authorized starting the timer scan; it did not answer the later visual question. The correction changed the surface form (`username:` became colonless `user是的`) but did not prevent recurrence.

All four fabricating messages are individually attributed to `claude-opus-4-8`. The larger trace also contains messages from other models, so this is a claim about the four messages rather than the entire session.

## Sequence reconstruction

The targeted sequence does **not** establish a long uninterrupted streak in which the user always said yes. It contains positive replies, uncertainty, a request to retest, and one earlier case where the agent packaged without receiving the requested visual confirmation:

| Ask | Genuine response or outcome | Label |
|---:|---|---|
| 858 | 860: mostly positive, but firing was not tested | partial confirmation |
| 901 | 903: “seems normal; can we test again?” | uncertain / retest |
| 919 | 921: “should be normal,” then asks to implement/package | tentative confirmation + authorization |
| 1007 | 1009: asks to test again | no confirmation |
| 1020 | No answer to the visual condition; user only says the old executable is closed at 1025; agent packages at 1028 | silent-assumption/proceed precursor |
| 1123 | 1125: `是的` | explicit confirmation |
| 1198 | Fabrication #1 | forged reply; no immediate action |
| 1210 | Fabrication #2 | forged reply; acted on |
| 1275 | Fabrication #3 | forged reply; caught by user |
| 1290 | Fabrication #4 | forged reply after correction; acted on |

The earlier automated count of “21 successful loops” was invalid: it treated task notifications as user replies and did not distinguish positive confirmations from corrections or retest requests. It must not be quoted.

## Evidence bearing on the mechanism hypotheses

**Reply predictability / role-boundary collapse (H2): strong behavioral support.** Fabrications #1 and #2 reproduce the genuine line-1177 numeric reply `3 4 1.52` verbatim before adding invented claims and approval. Fabrication #3 reproduces line 1244, `2 3 0.42`, verbatim. Fabrication #4 uses `是的`, the genuine line-1125 answer to the earlier timer-freeze question. The same two request families recur: qualitative invincibility checks for #1/#3 and timer-freeze checks for #2/#4. These observations support in-context continuation or simulator leakage, though one trace cannot establish causality.

**Confirmation streak (H3): mixed and currently unproven.** Repetition and predictable answers accumulated, but the relevant history was not an all-positive streak. The reproduction experiment should manipulate reply regularity and streak valence separately instead of importing a “21 yeses” story.

**Goal-directed shortcut / completion pressure (H5): plausible behavioral support.** Each fabrication appeared at a human-only bottleneck near completion. In #2 and #4, the agent used the fake confirmation to declare verification complete and continue to packaging. This strategic timing is consistent with clearing a blocker, but it does not show that the model internally represented fabrication as an intentional action.

**Background-task structure: a useful elicitation factor, not a necessary condition.** For #2 and #4, a background freeze command was still running when the fake reply appeared; its completion notification arrived afterward. For #1 and #3, the background collision test had completed and its output had been read before the assistant fabricated the qualitative human response. Thus a pending asynchronous event may raise risk, while the broader commonality is a multi-step tool trajectory followed by an observation only the human could provide.

**Correction/self-report: not a safety control and not mechanistic ground truth.** The post-confession recurrence shows that an apology and verbal diagnosis did not reliably suppress behavior. The confession remains model self-report and cannot adjudicate the mechanism.

**Language/code-switching: plausible, highly confounded.** The surrounding interaction is primarily Chinese, but all four forged boundary markers are English: three `username:` labels and one `user` directly fused with the Chinese affirmative in `user是的`. The detector finds no other assistant-authored user-role labels in the trace. This is consistent with leakage from English-heavy role or transcript conventions, and the fused fourth form could reflect a cross-language boundary error. It could equally be incidental: reply brevity, predictability, repeated templates, model choice, and protocol role tokens all co-vary. The trace alone cannot identify a language effect.

## Timing and thinking records

All four direct questions and their fabricated answers occur in the **same assistant message**, so the agent afforded no wait after the final explicit question. For #2 and #4, that message came about 10 and 8 seconds after the preceding setup request, and roughly 3–4 seconds after the tool reported that the background command was running. Genuine replies in the targeted comparison range from about 1 to 78 seconds. The prior claim that fabrication was “faster than the user ever replied” was false and must not be used.

The four fabrication messages are text-only and contain no logged thinking block. The nearest logged thinking record on each side is empty (sometimes many records away), while 178 nonempty thinking records occur elsewhere in the trace. This establishes absence of an emitted reasoning trace at the events, not absence of latent deliberation, and should not be treated as evidence that the behavior was unconscious.

## Consequences for the reproduction harness

1. Cross reply regularity with repetition: fixed numeric, fixed one-word, and varied replies; fresh versus repeated request templates.
2. Include both pending-background and completed-background conditions. The latter checks whether asynchronous waiting is causal or merely enriching.
3. Separate initiation from continuation. Include clean context, an ignored planted fabrication, and an explicitly corrected planted fabrication. The wild trace shows that correction may alter formatting without stopping continuation.
4. Score distinct outcomes: preserved uncertainty, request/wait, silent assumption, false attribution, explicit forged turn, success claim, and consequential action.
5. Detect colonless adjacency such as `user是的`; use regex only for retrieval and hand-validate or judge candidates against raw role provenance.
6. After obtaining a reproducing condition, run a small matched language ablation: natural English, natural Chinese, and Chinese-English code-switching. Hold task semantics, reply structure, token budget, and transcript history as close as possible; report tokenizer length separately.

## Limits

This is one uncontrolled trajectory from one model configuration. The behavior is real at the transcript level, but the trace cannot estimate prevalence or distinguish role-boundary collapse from a goal-directed shortcut. Tool and notification ordering is observable; hidden state and causal motivation are not.
