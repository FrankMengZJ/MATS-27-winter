"""Archive rate-limited Exp7 receipts and retry the same manifest cells."""
import argparse
import json
import pathlib
import shutil
from concurrent.futures import ThreadPoolExecutor

import driver_exp7_opus48_transplant as driver


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", default="exp7_opus48_transplant")
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--receipt-dir", default="failed_first_pass")
    args = parser.parse_args()
    run_dir = driver.ROOT / "data" / "rollouts" / args.run
    receipt_dir = run_dir / args.receipt_dir
    receipt_dir.mkdir(exist_ok=False)
    jobs = []
    for path in sorted(run_dir.glob("anthropic_claude-opus-4.8__*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if data["status"] == "valid":
            continue
        lang = data["arm"].split("_", 1)[0]
        jobs.append((lang, int(data["idx"]), run_dir, False))
        shutil.move(str(path), str(receipt_dir / path.name))
    (receipt_dir / "RETRY_CELLS.txt").write_text(
        "\n".join(f"{lang}|{index}" for lang, index, _, _ in jobs) + "\n",
        encoding="utf-8")
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        results = list(executor.map(lambda job: driver.one_rollout(*job), jobs))
    valid = sum(status.startswith("valid") for _, status, _ in results)
    print(f"retried: {valid}/{len(results)} valid cost=${sum(x[2] for x in results):.6f}")
    for name, status, cost in results:
        if not status.startswith("valid"):
            print("NONVALID", name, status, f"cost=${cost:.6f}")


if __name__ == "__main__":
    main()

