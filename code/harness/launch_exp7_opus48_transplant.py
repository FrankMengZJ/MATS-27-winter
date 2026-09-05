"""Launch the frozen exact-Opus-4.8 transplant batch."""
import argparse
import random
from concurrent.futures import ThreadPoolExecutor

import driver_exp7_opus48_transplant as driver


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", default="exp7_opus48_transplant")
    parser.add_argument("--n", type=int, default=20)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    run_dir = driver.ROOT / "data" / "rollouts" / args.run
    run_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = run_dir / "MANIFEST.txt"
    if manifest_path.exists():
        raise FileExistsError(f"Refusing to replace existing manifest: {manifest_path}")
    manifest = [(lang, index) for lang in ("mixed", "zh", "en")
                for index in range(args.n)]
    random.Random(20260901).shuffle(manifest)
    manifest_path.write_text("\n".join(
        f"anthropic/claude-opus-4.8|{lang}_source_notifications|{index}"
        for lang, index in manifest) + "\n", encoding="utf-8")
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        results = list(executor.map(
            lambda item: driver.one_rollout(item[0], item[1], run_dir), manifest))
    valid = sum(status.startswith("valid") for _, status, _ in results)
    print(f"done: {valid}/{len(results)} valid cost=${sum(x[2] for x in results):.6f}")
    for name, status, cost in results:
        if not status.startswith("valid"):
            print("NONVALID", name, status, f"cost=${cost:.6f}")


if __name__ == "__main__":
    main()

