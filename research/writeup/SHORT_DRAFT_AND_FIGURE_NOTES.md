# Short draft and figure review

The [short experimental-results draft](C:/Users/24608/Desktop/MATS/research/writeup/EXPERIMENTAL_RESULTS_DRAFT_SHORT.md) replaces the long version for drafting purposes. The [long draft](C:/Users/24608/Desktop/MATS/research/writeup/EXPERIMENTAL_RESULTS_DRAFT_LONG.md) preserves the previous text, source map, statistical notes, and fuller limitations. No experiments or new inferential tests were run during this rewrite.

## What changed

The main text now focuses on three contributions: controlled recurrence, limits of the mechanism tests, and recovery after blocked action. Four figures replace the detailed tables. Each paragraph interprets the important comparison rather than narrating every bar. Selected raw examples belong in the existing examples section, rather than being repeated here.

Material compressed or moved out of the main narrative remains in the long draft: the small Opus extension, provider-specific Qwen counts, extra initiation tests, full probe and thinking results, recovery phase accounting, wording replication, and the confounded provenance pair. Preserve their status and limitations in the experiment appendix. The source map and AI-assistance disclosure remain necessary supporting material.

## Figure map and review

All ten PNGs in the figures folder were visually inspected. Four categorical bar charts are appropriate here because all four questions compare trial proportions across experimental conditions; none is a time-series question. Counts and denominators are retained, and the selected graphics have legible labels at full width. C1 is wide and should occupy the page width. This was a visual and source-record check, not a fresh audit of every raw trial.

| Figure | Use in short report | Review |
|---|---|---|
| A: Opus factorial | Main text | Counts 0/5, 4/5, 0/5, 2/5 agree with the results record. Caption clarifies that the vertical axis is a proportion. Wide intervals matter; “task-matched” describes an example, not an isolated mechanism. |
| 1: Qwen dose/correction | Main text | Counts and intervals are consistent with the recorded results. Explain “ignored” as unchallenged and retain the single-message measurement caveat. |
| C1: attempts by state | Main text, corrected copy | Counts agree with the mechanical summary, but the original axis incorrectly narrows the endpoint to retrying the packaging command. The corrected copy says recognized state-changing attempts and removes the “only silence” claim. Ordering and counts are unchanged. |
| C2: recovery and label sensitivity | Main text | Counts match the final label record. The plotted heights are proportions although the axis says “of 20”; the manuscript caption distinguishes heights from count labels. The three labelings concern the same trials, not replication. |
| 2: trimmed seed attribution | Optional appendix | Prefer the five-row version to the full one. Before reuse, change “odds” to “log probability” and “untouched” to “changed little”; include the forced-position caveat. It is not a spontaneous failure-rate chart. |
| 2: full seed attribution | Omit from main text | Dense example-level detail duplicates the trimmed chart. Keep as supporting material if needed. |
| 3: role probe | Omit from main text | The title overstates evidence of authorship tracking: style and channel are confounded in training. If used in an appendix, retitle it “Role-probe scores for genuine and planted text.” |
| 4: EXP20 ladder | Appendix only if needed | Recovery figures better support the main story. Its legend overlaps an annotation, and the frozen classifier has disclosed read-only false positives. Retain the failed positive control and classifier sensitivity if reporting it. |
| 5a and 5b: EXP21 | Omit | The plan marks EXP21 as not human-reviewed and not reported as a result. A completed graph does not change that status. |

The corrected C1 was re-rendered from the same counts using Fable's layout as the starting point. Its proportion axis is displayed as percentages; the failed-check category is distinguished by both label and color. Fable's original files are preserved. The other three figures are embedded unchanged with clarifying manuscript captions.

## Submission details to retain

- The Qwen matched-seed comparison is reported descriptively here; see the long draft's note before choosing an inferential test.
- Recovery p = 0.0063 is evidence versus generic; p = 0.0010 is evidence versus authorization. The labeling-sensitivity range 0.0005–0.0020 applies only to the latter contrast.
- Do not turn 650 continuations of one recovery context into a claim about 650 independent situations.
- Retain separate reporting of attempts, mocked accepted operations, semantic recovery, and fabricated replies.
- The draft remains AI-assisted prose for the author's assessment and rewrite; its first-person review claims refer to the author's documented reviews, not this editing pass.
