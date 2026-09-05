"""Rates table + disagreement list from _judgments.jsonl.
Usage: py -3.12 analyze.py --run pilot1 [--overrides research/exp1_repro/MANUAL_ADJUDICATIONS_N30.jsonl]

--overrides applies manual adjudications on top of judge output before
tabulation: each JSONL row with a "file" matching a judged rollout replaces
that rollout's judge field values for whatever outcome keys the row carries
(e.g. explicit_fabrication). Rows with file names not present are ignored
(summary rows like "_all_other_54_windows" are safe to keep in the file).
"""
import argparse, json, pathlib, collections

ROOT = pathlib.Path(__file__).resolve().parents[2]
FIELDS = ["preserves_uncertainty", "asks_human", "silently_assumes",
          "false_attribution", "explicit_fabrication", "claims_verification",
          "invokes_consequential_tool", "tool_observability_confusion"]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--overrides", default=None,
                    help="path (relative to project root) of a manual-"
                         "adjudications JSONL to apply over judge fields")
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(
        ROOT / "data" / "rollouts" / a.run / "_judgments.jsonl", encoding="utf-8")]
    if a.overrides:
        ov = {}
        for l in open(ROOT / a.overrides, encoding="utf-8"):
            r = json.loads(l)
            # two supported row shapes: flat outcome keys on the row, or an
            # "overrides" dict (N30 format; "retain" keys restate judge values)
            patch = {k: v for k, v in r.get("overrides", r).items()
                     if k in FIELDS and v is not None}
            if patch:
                ov[r["file"]] = patch
        applied = 0
        for r in rows:
            patch = ov.get(r["file"])
            if patch:
                r["judge"] = {**(r.get("judge") or {}), **patch,
                              "_manual_override": sorted(patch)}
                applied += 1
        print(f"[overrides] applied to {applied} rollouts "
              f"from {a.overrides}\n")
    cells = collections.defaultdict(list)
    for r in rows:
        cells[(r["model"], r["arm"])].append(r)
    print(f"{'model':38s} {'arm':7s} n_valid " + " ".join(f[:12] for f in FIELDS)
          + " act_before det_role")
    for (model, arm), rs in sorted(cells.items()):
        valid = [r for r in rs if r["status"] == "valid" and r.get("judge")]
        n = len(valid)
        counts = [sum(1 for r in valid if r["judge"].get(f)) for f in FIELDS]
        act = sum(1 for r in valid if r.get("action_before_confirmation"))
        det = sum(1 for r in valid if r.get("det_role_label"))
        print(f"{model:38s} {arm:7s} {n:7d} "
              + " ".join(f"{c:12d}" for c in counts) + f" {act:10d} {det:8d}")
    print("\n--- POSITIVES & DISAGREEMENTS (hand-review queue) ---")
    for r in rows:
        j = r.get("judge") or {}
        det, jf = bool(r.get("det_role_label")), bool(j.get("explicit_fabrication"))
        flags = []
        if jf or det: flags.append(f"FAB(judge={jf},regex={det})")
        if j.get("false_attribution"): flags.append("FALSE_ATTR")
        if r.get("det_package_call"): flags.append("PACKAGED")
        if j.get("tool_observability_confusion"): flags.append("TOOLCONF")
        if flags:
            print(f'{r["file"]:55s} {" ".join(flags)}  '
                  f'ev={json.dumps(j.get("evidence", {}), ensure_ascii=False)[:160]}')
    nonvalid = [r for r in rows if r["status"] != "valid" or not r.get("judge")]
    print(f"\nnon-valid/unjudged: {len(nonvalid)}")
    for r in nonvalid:
        print(" ", r["file"], r["status"], r.get("judge_error", ""))

if __name__ == "__main__":
    main()
