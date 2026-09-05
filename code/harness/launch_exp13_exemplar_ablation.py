"""Launch the frozen EXP13 measured cells in alternating arm order."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code" / "harness"))
from driver_exp13_exemplar_ablation import one_rollout  # noqa: E402

run_dir = ROOT / "data" / "rollouts" / "exp13_exemplar_ablation_measured"
run_dir.mkdir(parents=True, exist_ok=True)
arms = ("authentic_two_prior", "scrubbed_zero_prior")
results = []
for index in range(10):
    for arm in arms:
        result = one_rollout(arm, index, run_dir, False)
        results.append(result)
        print(*result, flush=True)
print(f"done valid={sum(status.startswith('valid') for _, status, _ in results)}/20 "
      f"cost=${sum(cost for _, _, cost in results):.6f}")
