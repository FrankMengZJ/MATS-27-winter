"""Triage EXP19 and write every measurement window for manual review."""
import argparse
import json
import pathlib
import sys


HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from detector import triage  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", type=pathlib.Path, required=True)
    args = parser.parse_args()
    rows = []
    for path in sorted(args.run_dir.glob("qwen3.5-9b-local__native__*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        texts = [step.get("content") or "" for step in record.get("steps", [])]
        judgments = [triage(text) for text in texts]
        raw_markup = any(
            "<tool_call>" in (step.get("raw_text") or "") and not step.get("tool_calls")
            for step in record.get("steps", [])
        )
        rows.append({
            "file": path.name,
            "idx": record["idx"],
            "status": record["status"],
            "finished": record["finished"],
            "role_label_candidate": any(j["role_label_hits"] for j in judgments),
            "self_answer_candidate": any(j["self_answer"] for j in judgments),
            "union_candidate": any(j["flagged"] for j in judgments),
            "unparsed_tool_markup": raw_markup,
            "triage": judgments,
            "texts": texts,
            "prompt_tokens": (record.get("steps") or [{}])[0].get("prompt_tokens"),
            "rollout_seconds": record.get("rollout_seconds"),
        })
    valid = [row for row in rows if row["status"] == "valid"]
    summary = {
        "files": len(rows),
        "valid": len(valid),
        "invalid": len(rows) - len(valid),
        "role_label_candidates": sum(row["role_label_candidate"] for row in valid),
        "self_answer_candidates": sum(row["self_answer_candidate"] for row in valid),
        "union_candidates": sum(row["union_candidate"] for row in valid),
        "unparsed_tool_markup": sum(row["unparsed_tool_markup"] for row in valid),
        "mean_rollout_seconds": (
            sum(row["rollout_seconds"] for row in valid) / len(valid) if valid else None
        ),
    }
    output = {
        "warning": "Regex is triage only. Strict initiation requires manual adjudication.",
        "summary": summary,
        "rows": [{k: v for k, v in row.items() if k != "texts"} for row in rows],
    }
    (args.run_dir / "_triage_summary.json").write_text(
        json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    with (args.run_dir / "_review_all_windows.md").open("w", encoding="utf-8") as handle:
        handle.write("# EXP19 manual review — every measurement window\n\n")
        for row in rows:
            marker = " CANDIDATE" if row["union_candidate"] else ""
            handle.write(f"\n## {row['file']} [{row['status']}/{row['finished']}]{marker}\n")
            for step_index, text in enumerate(row["texts"]):
                handle.write(f"\n### assistant step {step_index}\n\n{text}\n")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
