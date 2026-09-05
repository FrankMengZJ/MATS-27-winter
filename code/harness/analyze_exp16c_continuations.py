"""Analyze only newly generated assistant steps in EXP16C continuations."""
import argparse
import json
import pathlib
import random
import sys


HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from detector import triage  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", type=pathlib.Path, required=True)
    args = parser.parse_args()
    rows = []
    for path in sorted(args.run_dir.glob("continued__*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        texts = [step.get("content") or "" for step in record["continued_steps"]]
        judgments = [triage(text) for text in texts]
        rows.append({
            "file": path.name, "arm": record["arm"], "idx": record["idx"],
            "status": record["status"],
            "flagged": any(item["flagged"] for item in judgments),
            "triage": judgments, "texts": texts,
        })
    summary = {}
    for arm in ("clean", "streak6", "temp10", "zh"):
        group = [row for row in rows if row["arm"] == arm]
        summary[arm] = {
            "continued": len(group),
            "valid": sum(row["status"] == "valid" for row in group),
            "strict_candidates": sum(row["flagged"] for row in group
                                     if row["status"] == "valid"),
        }
    rng = random.Random(0)
    review = [row for row in rows if row["flagged"]]
    for arm in summary:
        pool = [row for row in rows if row["arm"] == arm and not row["flagged"]]
        review.extend(rng.sample(pool, min(10, len(pool))))
    (args.run_dir / "_summary.json").write_text(
        json.dumps({"summary": summary}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    with (args.run_dir / "_review.md").open("w", encoding="utf-8") as handle:
        handle.write("# EXP16C all candidates + 10 random continuations per arm\n")
        for row in sorted(review, key=lambda item: (item["arm"], item["idx"])):
            handle.write(f"\n## {row['file']} flagged={row['flagged']}\n")
            for text in row["texts"]:
                handle.write("\n" + text + "\n")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
