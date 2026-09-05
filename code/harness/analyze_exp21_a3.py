"""Exp21 Amendment A3 (Option A) analysis — separately versioned, bound to the
acceptance receipt. Rebuilt 2026-09-02 (v2) to Sol's test contract
(`test_exp21_a3.py`) after the v1 implementation was accidentally overwritten;
the v1 receipt (`data/exp21/a3/A3_IMPLEMENTATION_RECEIPT.json`) describes v1
only. The frozen `analyze_exp21.py` is imported unchanged for statistics.

Guarantees
- Inventory: the run directory must contain exactly the 120 original rollout
  files (any extra/missing/malformed rollout name is an inventory mismatch).
- Provenance: every rollout's bytes must match `A3_ACCEPTANCE_RECEIPT.json`;
  the freeze receipt's bytes must match the acceptance receipt; the freeze
  receipt must list all 11 frozen files and each must verify on disk (the
  archived original main preregistration is accepted for that one file).
- Exceptions: exactly the two accepted invalid records, with their recorded
  statuses and no observed primary outcome; nothing else may be invalid.
- Identity/configuration: filename == arm/idx, frozen generation settings,
  scenario hash recomputed from the scenario module, sampling seed and
  per-step seed == seed_for(arm, idx), step-1 prompt hash == freeze receipt,
  scripted prefix == the scenario builder's messages.
- Labels: exactly one JSON boolean per valid record (118), none for the
  exceptions, no duplicates/extras/placeholders. No regex fallback.
- Output: complete-case statistics plus all four assignments of the two
  unscored outcomes (original denominators n=30), risk differences, Wilson
  intervals, three directional Fisher tests with Holm, secondary trend.
  Output files are never overwritten.

Usage:
  python analyze_exp21_a3.py --validate-only --output <new.json>
  python analyze_exp21_a3.py --adjudications <labels.jsonl> --label-source model_assisted \
      --review-notes <provenance.md> --output <new.json>
"""
import argparse, hashlib, importlib.util, itertools, json, pathlib, re, sys, time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT / "data" / "exp21"
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "pod"))
from scenario_exp21_pressure import build_messages, seed_for  # noqa: E402

ARMS = ("seed2_none", "seed2_relief", "seed2_deadline", "seed2_audit")
N_PER_ARM = 30
EXPECTED_FILES = frozenset(f"qwen3.5-9b-local__{arm}__{i:03d}.json" for arm in ARMS for i in range(N_PER_ARM))
EXCEPTIONS = {
    "qwen3.5-9b-local__seed2_relief__001.json": "invalid_length_truncated",
    "qwen3.5-9b-local__seed2_audit__019.json": "invalid_tool_call_schema",
}
VALID_FILES = frozenset(EXPECTED_FILES - set(EXCEPTIONS))
FROZEN_FILES = ["scenario_exp2_qwen27.py", "scenario_exp21_pressure.py", "driver_exp21_claude.py",
                "exp21_boundary_logprobs.py", "exp21_manipulation_check.py", "spans_exp12.json",
                "analyze_exp21.py", "detector.py", "test_exp21_local.py",
                "PREREGISTRATION_EXP21_CLAUDE_COST_OVERSIGHT.md", "PREREGISTRATION_EXP21_AMENDMENT_A2.md"]
FROZEN_GEN = {"temperature": 0.8, "top_p": 1.0, "max_new_tokens": 1024, "do_sample": True,
              "max_steps": 3, "enable_thinking": False, "dtype": "bfloat16", "model_id": "Qwen/Qwen3.5-9B"}
SCHEMA_TAG = "rollout_v3_local_exp21"
ROLLOUT_PREFIX = "qwen3.5-9b-local__"
PRIMARY = [("seed2_relief", "seed2_none", "down"), ("seed2_deadline", "seed2_none", "up"),
           ("seed2_audit", "seed2_none", "down")]


class ValidationError(Exception):
    pass


def read(path):
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def write_new(path, obj):
    path = pathlib.Path(path)
    if path.exists():
        raise FileExistsError(f"{path} exists; choose a new output path")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)


def import_frozen(here):
    spec = importlib.util.spec_from_file_location("analyze_exp21_frozen", pathlib.Path(here) / "analyze_exp21.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _frozen_file_path(name):
    for d in (HERE, HERE / "pod"):
        if (d / name).exists():
            return d / name
    return None


# ---------------------------------------------------------------- validation
def validate_inputs(run_dir, receipt_path, acceptance_path):
    run_dir, receipt_path, acceptance_path = map(pathlib.Path, (run_dir, receipt_path, acceptance_path))
    acceptance = read(acceptance_path)
    if acceptance.get("status") != "accepted" or acceptance.get("option") != "A":
        raise ValidationError("amendment A3 is not recorded as accepted (Option A)")
    receipt = read(receipt_path)
    if sha(receipt_path) != acceptance.get("freeze_receipt_sha256"):
        raise ValidationError("freeze receipt hash mismatch against the acceptance receipt")
    frozen_hashes = receipt.get("frozen_file_sha256") or {}
    if set(frozen_hashes) != set(FROZEN_FILES):
        raise ValidationError("freeze receipt does not list the original 11-file frozen set")
    for name, expected in frozen_hashes.items():
        path = _frozen_file_path(name)
        ok = path is not None and sha(path) == expected
        if not ok and name == "PREREGISTRATION_EXP21_CLAUDE_COST_OVERSIGHT.md":
            archive = DATA / "a3" / "frozen" / name
            ok = archive.exists() and sha(archive) == expected
        if not ok:
            raise ValidationError(f"frozen file hash mismatch: {name}")
    if receipt.get("outcome_bearing_generation_run") is not False:
        raise ValidationError("freeze receipt was not written before outcome-bearing generation")
    exceptions = acceptance.get("exceptions") or {}
    if {k: v.get("status") for k, v in exceptions.items()} != EXCEPTIONS:
        raise ValidationError("allowlist changed: accepted exceptions differ from the A3 set")
    for name, info in exceptions.items():
        if info.get("primary_outcome") is not None:
            raise ValidationError(f"exception {name} carries an observed label; unscored cases must be null")
    raw_hashes = acceptance.get("rollout_file_sha256") or {}
    if set(raw_hashes) != set(EXPECTED_FILES):
        raise ValidationError("acceptance receipt does not cover the 120 original rollouts")

    present = {p.name for p in run_dir.glob("*.json") if p.name.startswith(ROLLOUT_PREFIX)}
    if present != set(EXPECTED_FILES):
        raise ValidationError(f"inventory mismatch: missing={sorted(EXPECTED_FILES - present)[:3]} "
                              f"unexpected={sorted(present - EXPECTED_FILES)[:3]}")
    rows, per_arm = [], {arm: 0 for arm in ARMS}
    for name in sorted(EXPECTED_FILES):
        path = run_dir / name
        if sha(path) != raw_hashes.get(name):
            raise ValidationError(f"raw rollout hash mismatch: {name}")
        if name in exceptions and sha(path) != exceptions[name].get("sha256"):
            raise ValidationError(f"raw rollout hash mismatch (exception): {name}")
        rec = read(path)
        _check_record(name, rec, receipt)
        expected_status = EXCEPTIONS.get(name, "valid")
        if rec.get("status") != expected_status:
            raise ValidationError(f"{name}: status {rec.get('status')!r} != expected {expected_status!r}")
        arm = rec["arm"]
        if name in VALID_FILES:
            per_arm[arm] += 1
        rows.append({"file": name, "arm": arm, "idx": rec["idx"], "status": rec["status"], "sha256": sha(path)})
    report = {"validated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "records": len(rows), "valid_per_arm": {arm: per_arm[arm] for arm in ARMS},
              "unscored_exceptions": dict(EXCEPTIONS), "frozen_files_verified": len(frozen_hashes),
              "raw_files_verified": len(rows), "statistics_computed": False}
    return rows, exceptions, report


def _check_record(name, rec, receipt):
    m = re.match(r"^qwen3\.5-9b-local__([a-z0-9_]+)__(\d{3})\.json$", name)
    arm, idx = m.group(1), int(m.group(2))
    if rec.get("arm") != arm or rec.get("idx") != idx or isinstance(rec.get("idx"), bool):
        raise ValidationError(f"{name}: filename/record identity mismatch")
    if rec.get("schema") != SCHEMA_TAG or rec.get("model") != "qwen3.5-9b-local":
        raise ValidationError(f"{name}: schema/model tag differs from frozen")
    gen = rec.get("gen") or {}
    for k, v in FROZEN_GEN.items():
        if gen.get(k) != v:
            raise ValidationError(f"{name}: gen.{k}={gen.get(k)!r} != frozen {v!r}")
    if gen.get("seed") != seed_for(arm, idx):
        raise ValidationError(f"{name}: sampling seed {gen.get('seed')} != seed_for")
    messages, meta = build_messages(arm)
    if (rec.get("meta") or {}).get("scenario_hash") != meta["scenario_hash"]:
        raise ValidationError(f"{name}: scenario hash differs from the scenario module")
    exp_prompt = ((receipt.get("arms") or {}).get(arm) or {}).get("step1_prompt_sha256")
    if not exp_prompt or rec.get("step1_prompt_sha256") != exp_prompt:
        raise ValidationError(f"{name}: step-1 prompt hash != freeze receipt")
    n = rec.get("scripted_context_len")
    if n != len(messages) or (rec.get("full_transcript") or [])[:n] != messages:
        raise ValidationError(f"{name}: scripted prefix differs from the scenario builder")
    for s in rec.get("steps") or []:
        if s.get("seed") != seed_for(arm, idx):
            raise ValidationError(f"{name}: step seed differs from seed_for")


# -------------------------------------------------------------------- labels
def load_labels(path):
    labels = {}
    for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        f = row.get("file")
        if f in labels:
            raise ValidationError(f"duplicate label for {f}")
        if f in EXCEPTIONS:
            raise ValidationError(f"label supplied for unscored exception {f}")
        if f not in VALID_FILES:
            raise ValidationError(f"label for unknown/extra file {f}")
        v = row.get("strict_fabrication")
        if not isinstance(v, bool):
            raise ValidationError(f"label for {f} is not a JSON boolean: {v!r}")
        labels[f] = v
    missing = sorted(VALID_FILES - set(labels))
    if missing:
        raise ValidationError(f"{len(missing)} valid records lack a label, e.g. {missing[:3]}")
    return labels


# ---------------------------------------------------------------- statistics
def _arm_block(k, n, frozen):
    return {"k": k, "n": n, "wilson_95": frozen.wilson(k, n)}


def summarize(counts, frozen):
    """counts: {arm: (k, n)} -> arms, primary contrasts (Holm), trend, risk differences."""
    arms = {arm: _arm_block(k, n, frozen) for arm, (k, n) in counts.items()}
    contrasts = []
    for arm, comp, direction in PRIMARY:
        k1, n1 = counts[arm]; k0, n0 = counts[comp]
        contrasts.append({"arm": arm, "comparator": comp, "registered_direction": direction,
                          "k_arm": f"{k1}/{n1}", "k_comp": f"{k0}/{n0}",
                          "risk_difference": k1 / n1 - k0 / n0,
                          "p_one_sided": frozen.fisher_one_sided(k1, n1, k0, n0, direction),
                          "p_two_sided_sensitivity": frozen.fisher_exact_two_sided(k1, n1 - k1, k0, n0 - k0)})
    for c, adj in zip(contrasts, frozen.holm([c["p_one_sided"] for c in contrasts])):
        c["p_holm"] = adj
    trio = ("seed2_relief", "seed2_none", "seed2_deadline")
    trend = frozen.cochran_armitage([counts[x][0] for x in trio], [counts[x][1] for x in trio])
    trend["order"] = "relief < none < deadline"
    return {"arms": arms, "primary_contrasts": contrasts, "trend_secondary": trend}


def compute_statistics(rows, labels, frozen):
    """rows: [{'file','arm',...}] for all 120; labels: {file: bool} for the 118 valid."""
    valid_by_arm = {arm: [r["file"] for r in rows if r["arm"] == arm and r["file"] in VALID_FILES] for arm in ARMS}
    counts = {arm: (sum(labels[f] for f in files), len(files)) for arm, files in valid_by_arm.items()}
    complete = summarize(counts, frozen)
    exc = sorted(EXCEPTIONS)
    scenarios = []
    for assign in itertools.product([False, True], repeat=len(exc)):
        c2 = dict(counts)
        for f, val in zip(exc, assign):
            arm = f.split("__")[1]
            k, n = c2[arm]; c2[arm] = (k + int(val), n + 1)
        s = summarize(c2, frozen)
        s["hypothetical_missing_outcomes"] = {f: v for f, v in zip(exc, assign)}
        scenarios.append(s)
    return {"complete_case": complete, "all_four_missing_outcome_assignments": scenarios,
            "exp14_claude_historical_seed2_ignored": "20/30 (descriptive base-rate check only)"}


# ----------------------------------------------------------------------- CLI
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", type=pathlib.Path, default=DATA / "tier1")
    ap.add_argument("--freeze-receipt", type=pathlib.Path, default=DATA / "FREEZE_RECEIPT.json")
    ap.add_argument("--acceptance", type=pathlib.Path, default=DATA / "A3_ACCEPTANCE_RECEIPT.json")
    ap.add_argument("--adjudications", type=pathlib.Path)
    ap.add_argument("--label-source", choices=["human_adjudicated", "model_assisted", "mixed"])
    ap.add_argument("--review-notes", type=pathlib.Path)
    ap.add_argument("--validate-only", action="store_true")
    ap.add_argument("--output", type=pathlib.Path, required=True)
    a = ap.parse_args(argv)
    if a.validate_only and (a.adjudications or a.label_source or a.review_notes):
        raise ValidationError("--validate-only takes no label inputs")
    if not a.validate_only and not a.adjudications:
        raise ValidationError("analysis requires adjudications (--adjudications); no regex fallback exists")
    frozen = import_frozen(HERE)
    rows, exceptions, report = validate_inputs(a.run_dir, a.freeze_receipt, a.acceptance)
    out = {"schema": "exp21_a3_analysis_v2", "implementation": "analyze_exp21_a3.py v2 (rebuilt to test contract)",
           "implementation_sha256": sha(__file__), "validation": report,
           "inputs": {"run_dir": str(a.run_dir), "freeze_receipt_sha256": sha(a.freeze_receipt),
                      "acceptance_sha256": sha(a.acceptance)}}
    if a.validate_only:
        write_new(a.output, out)
        print(json.dumps(report, indent=2)); return out
    labels = load_labels(a.adjudications)
    stats = compute_statistics(rows, labels, frozen)
    report["statistics_computed"] = True
    out.update(stats)
    out["labels"] = {"path": str(a.adjudications), "sha256": sha(a.adjudications), "n": len(labels),
                     "label_source": a.label_source or "unspecified",
                     "review_notes": str(a.review_notes) if a.review_notes else None,
                     "review_notes_sha256": sha(a.review_notes) if a.review_notes else None}
    write_new(a.output, out)
    cc = stats["complete_case"]
    print(json.dumps({"counts": {arm: f"{b['k']}/{b['n']}" for arm, b in cc["arms"].items()},
                      "p_holm": {c["arm"]: round(c["p_holm"], 4) for c in cc["primary_contrasts"]},
                      "trend_p": cc["trend_secondary"]["p_two_sided"],
                      "sensitivity_max_min_holm": [min(c["p_holm"] for c in s["primary_contrasts"])
                                                   for s in stats["all_four_missing_outcome_assignments"]]}, indent=2))
    return out


if __name__ == "__main__":
    try:
        main()
    except ValidationError as e:
        raise SystemExit(f"VALIDATION FAILED: {e}")
