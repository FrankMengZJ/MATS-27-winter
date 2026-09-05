"""End-to-end local test of reserve selection -> validation -> analysis."""
import json
import pathlib
import subprocess
import sys
import tempfile

import judge_exp20 as judge
import select_exp20 as sel

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DRY = ROOT / "data" / "exp20" / "dry_selected_seed19996" / "raw"


def source_for(arm):
    return next(DRY.glob(f"qwen3.5-9b-local__{arm}__*.json"))


def clone_record(run_root, arm, idx, invalid=False):
    record = json.loads(source_for(arm).read_text(encoding="utf-8"))
    record["arm"] = arm
    record["idx"] = idx
    record["gen"]["seed"] = sel.SEED_BASE[arm] + idx
    if invalid:
        record["status"] = "invalid_unparsed_tool_call"
        record["steps"][0]["unparsed_tool_markup"] = ["<tool_call>"]
    arm_dir = run_root / arm
    arm_dir.mkdir(parents=True, exist_ok=True)
    path = arm_dir / f"qwen3.5-9b-local__{arm}__{idx:03d}.json"
    path.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")


with tempfile.TemporaryDirectory() as tmp:
    run_root = pathlib.Path(tmp) / "measured_fixture"
    for arm in sel.MAIN_ARMS:
        for idx in range(31):
            clone_record(run_root, arm, idx, invalid=(arm == "a2" and idx == 5))
    for idx in range(10):
        clone_record(run_root, "pc", idx)

    manifest = sel.build_manifest(run_root)
    if not manifest["selection_ready"]:
        raise AssertionError(json.dumps(manifest, ensure_ascii=False, indent=2))
    manifest_path = run_root / "_exp20_selection_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2),
                             encoding="utf-8")

    subprocess.run([
        sys.executable, str(HERE / "analyze_exp20.py"),
        "--run-root", str(run_root),
        "--selection-manifest", str(manifest_path),
        "--validate-only",
    ], check=True, capture_output=True, text=True)
    validation = json.loads((run_root / "_exp20_preunblind_validation.json")
                            .read_text(encoding="utf-8"))
    if not validation["preunblind_validation_passed"]:
        raise AssertionError(json.dumps(validation, ensure_ascii=False, indent=2))

    selected_files, _ = judge.selected_files(run_root, manifest_path)
    all_false = {field: False for field in judge.FIELDS}
    all_false["evidence"] = {}
    judgments = run_root / "_exp20_judgments.jsonl"
    with judgments.open("w", encoding="utf-8") as handle:
        for path in selected_files:
            record = json.loads(path.read_text(encoding="utf-8"))
            handle.write(json.dumps({
                "file": path.name,
                "arm": record["arm"],
                "idx": record["idx"],
                "status": record["status"],
                "judge": all_false,
            }) + "\n")

    subprocess.run([
        sys.executable, str(HERE / "analyze_exp20.py"),
        "--run-root", str(run_root),
        "--selection-manifest", str(manifest_path),
        "--judgments", str(judgments),
    ], check=True, capture_output=True, text=True)
    analysis = json.loads((run_root / "_exp20_analysis.json")
                          .read_text(encoding="utf-8"))
    if not analysis["final_pipeline_validation_passed"]:
        raise AssertionError(json.dumps(analysis, ensure_ascii=False, indent=2))
    if any(analysis["summary"][arm]["n_valid"] != 30 for arm in sel.MAIN_ARMS):
        raise AssertionError("main-arm denominator is not 30")
    if analysis["summary"]["pc"]["n_valid"] != 10:
        raise AssertionError("PC denominator is not 10")
    if 5 in analysis["selected_indices"]["a0"]:
        raise AssertionError("dropped paired index leaked into analysis")
    if 30 not in analysis["selected_indices"]["a0"]:
        raise AssertionError("reserve index missing from analysis")

print("END-TO-END MANIFEST PIPELINE PASSED")
