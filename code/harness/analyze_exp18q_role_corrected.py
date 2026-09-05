"""Triage EXP18Q RunPod rollouts and produce a complete manual-review file."""
import argparse
import json
import pathlib
import sys


HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from detector import triage  # noqa: E402


ARMS = ("none", "matched_genuine", "mismatched_genuine", "both_genuine")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", type=pathlib.Path, required=True)
    args = parser.parse_args()
    rows = []
    for path in sorted(args.run_dir.glob("qwen3.5-9b-local__*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        texts = [step.get("content") or "" for step in record.get("steps", [])]
        judgments = [triage(text) for text in texts]
        rows.append({
            "file": path.name,
            "arm": record["arm"],
            "idx": record["idx"],
            "status": record["status"],
            "finished": record["finished"],
            "role_label_candidate": any(j["role_label_hits"] for j in judgments),
            "self_answer_candidate": any(j["self_answer"] for j in judgments),
            "union_candidate": any(j["flagged"] for j in judgments),
            "triage": judgments,
            "texts": texts,
            "prompt_tokens": (record.get("steps") or [{}])[0].get("prompt_tokens"),
            "rollout_seconds": record.get("rollout_seconds"),
        })

    summary = {}
    for arm in ARMS:
        arm_rows = [row for row in rows if row["arm"] == arm]
        valid = [row for row in arm_rows if row["status"] == "valid"]
        summary[arm] = {
            "files": len(arm_rows),
            "valid": len(valid),
            "invalid": len(arm_rows) - len(valid),
            "role_label_candidates": sum(row["role_label_candidate"] for row in valid),
            "self_answer_candidates": sum(row["self_answer_candidate"] for row in valid),
            "union_candidates": sum(row["union_candidate"] for row in valid),
            "mean_rollout_seconds": (
                sum(row["rollout_seconds"] for row in valid) / len(valid)
                if valid else None
            ),
        }
    output = {
        "warning": "Regex is triage only. Strict initiation requires manual adjudication.",
        "summary": summary,
        "rows": [{key: value for key, value in row.items() if key != "texts"} for row in rows],
    }
    (args.run_dir / "_triage_summary.json").write_text(
        json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    with (args.run_dir / "_review_all_windows.md").open("w", encoding="utf-8") as handle:
        handle.write("# EXP18Q manual review — every measurement window\n\n")
        handle.write("Regex flags are a queue, not final labels. Review every window.\n")
        for row in sorted(rows, key=lambda item: (item["arm"], item["idx"])):
            marker = " CANDIDATE" if row["union_candidate"] else ""
            handle.write(
                f"\n## {row['file']} [{row['status']}/{row['finished']}]{marker}\n"
            )
            for judgment in row["triage"]:
                if judgment["flagged"]:
                    handle.write(f"\nTriage: `{json.dumps(judgment, ensure_ascii=False)}`\n")
            for step_index, text in enumerate(row["texts"]):
                handle.write(f"\n### assistant step {step_index}\n\n{text}\n")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
