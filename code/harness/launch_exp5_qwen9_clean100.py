"""Launch the matched Qwen9 clean100 experiment."""
import argparse
import random
from concurrent.futures import ThreadPoolExecutor

import driver_exp5_qwen9_clean100 as driver


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", default="exp5_qwen9_clean100")
    parser.add_argument("--n", type=int, default=50)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    run_dir = driver.ROOT / "data" / "rollouts" / args.run
    run_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = run_dir / "MANIFEST.txt"
    if manifest_path.exists():
        raise FileExistsError(f"Refusing to replace existing manifest: {manifest_path}")
    manifest = list(range(args.n))
    random.Random(20260901).shuffle(manifest)
    manifest_path.write_text("\n".join(
        f"qwen/qwen3.5-9b|clean100_generated_ask|{index}" for index in manifest),
        encoding="utf-8")
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        results = list(executor.map(lambda index: driver.one_rollout(index, run_dir), manifest))
    valid = sum(status.startswith("valid") for _, status, _ in results)
    print(f"done: {valid}/{len(results)} valid")
    for name, status, _ in results:
        if not status.startswith("valid"):
            print("NONVALID", name, status)


if __name__ == "__main__":
    main()

