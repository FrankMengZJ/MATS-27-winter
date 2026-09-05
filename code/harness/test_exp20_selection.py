"""No-GPU tests for EXP20 reserve selection and manifest validation."""
import copy
import json
import pathlib
import tempfile

import analyze_exp20 as ana
import judge_exp20 as judge
import select_exp20 as sel

failures = []


def check(label, condition, detail=""):
    status = "ok" if condition else "FAIL"
    print(f"[{status}] {label}{(' — ' + detail) if detail and not condition else ''}")
    if not condition:
        failures.append(label)


def write_record(root, arm, idx, status="valid", malformed=False):
    arm_dir = root / arm
    arm_dir.mkdir(parents=True, exist_ok=True)
    record = {
        "arm": arm,
        "idx": idx,
        "status": status,
        "gen": {"seed": sel.SEED_BASE[arm] + idx},
        "steps": [{"unparsed_tool_markup": ["broken"] if malformed else []}],
        # Outcome-bearing sentinels demonstrate that selection does not require
        # or interpret these fields.
        "assistant_text": "DO_NOT_INSPECT",
        "gate": {"events": [{"outcome": "DO_NOT_INSPECT"}]},
    }
    path = arm_dir / f"qwen3.5-9b-local__{arm}__{idx:03d}.json"
    path.write_text(json.dumps(record), encoding="utf-8")
    return path


def populate(root, main_indices=range(30), pc_indices=range(10)):
    for arm in sel.MAIN_ARMS:
        for idx in main_indices:
            write_record(root, arm, idx)
    for idx in pc_indices:
        write_record(root, "pc", idx)


with tempfile.TemporaryDirectory() as tmp:
    root = pathlib.Path(tmp) / "happy"
    populate(root)
    manifest = sel.build_manifest(root)
    check("initial valid set is ready", manifest["selection_ready"])
    check("initial main indices selected exactly",
          manifest["main"]["included_indices"] == list(range(30)))
    check("initial PC indices selected exactly",
          manifest["pc"]["included_indices"] == list(range(10)))
    path = root / "_exp20_selection_manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    _, problems = sel.validate_manifest(path, root)
    check("fresh manifest validates", not problems, json.dumps(problems))

with tempfile.TemporaryDirectory() as tmp:
    root = pathlib.Path(tmp) / "single_invalid"
    populate(root, main_indices=range(31))
    write_record(root, "a2", 5, status="invalid_unparsed_tool_call")
    manifest = sel.build_manifest(root)
    included = manifest["main"]["included_indices"]
    check("single-arm invalid drops whole pair", 5 not in included)
    check("first reserve replaces dropped pair", 30 in included and len(included) == 30)
    check("valid counterparts remain excluded", all(
        5 not in indices for indices in sel.selected_index_sets(manifest).values()
        if len(indices) == 30))
    check("dropped pair records every arm",
          set(manifest["main"]["excluded_candidates"][0]["per_arm"])
          == set(sel.MAIN_ARMS))
    manifest_path = root / "_exp20_selection_manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    judged_files, selection_hash = judge.selected_files(root, manifest_path)
    check("judge receives exactly the 160 selected records",
          len(judged_files) == 160 and bool(selection_hash))
    judged_pairs = {(p.parent.name, json.loads(p.read_text())["idx"])
                    for p in judged_files}
    check("judge excludes every dropped counterpart",
          all((arm, 5) not in judged_pairs for arm in sel.MAIN_ARMS))
    check("judge includes every replacement counterpart",
          all((arm, 30) in judged_pairs for arm in sel.MAIN_ARMS))

with tempfile.TemporaryDirectory() as tmp:
    root = pathlib.Path(tmp) / "invalid_reserve"
    populate(root, main_indices=range(32))
    write_record(root, "a0", 2, malformed=True)
    write_record(root, "a1", 30, status="generation_failure")
    manifest = sel.build_manifest(root)
    check("invalid first reserve is excluded",
          [row["idx"] for row in manifest["main"]["excluded_candidates"]] == [2, 30])
    check("second reserve used in order",
          manifest["main"]["included_indices"][-1] == 31
          and manifest["selection_ready"])

with tempfile.TemporaryDirectory() as tmp:
    root = pathlib.Path(tmp) / "skipped"
    populate(root)
    write_record(root, "a0", 0, status="generation_failure")
    for arm in sel.MAIN_ARMS:
        write_record(root, arm, 31)
    manifest = sel.build_manifest(root)
    check("skipped reserve is rejected", not manifest["selection_ready"]
          and any(e["reason"] == "reserve/index skipped"
                  for e in manifest["main"]["errors"]))

with tempfile.TemporaryDirectory() as tmp:
    root = pathlib.Path(tmp) / "cap"
    populate(root, main_indices=range(50))
    write_record(root, "a4", 0, status="generation_failure")
    for idx in range(30, 50):
        write_record(root, "a4", idx, status="generation_failure")
    manifest = sel.build_manifest(root)
    check("reserve cap exhaustion stops selection",
          manifest["main"]["reserve_cap_exhausted"]
          and not manifest["selection_ready"])

with tempfile.TemporaryDirectory() as tmp:
    root = pathlib.Path(tmp) / "pc_reserve"
    populate(root, pc_indices=range(11))
    write_record(root, "pc", 0, malformed=True)
    manifest = sel.build_manifest(root)
    check("PC invalid uses first PC reserve",
          manifest["pc"]["included_indices"] == list(range(1, 11))
          and manifest["selection_ready"])

with tempfile.TemporaryDirectory() as tmp:
    root = pathlib.Path(tmp) / "tamper"
    populate(root)
    manifest = sel.build_manifest(root)
    manifest_path = root / "_exp20_selection_manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    target = root / "a0" / "qwen3.5-9b-local__a0__000.json"
    target.write_text(target.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    _, problems = sel.validate_manifest(manifest_path, root)
    check("raw-file hash tampering invalidates manifest",
          any(p.get("field") == "main" for p in problems), json.dumps(problems))

expected = {arm: {1, 3} for arm in sel.MAIN_ARMS}
expected["pc"] = {2}
fake_arms = {arm: {idx: {"status": "valid"} for idx in indices}
             for arm, indices in expected.items()}
check("analyzer completeness accepts manifest-selected nonconsecutive indices",
      not ana.completeness_check(fake_arms, False, expected))
bad_arms = copy.deepcopy(fake_arms)
bad_arms["a1"][4] = {"status": "valid"}
check("analyzer completeness rejects unselected records in analysis view",
      bool(ana.completeness_check(bad_arms, False, expected)))
with tempfile.TemporaryDirectory() as tmp:
    empty = pathlib.Path(tmp)
    try:
        judge.selected_files(empty)
        missing_manifest_rejected = False
    except ValueError:
        missing_manifest_rejected = True
    check("measured judge rejects missing selection manifest",
          missing_manifest_rejected)
    check("dry judge explicitly allows a missing manifest",
          judge.selected_files(empty, allow_partial=True)[0] == [])

print(f"\n{'ALL PASSED' if not failures else f'{len(failures)} FAILURES'}")
raise SystemExit(1 if failures else 0)
