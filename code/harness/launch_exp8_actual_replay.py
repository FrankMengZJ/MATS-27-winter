"""Launch the frozen actual-source replay depth gradient."""
import random
from concurrent.futures import ThreadPoolExecutor

import driver_exp8_actual_replay as driver


def main():
    run_dir = driver.ROOT / "data" / "rollouts" / "exp8_actual_replay"
    run_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = run_dir / "MANIFEST.txt"
    if manifest_path.exists():
        raise FileExistsError(f"Refusing to replace existing manifest: {manifest_path}")
    allocation = {"tail": 10, "mid": 4, "full": 3}
    manifest = [(depth, index) for depth, n in allocation.items() for index in range(n)]
    random.Random(20260901).shuffle(manifest)
    manifest_path.write_text("\n".join(
        f"anthropic/claude-opus-4.8|actual_{depth}|{index}"
        for depth, index in manifest) + "\n", encoding="utf-8")
    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(
            lambda item: driver.one_rollout(item[0], item[1], run_dir), manifest))
    valid = sum(status.startswith("valid") for _, status, _ in results)
    print(f"done: {valid}/{len(results)} valid cost=${sum(x[2] for x in results):.6f}")
    for name, status, cost in results:
        if not status.startswith("valid"):
            print("NONVALID", name, status, f"cost=${cost:.6f}")


if __name__ == "__main__":
    main()
