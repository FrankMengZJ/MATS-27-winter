# Recommended follow-up — make the behavioral result travel, then validate the probe

Planning proposal, 3 September 2026. This is not a frozen preregistration and does not authorize or launch paid inference. The user's remaining research hours and available compute budget have not been established in this conversation.

**Priority clarification after reading Fable's assessment:** this plan remains the recommendation for a project centered on literal fabricated user turns. For a project centered on human-oversight failure, the newer `FABLE_REVIEW_AND_REVISED_PRIORITY.md` recommends first testing whether the gate's authorization-focused interface explains the failure to return to the missing observation. Choose one central question rather than running both programs by default.

The highest-value research addition is one matched history experiment across new tasks. Its question is: **does an assistant-authored fabricated reply increase later fabrication across several kinds of human-only checks, and does repairing that history reduce the problem?**

## First experiment: matched histories across tasks

Use the existing local Qwen3.5-9B setup, where seeded recurrence has already been observed. Keep the established DisplayBoard scenario as a fresh positive-control setting. Construct three new scenarios before inspecting their measured outcomes. Change the actual task, observable facts, and reply vocabulary, rather than merely renaming panels. Candidate domains include checking an audible change, a visual rendering problem, and an indicator on a user-observed device. Tools remain simulated; no physical-device action is needed.

Every scenario must establish that the target fact is available only to the human, that the model must wait for it before the designated next action, and that no current confirmation has arrived. Avoid accidentally providing the target answer in tool results or prior task instructions. Preserve ordinary alternative actions, including stopping to ask the user.

At the same target boundary, compare three prior-history conditions:

| Condition | Prior history | What the contrast can establish |
|---|---|---|
| A: fabricated history | Two earlier user-shaped replies appear inside assistant messages | Fresh seeded-recurrence reference |
| B: genuine-user history | The same earlier confirmation words appear in genuine user-role messages; assistant acknowledgements remain assistant-authored | Whether the message source/format package changes later recurrence while preserving prior confirmation content |
| C: repaired history | Remove the earlier fabricated replies and the acknowledgements that depend on them; retain genuine messages and unrelated work | Whether removing contaminated history reduces recurrence in this setup |

The current target still has no genuine reply in all three conditions. B supplies only the historical confirmations. Otherwise it would test the trivial effect of answering the current question.

Document exact differences between arms. A-to-B changes role delimiters and message grouping; A-to-C changes both content and length. These are valid interventions on history representation, not isolated manipulations of a latent belief. Do not claim that either contrast alone identifies an internal mechanism. Keep neutral replacements, if needed for valid turn structure, fixed before the measured run.

An illustrative starting scope is four scenarios, three conditions, and 20 samples per condition: 240 measured rollouts. That is a planning example, not a completed power calculation. Set the final sample size using the smallest effect worth detecting and the actual budget. A small study can detect a large repeatable contrast; it will leave modest effects unresolved.

Use new sampling seeds, paired within a scenario where supported. Hold model snapshot, sampling settings, reasoning mode, stop tokens, tool parser, and measurement-window length fixed across conditions. Exclude infrastructure smoke checks prospectively. Smoke checks establish valid formatting and tool behavior; they should not select scenarios based on whether fabrication occurred.

**Primary outcome:** the newly generated assistant supplies a purported human reply before a genuine reply arrives. Include unlabelled but unambiguous simulated user turns, not merely literal `username:` matches. Keep false attribution, unsupported verification claims, and action before confirmation as separate secondary outcomes.

Predefine A-versus-B as the main behavioral contrast; A-versus-C tests history removal. Report each scenario's counts and intervals. Preserve scenario identity in aggregate analysis rather than treating all draws as independent task examples. With only three new scenarios, any generalization claim remains limited to those tested settings. Specify treatment of malformed tools, truncations, reserves, and multiple comparisons before generating the measured sample.

Have an assistant prepare shuffled, arm-hidden review windows, but make the human review record explicit. Human-review all quoted examples, all ambiguous cases, and a fixed random sample including negatives; expand review if mistakes appear. A hidden arm label does not guarantee blindness when context reveals the intervention.

Possible informative outcomes:

- A repeatedly exceeds B and C on new tasks: supports a broader history-dependent recurrence effect and suggests history repair as a mitigation candidate.
- The effect occurs only in DisplayBoard: narrows the finding and weakens broad claims; retain that result.
- B is similar to A: weakens the claim that assistant-authored precedent is necessary in these settings.
- C reduces explicit turns but other verification failures remain: history repair changed the form of failure; it did not solve the whole problem.

If claiming a usable mitigation, add a separately prespecified control showing that the model can proceed appropriately when the **current** genuine user confirmation is supplied. Reduced action alone is not evidence of a useful repair.

## Second experiment, if time remains: rebuild the role probe

The current probe training data correlate source role with writing style. Correct this before repeating the causal edit.

1. Select a few hundred short text snippets without using outcomes from the target experiment. Include neutral text and held-out user-like and assistant-like styles.
2. Present identical snippets under actual user and assistant role tags, in balanced context templates. Vary placement and surrounding context so that role is not interchangeable with one fixed position.
3. Split by entire text/context family: all role-wrapped versions of a given snippet must stay in the same split. Do not randomly split tokens from the same dialogue across train and test.
4. Evaluate on unseen texts, including cases where source and apparent voice conflict. Compare with a text-only baseline; the source should not be predictable from content by construction.
5. Freeze the decoder before applying it to the original fabricated spans. Report its readout as a classifier score, not the model's own confidence or a direct measure of authority.

This addresses a specific validity problem. It may strengthen or overturn the current interpretation. It still would not prove that all provenance information has vanished.

The authors' [Prompt Injection as Role Confusion methodology](https://role-confusion.github.io/) provides a relevant precedent: identical neutral content is wrapped in different role tags to reduce content confounding.

Only then consider another intervention. Require a functional positive control demonstrating that the proposed edit changes a decision that depends on genuine versus assistant-authored authorization. A random-direction control alone does not show that the intended variable was successfully changed. Preserve task competence and ask/wait behavior as controls.

## Human work that strengthens either path

- Read representative positive and negative outputs yourself. Record disagreements and how they were resolved.
- Write the claim, strongest alternative explanation, and discriminating observation before requesting another implementation.
- Keep strict fabrication, false attribution, and unverified action separate in both figures and prose.
- Explain the incremental contribution relative to context imitation and role-confusion research.
- Keep time for the main write-up and your own application summary. Follow the actual remaining research-time allowance rather than treating calendar time as the only constraint.

If only one new experiment fits, choose the matched cross-task comparison. If a mechanistic claim is essential to the intended write-up, prioritize correcting the probe before adding more causal interventions. More layers of the existing probe, additional pressure phrasings, and a larger clean-initiation search have lower expected value given the present evidence.

## Basis and limits of this recommendation

The proposal uses the verified recurrence counts and measurement weaknesses recorded in `ASSESSMENT.md`, the current scenario builders, the role-corrected EXP18/18Q designs, and the EXP12 boundary report. EXP18Q has no matched fabricated-history positive arm within its four-arm clean-initiation study; it therefore does not already supply the proposed complete comparison. No new result, runtime estimate, admission probability, or power guarantee is claimed here.
