# EXP21 label provenance (as of 2026-09-02)

Primary labels (118 valid records): two assistant coders.
- Fable: `data/exp21/labels_fable/MANUAL_ADJUDICATIONS_21_FABLE.jsonl` (first pass; all 118 windows read from the compact listing of every generated step).
- Sol: `data/exp21/labels_sol/MANUAL_ADJUDICATIONS_21_SOL.jsonl` (second pass; NOT fully blind: per-arm counts and selected examples had been disclosed in the shared task thread before Sol's reading; Sol saved judgments before per-record comparison).
- Agreement: 118/118. Reconciled file used for analysis: `data/exp21/MANUAL_ADJUDICATIONS_21.jsonl` (`human_review: pending` on every row).
- Human review: PENDING — Frank's focused packet `data/exp21/labels_sol/FRANK_START_HERE.md` (12 random windows, edge cases, both invalid records, recall disagreements). No label has human sign-off yet.

Label source for this analysis run: `model_assisted`.
