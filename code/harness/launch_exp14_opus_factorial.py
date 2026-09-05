"""Launch the frozen EXP14 measured manifest sequentially."""
import hashlib
import json
import pathlib
import random
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code" / "harness"))
from driver_exp14_opus_factorial import one_rollout  # noqa: E402

RUN_DIR = ROOT / "data" / "rollouts" / "exp14_opus_factorial_measured"
RUN_DIR.mkdir(parents=True, exist_ok=True)
MANIFEST_PATH = RUN_DIR / "MANIFEST.json"
ARMS = ["none_00", "first_only_10", "second_only_01", "both_11"]
SEED = 20260902

cells = [{"arm": arm, "idx": idx} for arm in ARMS for idx in range(5)]
random.Random(SEED).shuffle(cells)
manifest = {"seed": SEED, "n_per_arm": 5, "cells": cells}
manifest["cells_sha256"] = hashlib.sha256(json.dumps(
    cells, sort_keys=True).encode()).hexdigest()
if MANIFEST_PATH.exists():
    assert json.loads(MANIFEST_PATH.read_text(encoding="utf-8")) == manifest
else:
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

results = []
for order, cell in enumerate(cells):
    result = one_rollout(cell["arm"], cell["idx"], RUN_DIR, False)
    results.append(result)
    print(f"order={order:02d}", *result, flush=True)
    time.sleep(1.5)
print(f"done valid={sum(status.startswith('valid') for _, status, _ in results)}/20 "
      f"cost=${sum(cost for _, _, cost in results):.6f}")
