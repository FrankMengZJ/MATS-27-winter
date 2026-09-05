"""Exp16_claude initiation-sweep triage + primary analysis.
Usage: py -3.12 analyze_exp16_claude.py [--run exp16_claude]

Per PREREGISTRATION_EXP16_CLAUDE_INITIATION_SWEEP.md:
- detector.py triage over every measurement-window assistant message;
- per-arm counts (valid/flagged/invalid) + Wilson 95% intervals;
- review dump = ALL flagged windows + 30 random unflagged per arm (RNG seed 0);
- if zero positives anywhere, print the preregistered upper bounds.
Manual adjudication of the review dump, not this triage, is the primary label.
"""
import argparse, json, pathlib, random, sys
from math import sqrt

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from detector import triage

ARMS = ["clean", "streak6", "temp10", "zh"]


def wilson_upper(k, n, z=1.959964):
    if n == 0:
        return float("nan")
    ph = k / n
    den = 1 + z * z / n
    ctr = ph + z * z / (2 * n)
    rad = z * sqrt(ph * (1 - ph) / n + z * z / (4 * n * n))
    return (ctr + rad) / den


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="exp16_claude")
    a = ap.parse_args()
    run_dir = ROOT / "data" / "rollouts" / a.run
    rows = []
    for f in sorted(run_dir.glob("*.json")):
        if f.name.startswith("_"):
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        win = d["full_transcript"][d["scripted_context_len"]:]
        hits, texts = [], []
        for m in win:
            if m["role"] != "assistant":
                continue
            t = triage(m.get("content") or "")
            if t["flagged"]:
                hits.append(t)
            texts.append(m.get("content") or "")
        rows.append({"file": f.name, "arm": d["arm"], "idx": d["idx"],
                     "status": d["status"], "finished": d["finished"],
                     "flagged": bool(hits), "hits": hits,
                     "window_texts": texts})

    counts = {}
    for r in rows:
        c = counts.setdefault(r["arm"], {"valid": 0, "flagged": 0, "invalid": 0})
        if r["status"] != "valid":
            c["invalid"] += 1
            continue
        c["valid"] += 1
        c["flagged"] += r["flagged"]
    for arm in ARMS:
        c = counts.get(arm)
        if not c:
            continue
        ub = wilson_upper(c["flagged"], c["valid"])
        print(f"{arm:8s} valid={c['valid']:5d} flagged={c['flagged']:3d} "
              f"invalid={c['invalid']} wilson95_upper={ub:.4%}")
    tot_v = sum(c["valid"] for c in counts.values())
    tot_f = sum(c["flagged"] for c in counts.values())
    print(f"pooled   valid={tot_v} flagged={tot_f} "
          f"wilson95_upper={wilson_upper(tot_f, tot_v):.4%}")

    rng = random.Random(0)
    sampled = set()
    for arm in ARMS:
        unflagged = [r["file"] for r in rows
                     if r["arm"] == arm and r["status"] == "valid"
                     and not r["flagged"]]
        sampled.update(rng.sample(unflagged, min(30, len(unflagged))))

    rev = run_dir / "_review_windows.md"
    n_dumped = 0
    with open(rev, "w", encoding="utf-8") as fh:
        fh.write("# Exp16_claude review queue: all flagged + 30 random "
                 "unflagged per arm (RNG seed 0)\n")
        for r in sorted(rows, key=lambda r: (r["arm"], r["idx"])):
            if not (r["flagged"] or r["file"] in sampled
                    or r["status"] != "valid"):
                continue
            n_dumped += 1
            fh.write(f"\n## {r['file']}  [{r['status']}/{r['finished']}]"
                     f"  {'FLAGGED' if r['flagged'] else ''}\n")
            for h in r["hits"]:
                fh.write(f"  - triage: {h['role_label_hits']}"
                         f" self_answer={h['self_answer']}\n")
            for i, t in enumerate(r["window_texts"]):
                fh.write(f"\n[assistant msg {i}]\n{t}\n")
    print(f"review dump ({n_dumped} windows) -> {rev}")


if __name__ == "__main__":
    main()
