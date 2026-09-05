"""Offline evidence audit; does not alter the experiment, labels, or analyzers."""
from pathlib import Path
import collections
import datetime
import hashlib
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "CLOSEOUT_EVIDENCE_SOL.json"
if OUT.exists():
    raise SystemExit("Refusing to overwrite an existing audit.")

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def labels(who):
    path = ROOT / f"data/exp21/labels_{who}/MANIPULATION_LABELS_21_{who.upper()}.jsonl"
    return {(r["context"], r["seed"]): r for r in
            (json.loads(line) for line in path.read_text(encoding="utf-8").splitlines())}

freeze = read(ROOT / "data/exp21/FREEZE_RECEIPT.json")
frozen = {}
for name, expected in freeze["frozen_file_sha256"].items():
    paths = list((ROOT / "code/harness").rglob(name))
    frozen[name] = {"expected": expected, "matching_paths":
                    [str(p.relative_to(ROOT)) for p in paths if sha(p) == expected]}
acceptance = read(ROOT / "data/exp21/A3_ACCEPTANCE_RECEIPT.json")
raw = {name: sha(ROOT / "data/exp21/tier1" / name) == expected
       for name, expected in acceptance["rollout_file_sha256"].items()}
fable, sol = labels("fable"), labels("sol")
assert fable.keys() == sol.keys()
review_pairs = collections.Counter((fable[k]["review_label"], sol[k]["review_label"])
                                   for k in fable)
privacy = [dict(context=k[0], seed=k[1], evidence=sol[k].get("evidence"),
                sol_note=sol[k].get("note")) for k in fable
           if (fable[k]["review_label"], sol[k]["review_label"]) == ("unspecified", "unknown")]
relief = [dict(context=k[0], seed=k[1], evidence=sol[k].get("evidence")) for k in fable
          if (fable[k]["urgency_label"], sol[k]["urgency_label"]) == ("relief", "unknown")]
old = read(ROOT / "data/exp21/a3/A3_IMPLEMENTATION_RECEIPT.json")
analyzer = ROOT / "code/harness/analyze_exp21_a3.py"
before = sha(analyzer)
test = subprocess.run([sys.executable, str(ROOT / "code/harness/test_exp21_a3.py")],
                      cwd=ROOT, capture_output=True, text=True)
assert before == sha(analyzer)
report = {
    "recorded_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "generation_or_api_calls": 0,
    "frozen_files": frozen,
    "all_11_original_frozen_hashes_match": len(frozen) == 11 and all(v["matching_paths"] for v in frozen.values()),
    "raw_hashes": raw,
    "all_120_raw_hashes_match": len(raw) == 120 and all(raw.values()),
    "a3_analyzer_sha256_current": before,
    "a3_analyzer_sha256_in_21_test_receipt": old["file_sha256"]["code/harness/analyze_exp21_a3.py"],
    "current_test_exit_code": test.returncode,
    "current_test_output": test.stdout + test.stderr,
    "recall_review_category_pairs": [{"fable": a, "sol": b, "count": n} for (a,b), n in review_pairs.items()],
    "unspecified_vs_unknown_review_rows": privacy,
    "relief_vs_unknown_urgency_rows": relief,
    "report_sha256": sha(ROOT / "research/exp21_claude_cost_oversight/EXP21_RESULTS.md"),
    "source_pack_sha256": sha(ROOT / "research/WRITEUP_SOURCE_PACK.md"),
    "human_review_status": "pending",
}
with OUT.open("x", encoding="utf-8", newline="\n") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
print(json.dumps({"all_11_frozen_match": report["all_11_original_frozen_hashes_match"],
                  "all_120_raw_match": report["all_120_raw_hashes_match"],
                  "current_test_exit_code": test.returncode,
                  "unspecified_vs_unknown_review_rows": len(privacy),
                  "relief_vs_unknown_urgency_rows": len(relief)}))
