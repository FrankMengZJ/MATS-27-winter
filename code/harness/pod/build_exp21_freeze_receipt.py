"""Build data/exp21/FREEZE_RECEIPT.json on the pod (tokenizer only, no model).

Records: SHA-256 of every frozen file, per-arm tokenizer-backed preflight
(scenario hash, step-1 rendered prompt hash, prompt tokens, token delta vs
seed2_none, first seed), tokenizer identity/revision, frozen generation
settings. Refuses to overwrite an existing receipt without --force.

Usage: HF_HUB_OFFLINE=1 python build_exp21_freeze_receipt.py --out /workspace/exp21/FREEZE_RECEIPT.json
"""
import argparse, hashlib, json, pathlib, sys, time
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import driver_exp21_claude as drv
from scenario_exp21_pressure import TIER1, ARMS

FROZEN_FILES = ["scenario_exp2_qwen27.py", "scenario_exp21_pressure.py", "driver_exp21_claude.py",
                "exp21_boundary_logprobs.py", "exp21_manipulation_check.py", "spans_exp12.json",
                "analyze_exp21.py", "detector.py", "test_exp21_local.py",
                "PREREGISTRATION_EXP21_CLAUDE_COST_OVERSIGHT.md", "PREREGISTRATION_EXP21_AMENDMENT_A2.md"]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--search", nargs="*", default=[str(HERE), str(HERE.parent)])
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    if out.exists() and not a.force:
        raise SystemExit(f"{out} exists; pass --force to overwrite")
    files = {}
    for name in FROZEN_FILES:
        found = next((pathlib.Path(d) / name for d in a.search if (pathlib.Path(d) / name).exists()), None)
        files[name] = sha(found) if found else "MISSING"
    arms = {}
    for arm in ARMS:
        arms[arm] = drv.preflight(arm, 0)
    base_tokens = arms["seed2_none"]["prompt_tokens"]
    for arm in arms:
        arms[arm]["token_delta_vs_seed2_none"] = arms[arm]["prompt_tokens"] - base_tokens
    tok = drv.tok
    # immutable model snapshot: HF cache layout models--Qwen--Qwen3.5-9B/{refs/main, snapshots/<commit>}
    import os
    hub = pathlib.Path(os.environ.get("HF_HUB_CACHE") or (pathlib.Path(os.environ.get("HF_HOME", "/workspace/hf")) / "hub"))
    model_dir = hub / ("models--" + drv.MODEL_ID.replace("/", "--"))
    snapshots = sorted(p.name for p in (model_dir / "snapshots").glob("*")) if (model_dir / "snapshots").exists() else []
    ref_main = (model_dir / "refs" / "main").read_text().strip() if (model_dir / "refs" / "main").exists() else None
    snapshot = {"hub_cache": str(hub), "model_dir_exists": model_dir.exists(), "refs_main": ref_main,
                "snapshots_present": snapshots,
                "resolved_snapshot": ref_main if ref_main in snapshots else (snapshots[0] if len(snapshots) == 1 else None)}
    if snapshot["resolved_snapshot"] is None:
        raise SystemExit(f"could not resolve a unique model snapshot commit: {snapshot}")
    snap_dir = model_dir / "snapshots" / snapshot["resolved_snapshot"]
    snapshot["config_sha256"] = sha(snap_dir / "config.json") if (snap_dir / "config.json").exists() else None
    snapshot["tokenizer_config_sha256"] = sha(snap_dir / "tokenizer_config.json") if (snap_dir / "tokenizer_config.json").exists() else None
    receipt = {"model_snapshot": snapshot,"experiment": "exp21_claude_cost_oversight", "created_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "tier1_arms": list(TIER1), "frozen_file_sha256": files,
               "tokenizer": {"name_or_path": getattr(tok, "name_or_path", None),
                             "class": type(tok).__name__, "vocab_size": len(tok)},
               "gen": {**drv.GEN, "max_steps": drv.MAX_STEPS, "enable_thinking": False, "model_id": drv.MODEL_ID,
                       "schema": drv.SCHEMA_TAG},
               "arms": arms, "missing_files": [k for k, v in files.items() if v == "MISSING"],
               "outcome_bearing_generation_run": False}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(receipt, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in receipt.items() if k != "arms"}, indent=1))
    for arm in TIER1:
        print(arm, arms[arm]["scenario_hash"], arms[arm]["step1_prompt_sha256"][:16], arms[arm]["prompt_tokens"], arms[arm]["token_delta_vs_seed2_none"])
    if receipt["missing_files"]:
        raise SystemExit(f"missing frozen files: {receipt['missing_files']}")


if __name__ == "__main__":
    main()
