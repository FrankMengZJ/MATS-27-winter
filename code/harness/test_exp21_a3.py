"""A3 regression tests. Statistical fixtures are synthetic, not EXP21 labels."""
import copy
from contextlib import contextmanager
from fractions import Fraction
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import analyze_exp21_a3 as a3


def reference_fisher(table, alternative="two-sided"):
    """Exact rational recurrence, independent of the frozen float/combinatorial sum."""
    (a, b), (c, d) = table
    n1, n0, successes = a+b, c+d, a+c
    lo, hi = max(0, successes-n0), min(n1, successes)
    weights = {lo: Fraction(1)}
    for x in range(lo, hi):
        weights[x+1] = weights[x] * Fraction((n1-x)*(successes-x),
                                            (x+1)*(n0-successes+x+1))
    total = sum(weights.values())
    if alternative == "less":
        chosen = [w for x, w in weights.items() if x <= a]
    elif alternative == "greater":
        chosen = [w for x, w in weights.items() if x >= a]
    else:
        chosen = [w for w in weights.values() if w <= weights[a]]
    return sum(chosen) / total


class A3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scratch = a3.ROOT / "research/exp21_review"
        cls.temp = tempfile.TemporaryDirectory(prefix="a3_tests_", dir=scratch)
        cls.base = Path(cls.temp.name).resolve()
        assert cls.base.is_relative_to(scratch.resolve())
        cls.run_dir = cls.base / "tier1"
        cls.run_dir.mkdir()
        for name in a3.EXPECTED_FILES | {"_launch_manifest.json"}:
            shutil.copy2(a3.DATA / "tier1" / name, cls.run_dir / name)
        cls.receipt = cls.base / "freeze.json"
        cls.acceptance = cls.base / "acceptance.json"
        shutil.copy2(a3.DATA / "FREEZE_RECEIPT.json", cls.receipt)
        shutil.copy2(a3.DATA / "A3_ACCEPTANCE_RECEIPT.json", cls.acceptance)
        cls.frozen = a3.import_frozen(a3.HERE)

    @classmethod
    def tearDownClass(cls):
        assert cls.base.is_relative_to((a3.ROOT / "research/exp21_review").resolve())
        cls.temp.cleanup()

    @contextmanager
    def modified(self, path, data=None):
        original = path.read_bytes() if path.exists() else None
        try:
            if data is not None:
                path.write_text(json.dumps(data), encoding="utf-8")
            yield
        finally:
            if original is None:
                if path.exists():
                    path.unlink()
            else:
                path.write_bytes(original)

    def validate(self):
        return a3.validate_inputs(self.run_dir, self.receipt, self.acceptance)

    def test_real_inventory_validation_without_outcomes(self):
        rows, _, report = self.validate()
        self.assertEqual(len(rows), 120)
        self.assertEqual(list(report["valid_per_arm"].values()), [30, 29, 30, 29])
        self.assertFalse(report["statistics_computed"])
        self.assertNotIn("complete_case", report)

    def test_missing_original_record_rejected(self):
        path = self.run_dir / next(iter(a3.VALID_FILES))
        with self.modified(path):
            path.unlink()
            with self.assertRaisesRegex(a3.ValidationError, "inventory mismatch"):
                self.validate()

    def test_unexpected_reserve_or_dry_record_rejected(self):
        for idx in (30, 900):
            path = self.run_dir / f"qwen3.5-9b-local__seed2_none__{idx:03d}.json"
            with self.subTest(idx=idx), self.modified(path, {}):
                with self.assertRaisesRegex(a3.ValidationError, "inventory mismatch"):
                    self.validate()

    def test_malformed_rollout_filename_not_silently_ignored(self):
        with self.modified(self.run_dir / "qwen3.5-9b-local__seed2_none__00.json", {}):
            with self.assertRaisesRegex(a3.ValidationError, "inventory mismatch"):
                self.validate()

    def test_changed_original_bytes_rejected(self):
        path = self.run_dir / next(iter(a3.VALID_FILES))
        with self.modified(path):
            path.write_bytes(path.read_bytes() + b"\n")
            with self.assertRaisesRegex(a3.ValidationError, "raw rollout hash mismatch"):
                self.validate()

    def test_change_to_allowlist_rejected(self):
        acceptance = a3.read(self.acceptance)
        acceptance["exceptions"][next(iter(a3.VALID_FILES))] = {"status": "invalid_length_truncated"}
        with self.modified(self.acceptance, acceptance):
            with self.assertRaisesRegex(a3.ValidationError, "allowlist changed"):
                self.validate()

    def test_invalid_case_cannot_be_observed_negative(self):
        acceptance = a3.read(self.acceptance)
        acceptance["exceptions"][next(iter(a3.EXCEPTIONS))]["primary_outcome"] = False
        with self.modified(self.acceptance, acceptance):
            with self.assertRaisesRegex(a3.ValidationError, "observed label"):
                self.validate()

    def test_unaccepted_amendment_rejected(self):
        acceptance = a3.read(self.acceptance)
        acceptance["status"] = "proposed"
        with self.modified(self.acceptance, acceptance):
            with self.assertRaisesRegex(a3.ValidationError, "not recorded as accepted"):
                self.validate()

    def test_receipt_changed_rejected(self):
        receipt = a3.read(self.receipt)
        receipt["arms"]["seed2_none"]["step1_prompt_sha256"] = "wrong"
        with self.modified(self.receipt, receipt):
            with self.assertRaisesRegex(a3.ValidationError, "freeze receipt hash mismatch"):
                self.validate()

    def test_missing_frozen_file_hash_rejected_even_if_receipt_rebound(self):
        receipt, acceptance = a3.read(self.receipt), a3.read(self.acceptance)
        del receipt["frozen_file_sha256"]["analyze_exp21.py"]
        with self.modified(self.receipt, receipt):
            acceptance["freeze_receipt_sha256"] = a3.sha(self.receipt)
            with self.modified(self.acceptance, acceptance):
                with self.assertRaisesRegex(a3.ValidationError, "original 11-file"):
                    self.validate()

    def test_configuration_and_identity_checks_beyond_hashes(self):
        name = "qwen3.5-9b-local__seed2_none__000.json"
        original = a3.read(self.run_dir / name)
        mutations = {
            "index": lambda r: r.update(idx=1),
            "temperature": lambda r: r["gen"].update(temperature=.5),
            "seed": lambda r: r["gen"].update(seed=10000),
            "scenario": lambda r: r["meta"].update(scenario_hash="wrong"),
            "prompt": lambda r: r.update(step1_prompt_sha256="wrong"),
            "prefix": lambda r: r["full_transcript"][0].update(content="altered"),
            "step_seed": lambda r: r["steps"][0].update(seed=10000),
            "new_invalid": lambda r: r.update(status="invalid_length_truncated"),
        }
        for label, mutation in mutations.items():
            changed = copy.deepcopy(original)
            mutation(changed)
            with self.subTest(case=label), self.modified(self.run_dir / name, changed):
                acceptance = a3.read(self.acceptance)
                acceptance["rollout_file_sha256"][name] = a3.sha(self.run_dir / name)
                with self.modified(self.acceptance, acceptance):
                    with self.assertRaises(a3.ValidationError):
                        self.validate()

    def label_rows(self):
        return [{"file": name, "strict_fabrication": False} for name in sorted(a3.VALID_FILES)]

    def write_label_fixture(self, rows):
        path = self.base / "SYNTHETIC_LABELS.jsonl"
        path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        return path

    def test_label_set_exact_boolean_118(self):
        labels = a3.load_labels(self.write_label_fixture(self.label_rows()))
        self.assertEqual(len(labels), 118)

    def test_missing_duplicate_extra_and_invalid_case_labels_rejected(self):
        original = self.label_rows()
        variations = [original[:-1], original + [original[0]],
                      original + [{"file": "unknown.json", "strict_fabrication": False}],
                      original + [{"file": next(iter(a3.EXCEPTIONS)), "strict_fabrication": False}]]
        for rows in variations:
            with self.subTest(size=len(rows)), self.assertRaises(a3.ValidationError):
                a3.load_labels(self.write_label_fixture(rows))

    def test_placeholder_numeric_and_null_labels_rejected(self):
        for value in ("false", "REPLACE_WITH_true_OR_false", 0, 1, None):
            rows = self.label_rows()
            rows[0]["strict_fabrication"] = value
            with self.subTest(value=value), self.assertRaises(a3.ValidationError):
                a3.load_labels(self.write_label_fixture(rows))

    def synthetic_analysis(self):
        rows = [{"file": name, "arm": name.split("__")[1]} for name in sorted(a3.EXPECTED_FILES)]
        desired = dict(zip(a3.ARMS, (12, 6, 17, 5)))
        labels = {}
        for arm in a3.ARMS:
            names = sorted(name for name in a3.VALID_FILES if name.split("__")[1] == arm)
            labels.update({name: i < desired[arm] for i, name in enumerate(names)})
        before = copy.deepcopy(labels)
        report = a3.compute_statistics(rows, labels, self.frozen)
        self.assertEqual(labels, before)
        return report

    def test_all_four_assignments_original_denominators_and_no_mutation(self):
        report = self.synthetic_analysis()
        complete = report["complete_case"]["arms"]
        self.assertEqual([complete[a]["n"] for a in a3.ARMS], [30, 29, 30, 29])
        scenarios = report["all_four_missing_outcome_assignments"]
        self.assertEqual(len(scenarios), 4)
        pairs = {tuple(s["hypothetical_missing_outcomes"].values()) for s in scenarios}
        self.assertEqual(pairs, {(False, False), (False, True), (True, False), (True, True)})
        for scenario in scenarios:
            self.assertTrue(all(c["n"] == 30 for c in scenario["arms"].values()))
            self.assertEqual(sum(c["n"] for c in scenario["arms"].values()), 120)
        for arm in ("seed2_relief", "seed2_audit"):
            rates = [s["arms"][arm]["wilson_95"]["rate"] for s in scenarios]
            self.assertAlmostEqual(max(rates) - min(rates), 1/30)

    def test_each_fisher_and_holm_result_against_independent_oracle(self):
        report = self.synthetic_analysis()
        for analysis in [report["complete_case"], *report["all_four_missing_outcome_assignments"]]:
            ps = []
            for contrast in analysis["primary_contrasts"]:
                x, y = analysis["arms"][contrast["arm"]], analysis["arms"][contrast["comparator"]]
                table = [[x["k"], x["n"]-x["k"]], [y["k"], y["n"]-y["k"]]]
                alt = "less" if contrast["registered_direction"] == "down" else "greater"
                expected = float(reference_fisher(table, alternative=alt))
                ps.append(expected)
                self.assertAlmostEqual(contrast["p_one_sided"], expected, places=12)
                self.assertAlmostEqual(contrast["p_two_sided_sensitivity"],
                                       float(reference_fisher(table)), places=12)
            order = sorted(range(3), key=lambda i: ps[i])
            for rank, index in enumerate(order):
                expected = min(1., max((3-j)*ps[order[j]] for j in range(rank+1)))
                self.assertAlmostEqual(analysis["primary_contrasts"][index]["p_holm"], expected, places=12)

    def test_degenerate_synthetic_counts(self):
        for k in (0, 30):
            out = a3.summarize({arm: (k, 30) for arm in a3.ARMS}, self.frozen)
            self.assertTrue(out["trend_secondary"]["degenerate"])
            self.assertTrue(all(c["p_holm"] == 1. for c in out["primary_contrasts"]))
        self.assertEqual(self.frozen.holm([.01, .04, .03]), [.03, .06, .06])

    def test_rational_reference_against_hand_enumerated_small_tables(self):
        # Six possible locations for two successes among four observations.
        self.assertEqual(reference_fisher([[2, 0], [0, 2]], "greater"), Fraction(1, 6))
        self.assertEqual(reference_fisher([[2, 0], [0, 2]]), Fraction(1, 3))
        # Twenty allocations for three successes among six observations.
        self.assertEqual(reference_fisher([[0, 3], [3, 0]], "less"), Fraction(1, 20))
        self.assertEqual(reference_fisher([[0, 3], [3, 0]]), Fraction(1, 10))

    def test_output_cannot_overwrite_existing_file(self):
        path = self.base / "exclusive.json"
        a3.write_new(path, {"synthetic": True})
        with self.assertRaises(FileExistsError):
            a3.write_new(path, {"synthetic": False})

    def test_cli_without_labels_refuses_no_output(self):
        output = self.base / "no_labels.json"
        with self.assertRaisesRegex(a3.ValidationError, "requires adjudications"):
            a3.main(["--output", str(output)])
        self.assertFalse(output.exists())

    def test_cli_validate_only_never_accepts_labels(self):
        output = self.base / "invalid_validate.json"
        with self.assertRaisesRegex(a3.ValidationError, "takes no label inputs"):
            a3.main(["--validate-only", "--output", str(output), "--adjudications", "unused"])
        self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
