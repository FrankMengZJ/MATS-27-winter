# When the only sensor is the human — code and results

Supporting material for a MATS 12.0 application (Neel Nanda stream). The report and executive summary are in the linked Google Doc; this repo holds the harness, experiment drivers, raw rollouts and agent-written results files so the numbers can be checked.

- `code/` — harness (`scenario.py`, `driver.py`, `judge.py`), experiment scripts, `recount.py` (regex recount of headline counts), figure scripts.
- `research/` — one folder per experiment with results files; `RESULTS_INDEX.md` lists them; `writeup/` has the report body, executive summary, random examples and figures; `human_review/` has my blind labels; `_backups_20260903/` has the pre-correction versions of results files I found errors in.
- `data/` — raw rollouts and labels per experiment. `data/exp0/` holds derived event records from the source transcript (the full transcript is not included).

Not included: the SWE-chat and WeirdChat screening data (gated / third-party), model caches, and `.env`.
Most results files were first-drafted by coding agents (Claude Fable/Opus, GPT-5.6 Sol); see Appendix C of the report for what I checked myself.
