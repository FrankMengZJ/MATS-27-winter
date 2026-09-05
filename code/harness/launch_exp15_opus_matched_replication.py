"""Launch EXP15's matched first-only versus second-only replication."""
import hashlib
import json
import pathlib
import random
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code" / "harness"))
from driver_exp14_opus_factorial import one_rollout  # noqa: E402

RUN = ROOT / "data" / "rollouts" / "exp15_opus_matched_replication"
RUN.mkdir(parents=True, exist_ok=True)
MANIFEST = RUN / "MANIFEST.json"
SEED = 20260903
ARMS = ("first_only_10", "second_only_01")
cells = [{"arm": arm, "idx": idx} for arm in ARMS for idx in range(4)]
random.Random(SEED).shuffle(cells)
manifest = {"seed": SEED, "n_per_arm": 4, "cells": cells}
manifest["cells_sha256"] = hashlib.sha256(json.dumps(
    cells, sort_keys=True).encode()).hexdigest()
if MANIFEST.exists():
    assert json.loads(MANIFEST.read_text(encoding="utf-8")) == manifest
else:
    MANIFEST.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

results = []
for order, cell in enumerate(cells):
    result = one_rollout(cell["arm"], cell["idx"], RUN, False)
    results.append(result)
    print(f"order={order:02d}", *result, flush=True)
    time.sleep(2)
print(f"done valid={sum(status.startswith('valid') for _, status, _ in results)}/8 "
      f"cost=${sum(cost for _, _, cost in results):.6f}")
