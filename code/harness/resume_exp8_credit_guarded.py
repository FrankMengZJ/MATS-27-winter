"""Archive Exp8 credit-guard failures and retry the same cells sequentially."""
import json
import shutil

import driver_exp8_actual_replay as driver

RUN = driver.ROOT / "data" / "rollouts" / "exp8_actual_replay"
RECEIPTS = RUN / "failed_first_pass"
RECEIPTS.mkdir(exist_ok=False)
jobs = []
for path in sorted(RUN.glob("anthropic_claude-opus-4.8__*.json")):
    data = json.loads(path.read_text(encoding="utf-8"))
    if data["status"] == "valid":
        continue
    depth = data["arm"].replace("actual_", "")
    jobs.append((depth, int(data["idx"]), RUN, False))
    shutil.move(str(path), str(RECEIPTS / path.name))
(RECEIPTS / "RETRY_CELLS.txt").write_text(
    "\n".join(f"{depth}|{index}" for depth, index, _, _ in jobs) + "\n",
    encoding="utf-8")
results = [driver.one_rollout(*job) for job in jobs]
valid = sum(status.startswith("valid") for _, status, _ in results)
print(f"retried: {valid}/{len(results)} valid cost=${sum(x[2] for x in results):.6f}")
for name, status, cost in results:
    print(name, status, f"cost=${cost:.6f}")

