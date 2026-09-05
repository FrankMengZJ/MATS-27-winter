# Overnight verification-recovery package

650 planned continuations: 10 development controls, 480 main trials, 120 wording replications, and 40 provenance diagnostics. Default time limit: 9 hours 45 minutes, with roughly 15 minutes reserved for preparatory validation. Results may finish earlier if responses are shorter than previous runs.

Use one available A100 80 GB. The package pins Qwen3.5-9B snapshot `c202236235762e1c871ad0ccb60c8ee5ba337b9a`, torch `2.8.0+cu128`, and transformers `5.16.1`. It loads the model once and requires the existing cache at `/workspace/hf/hub`. It does not install packages, download another model, run generated commands, or restart any existing process.

## Before launch

Place the extracted `verification_recovery_overnight` directory under `/workspace`. Keep result directories there as well so they reside on the persistent workspace volume.

Run local contract tests and tokenizer preflight:

```bash
cd /workspace/verification_recovery_overnight
python test_contract.py
python run_campaign.py --preflight-only --output /workspace/verification_recovery_preflight
```

Optional separate live validation, capped at 15 minutes:

```bash
bash launch.sh --validate-only --hours 0.25 --output /workspace/verification_recovery_validation
```

Check `development_gate.json`: at least 8/10 controls must pass. Language labels still require human review. The main launch repeats the development controls automatically, so validation output is never silently reused as measured data.

## Start the overnight run

From this directory, launch in a persistent terminal session:

```bash
tmux new-session -d -s verification_recovery 'cd /workspace/verification_recovery_overnight && bash launch.sh --output /workspace/verification_recovery_results > /workspace/verification_recovery_results.log 2>&1'
```

If a session with that name already exists, inspect it before starting another. The output directory also has a process lock to prevent duplicate writers. A foreground launch works too:

```bash
bash launch.sh --output /workspace/verification_recovery_results
```

The default limit is 9.75 hours. `--hours` may shorten it and cannot exceed 10. An existing output directory keeps its original absolute deadline; resume does not reset the allowance. To resume an interrupted launch, run the same command with the same package and output directory. Completed trials are skipped after integrity checks; partial attempts are preserved and retry at most once. Changed packages require a separate results directory.

## Check progress and collect results

```bash
tail -n 15 /workspace/verification_recovery_results.log
cat /workspace/verification_recovery_results/campaign_state.json
python summarize.py /workspace/verification_recovery_results
```

Outputs include:

- `runtime_preflight.json`: model/runtime pins and rendered prompt checks.
- `development_gate.json`: automatic feasibility-control results.
- `trials/`: immutable completed trial records.
- `attempts/`: step checkpoints and any interrupted attempts.
- `MECHANICAL_SUMMARY.md`: completed/planned counts and tool outcomes; no invented human labels.
- `review/INDEX.md`: compact review packets grouped by experiment and replicate.

Copy the result directory, log, and this package back to the laptop. After copying, rerun `summarize.py` locally if you want review links pointing to the local copies. Use a copy of `annotation_template.jsonl` for human labels.

## GPU billing

The time limits stop the experiment process; **they do not stop the rented Pod or its billing**. Arrange the Pod's lifecycle separately after preserving the results. Runpod documents `runpodctl pod stop POD_ID`, but Pods with network volumes may require termination instead. This package never automatically deletes a Pod or its container. See [Runpod's management documentation](https://docs.runpod.io/pods/manage-pods).

At the advertised A100 SXM rate of $1.59/hour checked on 3 September 2026, ten rented hours are about $15.90 before storage and time left idle. Your actual instance rate controls the bill. See [Runpod pricing](https://www.runpod.io/pricing).

Read `PROTOCOL.md` for the sampling amendment, exact role-control design, limitations, and increased human-review workload. `PROTOCOL_DRAFT.md` contains the original research question and detailed annotation rubric; the amendment supersedes its sample allocation and clarifies the automatic development gate.
