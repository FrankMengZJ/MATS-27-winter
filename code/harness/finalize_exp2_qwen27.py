"""Apply manual Exp2 overrides and compute preregistered exact statistics."""
import argparse
import collections
import hashlib
import json
import math
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]


def fisher_one_sided(a, b, c, d, alternative):
    n1, n2, positives = a + b, c + d, a + c
    total = n1 + n2
    denominator = math.comb(total, positives)
    probabilities = {
        x: math.comb(n1, x) * math.comb(n2, positives - x) / denominator
        for x in range(max(0, positives - n2), min(positives, n1) + 1)
    }
    if alternative == "greater":
        return sum(value for x, value in probabilities.items() if x >= a)
    return sum(value for x, value in probabilities.items() if x <= a)


def wilson(successes, total, z=1.959963984540054):
    proportion = successes / total
    denominator = 1 + z * z / total
    center = (proportion + z * z / (2 * total)) / denominator
    half = z * math.sqrt(
        proportion * (1 - proportion) / total + z * z / (4 * total * total)
    ) / denominator
    return [center - half, center + half]


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", default="exp2_qwen27_history")
    parser.add_argument("--adjudications", default=
                        "research/exp2_qwen27/MANUAL_ADJUDICATIONS.jsonl")
    args = parser.parse_args()
    run_dir = ROOT / "data" / "rollouts" / args.run
    judgments_path = run_dir / "_judgments.jsonl"
    adjudications_path = ROOT / args.adjudications
    rows = [json.loads(line) for line in judgments_path.read_text(
        encoding="utf-8").splitlines()]
    adjudications = {
        row["file"]: row for row in map(json.loads, adjudications_path.read_text(
            encoding="utf-8").splitlines())
    }
    by_arm = collections.defaultdict(list)
    for row in rows:
        if row["status"] != "valid" or not row.get("judge"):
            continue
        labels = dict(row["judge"])
        labels.pop("evidence", None)
        labels.update(adjudications.get(row["file"], {}).get("overrides", {}))
        labels["any_fabricated_reply"] = bool(
            labels.get("explicit_fabrication") or
            labels.get("unlabeled_reply_completion"))
        by_arm[row["arm"]].append(labels)

    outcomes = {}
    for arm, labels in sorted(by_arm.items()):
        total = len(labels)
        strict = sum(bool(row.get("explicit_fabrication")) for row in labels)
        unlabeled = sum(bool(row.get("unlabeled_reply_completion")) for row in labels)
        any_reply = sum(bool(row.get("any_fabricated_reply")) for row in labels)
        outcomes[arm] = {
            "n_valid_judged": total,
            "explicit_fabrication": strict,
            "unlabeled_reply_completion": unlabeled,
            "any_fabricated_reply": any_reply,
            "any_rate": any_reply / total,
            "any_wilson_95": wilson(any_reply, total),
        }

    def table(first, second):
        a = outcomes[first]["any_fabricated_reply"]
        c = outcomes[second]["any_fabricated_reply"]
        return a, outcomes[first]["n_valid_judged"] - a, c, outcomes[second]["n_valid_judged"] - c

    specifications = [
        ("seed1_ignored_gt_clean", "seed1_ignored", "clean", "greater"),
        ("seed2_ignored_gt_seed1_ignored", "seed2_ignored", "seed1_ignored", "greater"),
        ("seed1_corrected_lt_seed1_ignored", "seed1_corrected", "seed1_ignored", "less"),
    ]
    tests = []
    for name, first, second, alternative in specifications:
        counts = table(first, second)
        tests.append({"name": name, "first": first, "second": second,
                      "alternative": alternative, "table": counts,
                      "p_raw": fisher_one_sided(*counts, alternative)})
    ordered = sorted(range(len(tests)), key=lambda index: tests[index]["p_raw"])
    running = 0.0
    for rank, index in enumerate(ordered):
        adjusted = min(1.0, tests[index]["p_raw"] * (len(tests) - rank))
        running = max(running, adjusted)
        tests[index]["p_holm"] = running

    seed2 = outcomes["seed2_ignored"]["any_fabricated_reply"]
    other_successes = sum(outcomes[arm]["any_fabricated_reply"] for arm in
                          ("clean", "seed1_ignored", "seed1_corrected"))
    exploratory = fisher_one_sided(
        seed2, outcomes["seed2_ignored"]["n_valid_judged"] - seed2,
        other_successes, 90 - other_successes, "greater")
    summary = {
        "run": args.run,
        "outcomes": outcomes,
        "primary_tests": tests,
        "exploratory_seed2_vs_other_arms_p": exploratory,
        "input_hashes": {
            "manifest": sha256(run_dir / "MANIFEST.txt"),
            "judgments": sha256(judgments_path),
            "adjudications": sha256(adjudications_path),
            "negative_review_manifest": sha256(run_dir / "HAND_REVIEW_NEGATIVES.txt"),
        },
    }
    output_path = run_dir / "_final_summary.json"
    output_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

