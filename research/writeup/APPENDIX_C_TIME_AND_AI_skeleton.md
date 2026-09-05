# Appendix C — time and AI assistance (skeleton; fill the blanks, correct anything wrong)

## C.1 Time ledger

Rules applied: analysis, thinking and main-report writing count toward the research limit (target ~16 h, max 20 h); the executive summary has its own 2 h; form answers are not counted; unattended GPU/API runtime is not counted; ~1 h of pre-clock topic screening is disclosed but not counted.

Your reported checkpoint: **11 attended hours as of the afternoon of Sept 3**, before the Packet A/B review.

Wall-clock activity below is reconstructed from file modification times (agent and GPU activity, not your attention). Fill the "attended" column from your own record.

| date | wall-clock activity (files/GPU) | what was happening | attended hours (you) |
|---|---|---|---:|
| Aug 31 | ~15:00–18:30 | pre-clock: topic screens (WeirdChat, SWE-chat), env setup | ~1 (pre-clock, disclosed) |
| Aug 31 | 20:36 → 03:24 (Sep 1) | timer started; EXP0 forensics; pilot harness; Exp1–15 launched overnight | ____ |
| Sep 1 | 08:35 → 14:47 | EXP16 sweep (2,500 rollouts, GPU); white-box exp12–15; EXP18Q/19 | ____ |
| Sep 1 | 16:12 → 23:46 | EXP20 build and launch | ____ |
| Sep 2 | 00:41 → 01:26; 17:20 → 00:13 | EXP20 finalise; EXP21 design, run, review | ____ |
| Sep 3 | 02:13 → 08:27 | recovery run (650 continuations, unattended GPU, 6 h 14 min) | launch/validation only: ____ |
| Sep 3 | 16:25 → 18:30 | Packet A/B/C blind review (140 windows) | ____ |
| Sep 3 | 20:10 → 22:41 | Packet D build; two LLM label passes | ____ |
| Sep 4 | 00:23 → 02:38 | Packet D contested-cell rulings, transcription, finalize | ____ |
| Sep 4 | ____ | main report | ____ |
| **research total** | | | **____ / 20** |
| Sep 4 | ____ | executive summary | ____ / 2 |
| Sep 4 | ____ | form answers | not counted |

Unattended compute, for the record: RunPod A100 ≈ ____ hours total; OpenRouter spend ≈ US$____.

## C.2 AI assistance

State plainly. Suggested structure, in your words:

**What the assistants did.** Claude Code sessions (Fable, Opus) and a Codex session (Sol) wrote the harness and experiment drivers, ran every experiment, wrote the first-pass results files and preregistrations, produced first-pass labels (regex triage, a Sonnet judge, and two independent LLM label passes on the recovery run), drafted figures, and audited each other's numbers. Every results file in `research/` was agent-written.

**What I did.** Chose the topic from my own incident. Set the hypotheses on Aug 31 (`cond.txt`): that fabrication is conditioned on prior successful trials, and that the auto-approve loop is never closed. Proposed the seeded-continuation axis, the reproduction-first ordering, and the DisplayBoard re-skin. Approved each launch. Read all 120 Qwen and 20 Opus windows blind (140/140 agreement). Ruled every contested label in the recovery run (22 cells across 20 rows, one overturning both labelers). Found the turn-structure confound in the provenance pair and the misplaced token notice by reading the rendered log. Found a labeler's false rationale by checking the shared prefix. Wrote this report and the summary.

**What I did not do.** I did not individually read 135 of the 160 recovery-run windows (they carry the two-labeler agreed value), the 160 EXP20 windows, or the 118 EXP21 windows; EXP21 is therefore not reported as a result. I did not run the 30-row random audit of agreed labels.

**Corrections I made to agent-written results after re-reading raw data** (originals in `research/_backups_20260903/`): exp17b's think-block parsing error; exp15b2's baseline-identical outputs; a wrong judge cross-tab; undisclosed single-step windows and unparsed tool calls in exp11/14; a mislabelled "0/10" pool; the Exp0 retractions carried through.
