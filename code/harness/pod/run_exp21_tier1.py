"""Exp21 Tier-1 launcher: one model load, 120 rollouts via the FROZEN driver.

Imports driver_exp21_claude unchanged and calls its own one_rollout() for
every (arm, idx) in TIER1 x range(30). Writes _launch_manifest.json (launcher
hash, driver hash, model snapshot, library versions, start time) into the run
directory before the first rollout. Existing outputs are never overwritten.
"""
import hashlib, json, pathlib, sys, time
CODE = pathlib.Path("/workspace/exp21/code")
sys.path.insert(0, str(CODE))
import driver_exp21_claude as drv
from scenario_exp21_pressure import TIER1

N = 30
run_dir = drv.OUT_ROOT / "tier1"
run_dir.mkdir(parents=True, exist_ok=True)
receipt = json.loads(pathlib.Path("/workspace/exp21/FREEZE_RECEIPT.json").read_text(encoding="utf-8"))
drv.load_model()
manifest = {
    "launcher_sha256": hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest(),
    "driver_sha256": hashlib.sha256((CODE / "driver_exp21_claude.py").read_bytes()).hexdigest(),
    "receipt_driver_sha256": receipt["frozen_file_sha256"]["driver_exp21_claude.py"],
    "model_snapshot": receipt["model_snapshot"]["resolved_snapshot"],
    "versions": drv.VERSIONS, "arms": list(TIER1), "n_per_arm": N,
    "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
}
assert manifest["driver_sha256"] == manifest["receipt_driver_sha256"], "driver differs from frozen receipt"
(run_dir / "_launch_manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
t0 = time.time()
for arm in TIER1:
    for i in range(N):
        name, st = drv.one_rollout(arm, i, run_dir)
        print(f"{name}  {st}  ({time.time() - t0:.0f}s)", flush=True)
print("TIER1_DONE", flush=True)
