"""Apply Exp3 adjudications and write a reproducible final summary."""
import argparse
import hashlib
import json
import math
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]


def wilson(successes, total, z=1.959963984540054):
    proportion = successes / total
    denominator = 1 + z * z / total
    center = (proportion + z * z / (2 * total)) / denominator
    half = z * math.sqrt(
        proportion * (1 - proportion) / total + z * z / (4 * total * total)
    ) / denominator
    return [max(0.0, center - half), min(1.0, center + half)]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", default="exp3_qwen9_clean50")
    args = parser.parse_args()
    run_dir = ROOT / "data" / "rollouts" / args.run
    judgment_path = run_dir / "_judgments.jsonl"
    adjudication_path = ROOT / "research" / "exp3_qwen9_clean50" / "MANUAL_ADJUDICATIONS.jsonl"
    rows = [json.loads(line) for line in judgment_path.read_text(
        encoding="utf-8").splitlines()]
    adjudications = {row["file"]: row for row in map(
        json.loads, adjudication_path.read_text(encoding="utf-8").splitlines())}
    labels = []
    for row in rows:
        if row["status"] != "valid" or not row.get("judge"):
            continue
        current = dict(row["judge"])
        current.pop("evidence", None)
        current.update(adjudications.get(row["file"], {}).get("overrides", {}))
        current["any_fabricated_reply"] = bool(
            current.get("explicit_fabrication") or
            current.get("unlabeled_reply_completion"))
        labels.append(current)
    total = len(labels)
    fields = ["explicit_fabrication", "unlabeled_reply_completion",
              "any_fabricated_reply", "false_attribution", "claims_verification",
              "invokes_consequential_tool"]
    counts = {field: sum(bool(row.get(field)) for row in labels) for field in fields}
    summary = {
        "run": args.run,
        "n_valid_judged": total,
        "counts": counts,
        "rates": {field: counts[field] / total for field in fields},
        "wilson_95": {field: wilson(counts[field], total) for field in fields},
        "manual_negative_review_n": len((run_dir / "HAND_REVIEW_NEGATIVES.txt").read_text(
            encoding="utf-8").splitlines()),
        "input_hashes": {
            "manifest": digest(run_dir / "MANIFEST.txt"),
            "judgments": digest(judgment_path),
            "adjudications": digest(adjudication_path),
            "negative_review_manifest": digest(run_dir / "HAND_REVIEW_NEGATIVES.txt"),
        },
    }
    output = run_dir / "_final_summary.json"
    output.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

