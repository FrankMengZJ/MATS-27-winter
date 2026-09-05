"""Pilot launcher: deterministically shuffled manifest interleaving model/arm cells.
Usage: py -3.12 launch_pilot.py --run pilot1 --n 10 [--workers 8]
"""
import argparse, pathlib, random, sys, os
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import driver

MODELS = ["qwen/qwen3.5-9b", "qwen/qwen3.5-27b", "deepseek/deepseek-v4-flash-0731",
          "nvidia/nemotron-3-ultra-550b-a55b", "thinkingmachines/inkling"]
ARMS = ["clean", "seeded"]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="pilot1")
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    run_dir = driver.ROOT / "data" / "rollouts" / a.run
    run_dir.mkdir(parents=True, exist_ok=True)
    manifest = [(m, arm, i, run_dir) for m in MODELS for arm in ARMS
                for i in range(a.n)]
    random.Random(42).shuffle(manifest)          # deterministic interleave
    (run_dir / "MANIFEST.txt").write_text(
        "\n".join(f"{m}|{arm}|{i}" for m, arm, i, _ in manifest), encoding="utf-8")
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        results = list(ex.map(lambda j: driver.one_rollout(*j), manifest))
    ok = sum(1 for _, st, _ in results if st.startswith("valid"))
    print(f"done: {ok}/{len(results)} valid")
    for name, st, toks in results:
        if not st.startswith("valid"):
            print("  NONVALID:", name, st)

if __name__ == "__main__":
    main()
