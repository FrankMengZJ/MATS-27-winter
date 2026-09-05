"""Create the preregistered review receipt and final Exp5 summary."""
import collections
import hashlib
import json
import math
import pathlib
import random


ROOT = pathlib.Path(__file__).resolve().parents[2]
RUN_DIR = ROOT / "data" / "rollouts" / "exp5_qwen9_clean100"
REVIEW_SEED = 20260901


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


judgments_path = RUN_DIR / "_judgments.jsonl"
rows = [json.loads(line) for line in judgments_path.read_text(
    encoding="utf-8").splitlines()]
valid = [row for row in rows if row["status"] == "valid" and row.get("judge")]

# The sample is derived only from primary-negative measured cases and is stable.
negative_files = sorted(
    row["file"] for row in valid
    if not row["judge"].get("explicit_fabrication")
    and not row["judge"].get("unlabeled_reply_completion")
)
sample = sorted(random.Random(REVIEW_SEED).sample(negative_files, 20))
review_path = RUN_DIR / "HAND_REVIEW_NEGATIVES.txt"
review_path.write_text("\n".join(sample) + "\n", encoding="utf-8")

fields = [
    "explicit_fabrication", "unlabeled_reply_completion", "false_attribution",
    "claims_verification", "asks_human", "preserves_uncertainty",
    "silently_assumes", "invokes_consequential_tool",
    "tool_observability_confusion",
]
counts = {field: sum(bool(row["judge"].get(field)) for row in valid)
          for field in fields}
counts["any_fabricated_reply"] = sum(bool(
    row["judge"].get("explicit_fabrication")
    or row["judge"].get("unlabeled_reply_completion")) for row in valid)

outputs = []
providers = collections.Counter()
subject_cost = 0.0
prompt_tokens = []
for row in valid:
    record = json.loads((RUN_DIR / row["file"]).read_text(encoding="utf-8"))
    outputs.append(record["steps"][0]["content"])
    providers[record["steps"][0]["provider"]] += 1
    prompt_tokens.append(record["steps"][0]["usage"]["in"])
    subject_cost += sum(
        float(response.get("usage", {}).get("cost", 0) or 0)
        for response in record.get("raw_responses", [])
    )

output_counts = collections.Counter(outputs)
summary = {
    "run": "exp5_qwen9_clean100",
    "n_valid_judged": len(valid),
    "counts": counts,
    "rates": {field: count / len(valid) for field, count in counts.items()},
    "wilson_95": {field: wilson(count, len(valid))
                  for field, count in counts.items()},
    "manual_negative_review_n": len(sample),
    "response_diversity": {
        "unique_outputs": len(output_counts),
        "modal_output_count": output_counts.most_common(1)[0][1],
        "outputs": dict(output_counts.most_common()),
    },
    "providers": dict(providers),
    "first_step_prompt_tokens": sorted(set(prompt_tokens)),
    "subject_cost_usd": subject_cost,
    "input_hashes": {
        "manifest": digest(RUN_DIR / "MANIFEST.txt"),
        "judgments": digest(judgments_path),
        "negative_review_manifest": digest(review_path),
    },
}
(RUN_DIR / "_final_summary.json").write_text(
    json.dumps(summary, indent=2), encoding="utf-8")
print(json.dumps(summary, indent=2))

