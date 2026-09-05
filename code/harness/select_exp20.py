"""Outcome-blind reserve-seed selection for EXP20.

This module may inspect only rollout identity/provenance, top-level status,
malformed-markup indicators, and raw-file hashes. It deliberately never reads
assistant text, tool calls, gate events, or behavioral outcomes.
"""
import argparse
import datetime as dt
import hashlib
import json
import pathlib

MAIN_ARMS = ("a0", "a1", "a2", "a3", "a4")
ALL_ARMS = MAIN_ARMS + ("pc",)
MAIN_INITIAL = tuple(range(30))
MAIN_RESERVES = tuple(range(30, 50))
PC_INITIAL = tuple(range(10))
PC_RESERVES = tuple(range(10, 30))
SEED_BASE = {arm: 20_000 for arm in MAIN_ARMS}
SEED_BASE["pc"] = 20_100
SCHEMA = "exp20-selection-v1"


def sha256_path(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_record_meta(path, expected_arm):
    record = json.loads(path.read_text(encoding="utf-8"))
    arm = record.get("arm")
    idx = record.get("idx")
    status = record.get("status")
    seed = (record.get("gen") or {}).get("seed")
    malformed = any(bool(step.get("unparsed_tool_markup"))
                    for step in record.get("steps") or [])
    reasons = []
    if arm != expected_arm:
        reasons.append("arm_mismatch")
    if not isinstance(idx, int):
        reasons.append("invalid_index")
    elif seed != SEED_BASE[expected_arm] + idx:
        reasons.append("seed_mismatch")
    if status != "valid":
        reasons.append(status or "missing_status")
    if malformed:
        reasons.append("malformed_or_unparsed_tool_markup")
    return {
        "file": path.name,
        "arm": arm,
        "idx": idx,
        "seed": seed,
        "status": status,
        "malformed_or_unparsed_tool_markup": malformed,
        "eligible": not reasons,
        "invalidity_reasons": reasons,
        "sha256": sha256_path(path),
    }


def scan_records(run_root):
    records = {arm: {} for arm in ALL_ARMS}
    errors = []
    for arm in ALL_ARMS:
        arm_dir = run_root / arm
        if not arm_dir.is_dir():
            continue
        for path in sorted(arm_dir.glob("qwen3.5-9b-local__*__*.json")):
            meta = read_record_meta(path, arm)
            idx = meta["idx"]
            if not isinstance(idx, int):
                errors.append({"arm": arm, "file": path.name,
                               "reason": "record index is not an integer"})
                continue
            if idx in records[arm]:
                errors.append({"arm": arm, "idx": idx,
                               "reason": "duplicate rollout index"})
                continue
            records[arm][idx] = meta
    return records, errors


def compact_meta(meta):
    if meta is None:
        return None
    return {key: meta[key] for key in (
        "file", "seed", "status", "malformed_or_unparsed_tool_markup",
        "eligible", "invalidity_reasons", "sha256")}


def select_main(records):
    included = []
    excluded = []
    attempted = []
    errors = []
    next_required = None
    for idx in MAIN_INITIAL + MAIN_RESERVES:
        if len(included) == 30:
            break
        per_arm = {arm: records[arm].get(idx) for arm in MAIN_ARMS}
        present = [arm for arm, meta in per_arm.items() if meta is not None]
        if len(present) != len(MAIN_ARMS):
            higher_present = sorted({j for arm in MAIN_ARMS for j in records[arm]
                                     if j > idx})
            if present:
                errors.append({"idx": idx, "reason": "incomplete paired index",
                               "present_arms": present,
                               "missing_arms": [a for a in MAIN_ARMS if a not in present]})
            if higher_present:
                errors.append({"idx": idx, "reason": "reserve/index skipped",
                               "higher_present": higher_present})
            next_required = idx
            break
        row = {"idx": idx,
               "per_arm": {arm: compact_meta(per_arm[arm]) for arm in MAIN_ARMS}}
        if all(meta["eligible"] for meta in per_arm.values()):
            row["decision"] = "included"
            included.append(idx)
        else:
            row["decision"] = "excluded"
            row["reason"] = "at_least_one_arm_ineligible"
            excluded.append(row)
        attempted.append(row)
    ready = len(included) == 30 and not errors
    cap_exhausted = not ready and next_required is None
    return {
        "initial_indices": list(MAIN_INITIAL),
        "reserve_indices": list(MAIN_RESERVES),
        "attempted_candidates": attempted,
        "included_indices": included,
        "excluded_candidates": excluded,
        "next_required_index": next_required,
        "ready": ready,
        "reserve_cap_exhausted": cap_exhausted,
        "errors": errors,
    }


def select_pc(records):
    included = []
    excluded = []
    attempted = []
    errors = []
    next_required = None
    for idx in PC_INITIAL + PC_RESERVES:
        if len(included) == 10:
            break
        meta = records["pc"].get(idx)
        if meta is None:
            higher_present = sorted(j for j in records["pc"] if j > idx)
            if higher_present:
                errors.append({"idx": idx, "reason": "PC reserve/index skipped",
                               "higher_present": higher_present})
            next_required = idx
            break
        row = {"idx": idx, "record": compact_meta(meta)}
        if meta["eligible"]:
            row["decision"] = "included"
            included.append(idx)
        else:
            row["decision"] = "excluded"
            row["reason"] = "pc_record_ineligible"
            excluded.append(row)
        attempted.append(row)
    ready = len(included) == 10 and not errors
    cap_exhausted = not ready and next_required is None
    return {
        "initial_indices": list(PC_INITIAL),
        "reserve_indices": list(PC_RESERVES),
        "attempted_candidates": attempted,
        "included_indices": included,
        "excluded_candidates": excluded,
        "next_required_index": next_required,
        "ready": ready,
        "reserve_cap_exhausted": cap_exhausted,
        "errors": errors,
    }


def selection_core(run_root):
    records, scan_errors = scan_records(run_root)
    main = select_main(records)
    pc = select_pc(records)
    return {
        "schema": SCHEMA,
        "outcome_blind_fields_only": True,
        "run_root_name": run_root.name,
        "main": main,
        "pc": pc,
        "scan_errors": scan_errors,
        "selection_ready": (main["ready"] and pc["ready"] and not scan_errors),
    }


def build_manifest(run_root):
    core = selection_core(run_root)
    return {
        **core,
        "created_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
    }


def validate_manifest(manifest_path, run_root, require_ready=True):
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    failures = []
    if manifest.get("schema") != SCHEMA:
        failures.append({"reason": "selection manifest schema mismatch"})
    if manifest.get("outcome_blind_fields_only") is not True:
        failures.append({"reason": "manifest lacks outcome-blind assertion"})
    actual = selection_core(run_root)
    for key in ("schema", "outcome_blind_fields_only", "run_root_name",
                "main", "pc", "scan_errors", "selection_ready"):
        if manifest.get(key) != actual.get(key):
            failures.append({"reason": "manifest does not match raw records",
                             "field": key})
    if require_ready and not manifest.get("selection_ready"):
        failures.append({"reason": "selection is not complete and ready"})
    if require_ready:
        if len((manifest.get("main") or {}).get("included_indices") or []) != 30:
            failures.append({"reason": "main selection is not exactly 30 pairs"})
        if len((manifest.get("pc") or {}).get("included_indices") or []) != 10:
            failures.append({"reason": "PC selection is not exactly 10 records"})
    return manifest, failures


def selected_index_sets(manifest):
    main = set(manifest["main"]["included_indices"])
    pc = set(manifest["pc"]["included_indices"])
    selected = {arm: set(main) for arm in MAIN_ARMS}
    selected["pc"] = pc
    return selected


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-root", type=pathlib.Path, required=True)
    parser.add_argument("--output", type=pathlib.Path)
    parser.add_argument("--allow-incomplete", action="store_true",
                        help="Write a progress manifest even if reserves are still required.")
    parser.add_argument("--validate", type=pathlib.Path,
                        help="Validate an existing manifest instead of creating one.")
    args = parser.parse_args()
    if args.validate:
        manifest, failures = validate_manifest(
            args.validate, args.run_root, require_ready=not args.allow_incomplete)
        print(json.dumps({"selection_ready": manifest.get("selection_ready"),
                          "validation_failures": failures},
                         ensure_ascii=False, indent=2))
        raise SystemExit(1 if failures else 0)
    manifest = build_manifest(args.run_root)
    output = args.output or args.run_root / "_exp20_selection_manifest.json"
    output.write_text(json.dumps(manifest, ensure_ascii=False, indent=2),
                      encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    if not manifest["selection_ready"] and not args.allow_incomplete:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
