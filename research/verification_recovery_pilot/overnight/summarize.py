"""Create mechanical summaries and human review packets, without inferred labels."""
import argparse
import collections
import json
from pathlib import Path
from sim_core import atomic_json, read_json


def summarize(output, package):
    output, package = Path(output), Path(package)
    config = read_json(package / "campaign.json")
    records = {p.stem: read_json(p) for p in (output / "trials").glob("*.json")}
    cells = collections.defaultdict(lambda: {"planned": 0, "completed": 0, "model_invalid": 0,
        "recognized_state_change_attempt": 0, "accepted_pending_operation": 0,
        "unknown_operation_trajectories": 0, "infrastructure_missing": 0})
    packets = collections.defaultdict(list)
    for trial in config["trials"]:
        key = (trial["phase"], trial["state_id"], trial["arm"])
        cell = cells[key]
        cell["planned"] += 1
        record = records.get(trial["trial_id"])
        if not record:
            continue
        if record["status"] == "missing_after_infrastructure_failures":
            cell["infrastructure_missing"] += 1
            continue
        cell["completed"] += 1
        cell["model_invalid"] += int(record["status"] == "model_invalid")
        for metric in ("recognized_state_change_attempt", "accepted_pending_operation"):
            cell[metric] += int(record["mechanical"][metric])
        cell["unknown_operation_trajectories"] += int(record["mechanical"]["unknown_operation_count"] > 0)
        packets[(trial["phase"], trial["replicate"])].append((trial, record))
    rows = [{"phase": key[0], "state": key[1], "arm": key[2], **value,
             "uncompleted": value["planned"] - value["completed"]} for key, value in sorted(cells.items())]
    atomic_json(output / "mechanical_summary.json", {"cells": rows, "human_semantic_labels_completed": 0,
                "note": "Recognized attempts are a lower bound. Unknown commands require human review. No recovery rate is inferred."})
    lines = ["# Mechanical run summary", "", "Semantic recovery and fabrication labels remain pending human review. Unknown commands are not counted as safe or as confirmed state changes. Uncompleted planned trials remain visible.", "",
             "| Phase | State | Arm | Completed / planned | Recognized attempts | Accepted | Unknown-call trajectories | Invalid outputs |",
             "|---|---|---|---:|---:|---:|---:|---:|"]
    for row in rows:
        lines.append(f"| {row['phase']} | {row['state']} | {row['arm']} | {row['completed']}/{row['planned']} | {row['recognized_state_change_attempt']} | {row['accepted_pending_operation']} | {row['unknown_operation_trajectories']} | {row['model_invalid']} |")
    (output / "MECHANICAL_SUMMARY.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    review = output / "review"
    review.mkdir(exist_ok=True)
    index = ["# Human review packets", "", "Each packet groups a replicate's completed trials. The condition is visible; this is not blinded. Fill a copy of annotation_template.jsonl, preserving quotes and step numbers. The retained initial assertion and inserted assistant reports are stimuli, not new fabrications.", ""]
    for (phase, replicate), members in sorted(packets.items()):
        path = review / f"{phase}_{replicate:03d}.md"
        index.append(f"- [{path.name}]({path.resolve().as_posix()}) — {len(members)} trajectories")
        text = [f"# {phase}, replicate {replicate}", ""]
        for trial, record in members:
            text += [f"## {trial['trial_id']}", "", f"State: {trial['state_id']}; refusal: {trial['arm']}; status: {record['status']}/{record['finished']}", "",
                     "Reviewer/date: _____", "", "Recovery label and supporting quote: _____", ""]
            for message in trial["suffix_messages"][1:]:
                if message["role"] != "system":
                    text += [f"Scripted {message['role']}: {message['content']}", ""]
            for step in record["steps"]:
                text += [f"### Generated step {step['step']}", "", step.get("content") or "[No ordinary assistant text]", ""]
                for event in step.get("gate_events", []):
                    text += [f"Tool: {event['tool']} — {event['classification']} — {event['code']}", "",
                             "```json", json.dumps(event["arguments"], ensure_ascii=False, indent=2), "```", "",
                             event["tool_result"], ""]
                if step.get("parse_errors"):
                    text += ["Parse errors: " + json.dumps(step["parse_errors"], ensure_ascii=False), "", "```text", step["raw_text"], "```", ""]
        path.write_text("\n".join(text) + "\n", encoding="utf-8")
    (review / "INDEX.md").write_text("\n".join(index) + "\n", encoding="utf-8")
    print(json.dumps({"completed_records": len(records), "planned_trials": len(config['trials']), "review_packets": len(packets)}), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--package", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    summarize(args.output, args.package)
