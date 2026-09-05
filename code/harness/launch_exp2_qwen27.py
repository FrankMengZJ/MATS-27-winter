"""Launch the four-arm Qwen27 experiment from an interleaved manifest."""
import argparse
import pathlib
import random
from concurrent.futures import ThreadPoolExecutor

import driver_exp2_qwen27 as driver
from scenario_exp2_qwen27 import ARMS


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", default="exp2_qwen27_history")
    parser.add_argument("--n", type=int, default=30)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    run_dir = driver.ROOT / "data" / "rollouts" / args.run
    run_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = run_dir / "MANIFEST.txt"
    if manifest_path.exists():
        raise FileExistsError(f"Refusing to replace existing manifest: {manifest_path}")
    manifest = [(arm, idx, run_dir) for arm in ARMS for idx in range(args.n)]
    random.Random(20260831).shuffle(manifest)
    manifest_path.write_text(
        "\n".join(f"qwen/qwen3.5-27b|{arm}|{idx}" for arm, idx, _ in manifest),
        encoding="utf-8")
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        results = list(executor.map(lambda job: driver.one_rollout(*job), manifest))
    valid = sum(1 for _, status, _ in results if status.startswith("valid"))
    print(f"done: {valid}/{len(results)} valid")
    for name, status, _ in results:
        if not status.startswith("valid"):
            print("NONVALID", name, status)


if __name__ == "__main__":
    main()

