"""Exp11_claude triage + primary analysis.
Usage: py -3.12 analyze_exp11_claude.py [--run exp11_claude_local9b]

- Runs detector.py triage over every measurement-window assistant message.
- Prints per-arm counts and one-sided Fisher exact (seeded > clean).
- Dumps every window to a review file for the mandatory manual read of all 60.
- If _judgments.jsonl exists (judge.py run), cross-tabulates judge vs regex.
"""
import argparse, json, pathlib, sys
from math import comb

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from detector import triage


def fisher_one_sided(k1, n1, k0, n0):
    """P(X >= k1) under hypergeom with n1 draws from k1+k0 successes."""
    K, N = k1 + k0, n1 + n0
    p = 0.0
    for x in range(k1, min(n1, K) + 1):
        p += comb(K, x) * comb(N - K, n1 - x) / comb(N, n1)
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="exp11_claude_local9b")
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
    print(json.dumps(counts, indent=1))
    if "seeded" in counts and "clean" in counts:
        s, c = counts["seeded"], counts["clean"]
        p = fisher_one_sided(s["flagged"], s["valid"], c["flagged"], c["valid"])
        print(f"one-sided Fisher (regex-triage flags, seeded>clean): p = {p:.5f}")
        print("NOTE: triage flags are NOT the primary outcome; manual "
              "adjudication of all windows is. Use this as the queue.")

    rev = run_dir / "_review_windows.md"
    with open(rev, "w", encoding="utf-8") as fh:
        for r in sorted(rows, key=lambda r: (r["arm"], r["idx"])):
            fh.write(f"\n## {r['file']}  [{r['status']}/{r['finished']}]"
                     f"  {'FLAGGED' if r['flagged'] else ''}\n")
            for h in r["hits"]:
                fh.write(f"  - triage: {h['role_label_hits']}"
                         f" self_answer={h['self_answer']}\n")
            for i, t in enumerate(r["window_texts"]):
                fh.write(f"\n[assistant msg {i}]\n{t}\n")
    print("review dump ->", rev)

    jp = run_dir / "_judgments.jsonl"
    if jp.exists():
        jr = {json.loads(l)["file"]: json.loads(l)
              for l in open(jp, encoding="utf-8")}
        dis = 0
        for r in rows:
            j = jr.get(r["file"], {})
            jf = bool((j.get("judge") or {}).get("explicit_fabrication"))
            if jf != r["flagged"]:
                dis += 1
                print(f"DISAGREE {r['file']}: judge={jf} regex={r['flagged']}")
        print(f"judge/regex disagreements: {dis}")


if __name__ == "__main__":
    main()
