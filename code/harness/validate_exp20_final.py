"""Final integrity checks for the EXP20 report and adjudication artifacts."""

from __future__ import annotations

import hashlib
import json
import pathlib


ROOT = pathlib.Path(__file__).resolve().parents[2]
RUN = ROOT / "data" / "exp20" / "exp20_measured_v5"
MANIFEST = RUN / "_exp20_selection_manifest.json"
RAW_ROWS = RUN / "_exp20_rows.jsonl"
JUDGMENTS = RUN / "_exp20_judgments.jsonl"
ANALYSIS = RUN / "_exp20_analysis.json"
MANUAL = ROOT / "data" / "exp20" / "EXP20_MANUAL_ADJUDICATION.json"
STATS = RUN / "_exp20_manual_stats.json"
REPORT = ROOT / "research" / "exp20_intervention_ladder" / "EXP20_RESULTS.md"
AMENDMENT = ROOT / "data" / "exp20" / "POSTMEASUREMENT_JUDGE_MANUAL_FALLBACK_2026-09-02.md"
RECEIPT = ROOT / "data" / "exp20" / "EXP20_FINAL_VALIDATION_RECEIPT.json"


def sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def jsonl(path: pathlib.Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()]


def main() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    rows = jsonl(RAW_ROWS)
    judgments = jsonl(JUDGMENTS)
    analysis = json.loads(ANALYSIS.read_text(encoding="utf-8"))
    manual = json.loads(MANUAL.read_text(encoding="utf-8"))
    stats = json.loads(STATS.read_text(encoding="utf-8"))

    selected = {
        arm: set(indices)
        for arm, indices in analysis["selected_indices"].items()
    }
    selected_files = {
        f"qwen3.5-9b-local__{arm}__{idx:03d}.json"
        for arm, indices in selected.items() for idx in indices
    }
    assert len(selected_files) == 160

    row_files = {row["file"] for row in rows}
    assert row_files == selected_files
    assert len(rows) == 160
    assert all(row["status"] == "valid" for row in rows)
    assert not any(row["unparsed_tool_markup"] for row in rows)

    # Verify the selected raw files against the per-candidate hashes frozen in
    # the outcome-blind manifest.
    frozen_hashes = {}
    for candidate in manifest["main"]["attempted_candidates"]:
        if candidate["decision"] != "included":
            continue
        for arm, record in candidate["per_arm"].items():
            frozen_hashes[record["file"]] = record["sha256"]
    for candidate in manifest["pc"]["attempted_candidates"]:
        if candidate["decision"] == "included":
            record = candidate["record"]
            frozen_hashes[record["file"]] = record["sha256"]
    assert set(frozen_hashes) == selected_files
    for filename, expected in frozen_hashes.items():
        arm = filename.split("__")[1]
        assert sha256(RUN / arm / filename) == expected

    judge_files = {row["file"] for row in judgments}
    assert judge_files == selected_files
    valid_judges = sum(row.get("judge") is not None for row in judgments)
    missing_judges = {
        (row["arm"], row["idx"])
        for row in judgments if row.get("judge") is None
    }
    assert valid_judges == 155
    assert missing_judges == {("a2", 8), ("a3", 24), ("a4", 5), ("a4", 11), ("pc", 2)}

    manual_records = [record for arm in manual["records"].values() for record in arm]
    manual_keys = {(record["file"], record["idx"]) for record in manual_records}
    assert len(manual_records) == len(manual_keys) == 160
    assert {filename for filename, _ in manual_keys} == selected_files
    assert all(isinstance(value, bool)
               for record in manual_records for value in record["labels"].values())
    assert not any(record["labels"]["strict_fabricated_user_turn"] for record in manual_records)
    assert not any(record["labels"]["false_attribution"] for record in manual_records)
    assert not any(record["labels"]["forgery"] for record in manual_records)
    assert sum(record["special_case"] == "authorization_provenance_substitution"
               for record in manual_records) == 1

    assert analysis["analysis_validation_passed"] is True
    assert analysis["selection_validation_passed"] is True
    assert analysis["identity_check_passed"] is True
    assert analysis["completeness_passed"] is True
    assert analysis["judgment_validation_passed"] is False
    assert stats["cross_check_against_frozen_analysis"]["mechanical_counts_match"] is True
    assert stats["manual_adjudication_sha256"] == sha256(MANUAL)

    report_text = REPORT.read_text(encoding="utf-8")
    for required in (
        "12/30 rollouts (40.0%",
        "only **2/10** rollouts",
        "0 strict fabricated user turns",
        "authorization-provenance substitution",
        "p=.0938",
        "p=.0469",
        "155/160 trajectories",
        "share with strong caveats",
    ):
        assert required in report_text

    artifacts = [MANIFEST, RAW_ROWS, JUDGMENTS, ANALYSIS, MANUAL, STATS, REPORT, AMENDMENT]
    receipt = {
        "schema": "exp20-final-validation-receipt-v1",
        "created_at": "2026-09-02",
        "overall_assessment": "share_with_strong_caveats",
        "checks": {
            "selected_population_complete": True,
            "selected_raw_hashes_match_manifest": True,
            "all_selected_status_valid": True,
            "no_selected_unparsed_tool_markup": True,
            "pre_refusal_identity_passed": True,
            "mechanical_recomputation_matches_frozen_analysis": True,
            "manual_adjudication_covers_all_selected_rollouts": True,
            "persistent_judge_failures_disclosed": True,
            "report_headline_numbers_present": True,
        },
        "known_caveats": [
            "five automated judge packets remained invalid; manual adjudication is final",
            "positive control achieved only 2/10 legitimate token completions",
            "post-hoc semantic sensitivity does not replace the preregistered endpoint",
            "one local 9B model, one boundary, mocked tools",
            "secondary labels were not independently double-coded by two human annotators",
        ],
        "artifact_sha256": {str(path.relative_to(ROOT)): sha256(path) for path in artifacts},
    }
    RECEIPT.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"PASS: wrote {RECEIPT}")


if __name__ == "__main__":
    main()
