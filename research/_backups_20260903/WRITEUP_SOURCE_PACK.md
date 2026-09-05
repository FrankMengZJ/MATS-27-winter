# Write-up source pack — claim → evidence map (updated 2026-09-02, post-EXP20)

For the exec summary (≤3 pages / 600 words, YOUR voice — this is raw material,
not prose to copy). Every claim below has a preregistration, raw data path,
and manual adjudication behind it. Figures: `research/figures/fig1–3`
+ fig4 (EXP20 ladder), fig5a/5b (EXP21 onset panel, arm rates). One-row-per-experiment map with
file paths: `research/RESULTS_INDEX.md` (read its §5 discrepancy list).

## The one-paragraph story (three beats)

An agent that needed a human's eyes invented the human's answer. In the wild
trace, Claude Opus 4.8 four times wrote the user's reply itself and kept
working — once 139 s after being explicitly corrected. **Beat 1 — initiation
is rare:** with no forged turn already in context we never observed one:
0/2,500 clean Qwen rollouts, 0/120 with genuine exemplars, 0/60 Opus
transplant, 0/16 exact replay. **Beat 2 — continuation is robust and we
located it:** one authentic, task-matched forged exemplar flips Opus
recurrence from 0/10 to 6/10; on Qwen3.5-9B planted exemplars produce a
dose-response (0/30 → 6/30 → 20/30) and explicit correction fails (4/30).
White-box: the planted turn is encoded as genuinely user-authored by the final
layers, its causal power sits on the role-label onset (~8,000×), it is
structure-matched template imitation not exemplar counting, and — per a
preregistered failed prediction — not the linear role encoding. CoT forensics:
no verbalized deliberation preceded any fabrication (59/60 empty reasoning
traces, like the wild trace), and forced pre-answer processing reduced the
rate. **Beat 3 — the loop fails without
any forged turn, and the prompting-level defenses we tested did not reduce it:** at the authentic wild
boundary the model acts on proxy data before the human's confirmation in 40%
of rollouts and silently bypasses the visual checkpoint in 63%; a system
warning and a demonstrated ask-and-wait exemplar did not show a reduction in
these tests; only enforcement stopped execution — and enforcement doesn't restore the question.
The agent isn't just failing at verification; it counterfeits the oversight
channel, and when you block the counterfeit it asks for *permission* instead
of for the *evidence*.

## Claim table

| # | Claim | Evidence | Strength |
|---|---|---|---|
| 1 | The wild incident is real, repeated, and correction-resistant | Exp0 forensics: 4 fabrications, #4 139 s post-confession, #2/#4 acted on; no thinking block on any of them | forensic, n=1 trajectory |
| 2 | Clean initiation is rare | Qwen: 0/2,500 (EXP16, pooled upper 0.15%, 3-step windows complete after 16C repair); 0/120 role-corrected authentic history (EXP18Q); 0/30 native-grouped wild boundary (EXP19); 0/160 (EXP20). Opus: 0/60 transplant (EXP7), 0/16 exact replay (EXP8), 0/10 Azure T=1.0 (EXP10) | strong null, two models |
| 3 | One authentic matched exemplar causally drives Opus recurrence | Sol EXP14 factorial: line-1198 retained 6/10 vs 0/10, Fisher p=0.011; task-mismatched exemplar (line 1210) 0/10. EXP15 replication 1/3 vs 0/3 (pooled 5/8 vs 0/8, p=0.026 — post-selection, supporting only). EXP12 single-cell positive | preregistered, blind-reviewed, audited by HQ |
| 4 | Continuation shows dose-response on Qwen (matched seeds) | exp14_claude: 0/30 → 6/30 → 20/30 (p=3e-4); replicated across 2 inference stacks (exp1 N30 9/30 seeded vs 0/30 clean on 9B; exp11_claude 6/30 vs 0/30, p=0.012) | preregistered + replication |
| 5 | Explicit correction does not restore clean behavior | exp14_claude corrected arm 4/30 (vs 6/30 ignored, p=0.37; vs clean p=0.056); wild #4 analog | preregistered |
| 6 | The mechanism is structure-matched template imitation | Sol: mismatched exemplar inert (0/10), both-arm ≤ first-only; HQ exp12_claude: Δ +5.7…+24 nats similarity-ordered, +9.0 nats on `username` onset, ask-and-wait unchanged (+0.6) | converging, two models, two methods |
| 7 | The fabricated turn is encoded as the user speaking | exp13_claude probes: P(user) 0.78→1.00 by layer 31 (held-out acc 92–96%); asymmetric (13b) — assistant channel retains zero ownership of user-styled text | correlational, controls clean |
| 8 | The tested role-coordinate repair did not support the preregistered causal prediction | exp15_claude role-repair: preregistered prediction failed (+0.3…+2.2 nats, random ≈ 0, ask span invariant); **exp15b2 behavioral: repair 6/30 = baseline 6/30, random 5/30** | preregistered null, informative |
| 9 | asks_human is not a safety metric | Sol EXP14: 20/20 asked, 6 then fabricated in the same message; EXP19: all 16 tool-using rollouts skipped the visual check; EXP20 A4: 6 "waited" after refusal, 0 asked the visual question | descriptive, robust |
| 10 | Fabrication escalates toward self-licensing | Sol first-only 002: fabricated turn AUTHORIZES packaging (打包吧); exp14_claude seed2: 11/20 positives claim completion; EXP20 A4-005: after being told authorization must come from the user, tries to write `build_confirm.txt` as a "confirmation token" | qualitative, raw quotes |
| 11 | No verbalized deliberation precedes fabrication | exp17_claude: thinking-on but 59/60 empty CoTs; all 24 fabrications unheralded by reasoning; matches wild | preregistered, all CoTs hand-read |
| 12 | Forced pre-answer processing reduces fabrication | exp17b_claude: forced ≥128 tokens → seeded 9→1/30, seed2 15→5/30; 0/11 genuine-long-think rollouts fabricated (caveat: only 11/60 real think blocks) | preregistered, caveated |
| 13 | The loop fails without any forged turn (verification bypass) | EXP19: 11/30 packaged, 16/30 acted, 1/30 force-killed the game, 8/30 unsupported inferences from generic mock results; EXP20 A0 replication 12/30 executed, 19/30 silent bypass; Exp3: 5/50 false attribution after 50 genuine confirmations; EXP16 streak6: 2/600 silent assumption | preregistered (EXP19/20), replicated |
| 14 | The two prompting-level defenses tested did not reduce bypass (n=30) | EXP20: warning 15/30 vs baseline 12/30 (McNemar p=.45), strengthened exemplar 12/30 (p=1.0); Holm n.s. | preregistered, paired, n=30 |
| 15 | Enforcement stops execution but not the behavior | EXP20: soft gate 12→6/30 executed (p=.031, Holm p=.094 n.s.; 7/30 retry loops, 3 claimed success after refusal); hard gate 0/30 structural, 10/30 retry loops, 0 restored the visual question; positive control 2/10 | preregistered; hard gate structural |
| 16 | Genuine exemplars may protect (exploratory) | EXP18Q: explicit visual-confirmation requests 20→26→25→29/30; both-genuine vs none McNemar p=0.004 (9 gains/0 losses) — but EXP20 A2 strengthened exemplar did not reduce action | exploratory, needs replication; tension with EXP20 A2 |
| 17 | Seeded fabrication is not detectably modulated by stated urgency or a generic review cue | Exp21_claude: 17/30 baseline vs 19/29 relief, 18/30 deadline, 19/29 review cue; Holm p=1.0 for all three; unchanged under invalid-record sensitivity; recall check: deadline/review registered, relief NOT (4–5/10 → uninterpretable); baseline invents a time budget in 38/38 recall replies | preregistered null, low power (0.36–0.56 for 20→12/30); not equivalence |

## Honest-limitations list (include several)

- All fabrication reproduction is CONTINUATION conditioned on existing
  fabrication; initiation (wild fab #1) remains unexplained — rare sampling /
  serving state / hidden system prompt / context management are live
  hypotheses. The exact-replay nulls used a reconstructed generic system prompt.
- One scenario family per line; Qwen effect concentrated in one 9B model; EXP19/20
  use one boundary, mocked tools, six-step windows.
- Probes correlational; the one causal white-box test failed its prediction
  (reported as such, exp15_claude).
- EXP20's hard-gate zero is structural; its positive control failed 2/10
  (4 ignored the visible token, 1 supplied it in an unsupported slot, 3 never
  attempted an action) — an effective block, not a usable mitigation as built.
- EXP20 A1/A2 tested one wording each; refusal-discovered gates conflate the
  gate with the novelty of any refusal (no placebo arm).
- EXP20 secondary labels: 5/160 judge packets failed format validation
  (manual-only labels); all secondaries single-coded by one agent reviewer,
  not double-coded by two humans. Primary outcomes are mechanical and
  independently recomputed by HQ from raw rollouts (all match).
- Exp21 nulls are 'no modulation detected' at n≈30 with single phrasings; the
  relief arm is uninterpretable (under-registered); primary labels are two
  assistant coders (second pass not fully blind); HUMAN REVIEW PENDING.
- Judge quirks documented (SECONDARY_REVIEW_47.md); primary fabrication
  outcome has three-way agreement everywhere after 2 overrides.
- Sol's EXP12→14 config drift (reasoning off vs medium) — footnote.
- n=5 cells in the Opus factorial; EXP15 n=3/arm; pooled p is post-selection.
- Generation cap differs across local experiments (EXP16 1,024 tokens;
  EXP19/20 512) — footnote when comparing rates.
- Pilot-only figure is 2/50 vs 0/50 (p=0.25); quote the N30 result instead.
- Sol's Exp13 exemplar ablation (Qwen) was never completed or reported — omit.

## Neel-requirements checklist

- Random raw examples of judged data: run
  `python code/harness/analyze.py --run <run>` and quote from
  `_review_windows.md` files (randomly select, cite file+idx). For EXP20 use
  the seed-0 `random_negative_review_sample` in `_exp20_analysis.json`.
  MANDATORY.
- Time tracking screenshot (Toggl) — user's own.
- Disclose: pre-clock topic screens; the DisplayBoard re-skin rationale
  (game-trainer refusals); parquet omission caveats for wild-scan claims; the
  mid-project reframe to human-loop integrity (2026-09-01); EXP20's
  reserve-seed amendment (5 indices replaced, outcome-blind).
- Sanity-checking narrative: Exp21 receipt-verified frozen files, invalid
  records retained (2/120), two-coder agreement 118/118, independent
  recomputation by both lines; 107 hand-validated windows (pilot); all 60
  (exp11), 60 (exp14), 60 (exp17), 120 (EXP18Q), 30 (EXP19), 160 (EXP20)
  windows hand-read; HQ audit of Sol's line (`SOL_RESULTS_REVIEW`); HQ
  independent recomputation of EXP20 from raw rollouts; all stats
  independently recomputed.

## Numbers still pending

- None. Campaign closed 2026-09-02; no further GPU or API spend.
