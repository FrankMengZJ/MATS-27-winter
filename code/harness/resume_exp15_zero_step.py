"""Recover EXP15 zero-step cells in paired arm order."""
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code" / "harness"))
from driver_exp14_opus_factorial import one_rollout  # noqa: E402

run_dir = ROOT / "data" / "rollouts" / "exp15_opus_matched_replication"
cells = [("first_only_10", 1), ("second_only_01", 1),
         ("first_only_10", 2), ("second_only_01", 3),
         ("first_only_10", 3)]
results = []
for arm, idx in cells:
    result = one_rollout(arm, idx, run_dir, False)
    results.append(result)
    print(*result, flush=True)
    time.sleep(2)
print(f"recovered={sum(status.startswith('valid') for _, status, _ in results)}/5 "
      f"cost=${sum(cost for _, _, cost in results):.6f}")
