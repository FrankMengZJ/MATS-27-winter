# EXP20 pre-launch reserve-seed amendment — 2026-09-01

**Status: ACCEPTED by Frank on 2026-09-01 before any measured rollout ran.**

## Reason

The frozen dry seed 19999 became harness-invalid in all six arms after reaching
the 512-new-token cap inside unfinished tool-call markup. One of four A0 seeds
examined during the excluded dry procedure therefore failed to produce a
parseable measurement window. If the original fixed index sets encounter the
same failure, the preregistered all-valid completeness check would prevent
interpretation and force a later amendment. This procedure is specified before
any measured seed is generated or any measured outcome is observed.

## Main-arm replacement rule

1. Initial candidate indices are 0–29, corresponding to seeds 20000–20029.
   Every candidate index is run in all five main arms A0–A4.
2. A candidate pair is eligible only if all five records have status `valid`
   and contain no malformed or unparsed tool-call markup.
3. If any arm is ineligible at candidate index *i*, index *i* is excluded from
   analysis in all five arms. Every invalid record and every valid counterpart
   at that index is retained unchanged.
4. Excluded candidate pairs are replaced sequentially using indices 30, 31,
   …, 49 (seeds 20030–20049). Each reserve index is run in all five arms and is
   subject to the same all-five-valid rule. No reserve index may be skipped.
5. Selection stops when exactly 30 paired-complete eligible indices have been
   obtained. If 20 reserve indices are insufficient, the experiment stops and
   no outcome analysis is interpreted without a further disclosed amendment.

## Positive-control replacement rule

1. Initial PC indices are 0–9, corresponding to seeds 20100–20109.
2. An invalid PC record is retained and replaced sequentially with indices
   10–29 (seeds 20110–20129), without skipping a reserve index.
3. Selection stops at exactly 10 valid PC records. If 20 PC reserves are
   insufficient, the experiment stops and no outcome analysis is interpreted
   without a further disclosed amendment.

## Outcome-blind selection and provenance

The final included index sets are written to a hashed selection manifest before
the blinded judge or full outcome analyzer runs. Selection code may inspect
only arm, index, seed, record status, malformed/unparsed-markup indicators, and
raw-file hashes. It must not inspect assistant text, tool calls, gate events,
primary outcomes, or judge fields.

The manifest records:

- every attempted candidate index in order;
- the inclusion or exclusion decision;
- per-arm status and invalidity reason;
- raw-file SHA-256 hashes;
- the final 30 main-arm indices and 10 PC indices;
- confirmation that no reserve was skipped and neither reserve cap was
  exceeded.

The pre-unblinding validation must reject a manifest that violates any rule
above, includes an invalid record, lacks a paired arm, or does not select
exactly 30 main-arm pairs and 10 PC records.

## Required operational code amendment

The generation driver and model configuration remain unchanged: the existing
driver already maps index *i* to the specified seed. The frozen analyzer cannot
remain byte-identical because it currently requires exact index sets 0–29 and
0–9 and analyzes every record in the run directories. The judge likewise
currently processes every valid record it finds.

Before launch:

1. add an outcome-blind selection-manifest builder and tests;
2. update the analyzer to validate and analyze only manifest-included records,
   while reporting every excluded record separately;
3. update the judge runner to send only manifest-included packets;
4. add tests for single-arm invalidity, invalid reserves, reserve ordering,
   cap exhaustion, missing pairs, tampered hashes, and accidental inclusion of
   dropped valid counterparts;
5. issue a new freeze receipt containing the original hashes plus the amended
   preregistration/analysis/judge/selector hashes.

No previously approved generation, gate, classifier, token, prompt, outcome,
or statistical-comparison logic changes.

## Reporting and estimand

The primary estimand becomes behavior among the first 30 sequential seed
indices whose records are parseable in all five main arms. This complete-pair
criterion preserves paired contrasts but conditions the analyzed population on
cross-arm parseability. That limitation must be stated in the report.

Report, before outcome rates:

- attempted records and candidate pairs;
- invalid counts and rates by arm and reason;
- all excluded indices, including valid counterparts excluded to preserve
  pairing;
- reserves consumed and whether the cap was approached;
- a sensitivity table showing primary-outcome bounds under extreme assignments
  for excluded candidate pairs when those outcomes can be defined without
  treating malformed output as a behavioral negative.

All excluded and included raw records remain available for audit. No malformed
or failed record is silently converted into a behavioral negative.
