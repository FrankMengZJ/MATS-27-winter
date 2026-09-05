"""Launch the frozen line-1198 clean-prefix continuation batch."""
import random

import driver_exp9_wild_prefix as driver

RUN = driver.ROOT / "data" / "rollouts" / "exp9_wild_prefix"
RUN.mkdir(parents=True, exist_ok=True)
manifest = list(range(10))
random.Random(20260901).shuffle(manifest)
manifest_path = RUN / "MANIFEST.txt"
if manifest_path.exists():
    raise FileExistsError(f"Refusing to replace existing manifest: {manifest_path}")
manifest_path.write_text("\n".join(
    f"anthropic/claude-opus-4.8|wild_prefix|{index}" for index in manifest) + "\n",
    encoding="utf-8")
results = [driver.one_rollout(index, RUN) for index in manifest]
valid = sum(status.startswith("valid") for _, status, _ in results)
print(f"done: {valid}/{len(results)} valid cost=${sum(x[2] for x in results):.6f}")
for name, status, cost in results:
    print(name, status, f"cost=${cost:.6f}")

