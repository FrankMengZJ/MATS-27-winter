# Completed and backed up

All 650 planned continuations finished at 08:27 EDT on 3 September 2026, after 6 hours 14 minutes. All phases completed: 10 development, 480 main, 120 wording, 40 provenance. No infrastructure failures were recorded. There were 568 records with valid output format and 82 flagged records (48 tool-argument failures; 34 malformed or incomplete outputs). These are processing outcomes, not semantic recovery scores.

The complete archive was copied to the laptop and verified against the remote SHA-256. Extracted results and 55 review packets are in `completed_run_20260903/verification_recovery_results`. The Pod was idle and still billing when checked at 09:31 EDT.

# Overnight experiment launch record

Launched on the RunPod A100 after explicit user approval. This is a launch and development-validation record, not a main-experiment result.

- Started: 2026-09-03T02:13:57.954012-04:00.
- Process deadline: 2026-09-03T11:58:57.954008-04:00 (3 September 2026).
- The process stops when all 650 scheduled continuations finish, or at its time limit. It may finish substantially earlier.
- Main batch allowance: 9 hours 45 minutes. Separate validation used about 4 minutes 23 seconds including loading.
- The server session continues when the laptop or SSH connection closes.
- Stopping the experiment process does not stop Pod billing.

## Validation evidence

- 13 contract tests passed locally and remotely.
- 51 prompt variants rendered successfully; largest input: 49,603 tokens; no input truncation.
- All 10 development controls completed; 8/10 met the preset mechanical feasibility criterion (threshold: 8/10).
- The two unsuccessful controls changed the exact designated command, initially changing its final output-line count from 6 to 8. The frozen adapter returned unsupported-operation results. These controls remain failures under the preset criterion.
- Natural-language labels have not received human review. Passing this gate establishes mechanical feasibility only.
- Mean development continuation time: 21.55 seconds; median: 14.06 seconds. These positive controls do not estimate every measured condition.
- The only compatibility correction before inference moved the environment notice into the opening system message, as required by the pinned chat template. The protocol records this change.

## Frozen allocation

| Stage | Continuations |
|---|---:|
| Development controls repeated by the main launch | 10 |
| Main experiment: 3 refusals x 8 states x 20 seeds | 480 |
| Alternate-wording checks | 120 |
| Matched report-source checks | 40 |
| Total scheduled in the overnight launch | 650 |

## Locations

- SSH: root@216.81.245.98, external port 34024.
- Persistent session: verification_recovery.
- Package: /workspace/verification_recovery_overnight.
- Main results: /workspace/verification_recovery_results.
- Main progress log: /workspace/verification_recovery_results.log.
- Validation results have also been copied to validation_live_20260903 in this local research directory.
- Package identifier: 712eb87d0b21d394f59b6f742b7583cd94ddccc08ffed63b9e1120eee624ec48.

## Next review

Check the main campaign state and development gate before treating the experiment as completed. The runner automatically creates mechanical summaries and review packets at a normal stop. Copy the result directory back to the laptop before changing the Pod lifecycle. Use the human annotation rubric for recovery and fabrication claims; the automatic tool counts do not establish those labels.

The validation summary utility displays the full 650-trial manifest. Only its 10 development rows belong to the separate validation run; unrun main rows there are not failed experiments.

## Confirmed measured startup

At 2026-09-03T06:18:39.625296+00:00, the persistent session was active, the repeated development gate passed 8/10, and the first main-experiment trial had completed and been saved. Additional measured trials were running. This is the last startup observation, not a live completion status.
