"""Review-only EXP21 fixtures. No GPU, API calls, or measured rollouts.

Load only the driver functions under review through AST to avoid the module's
top-level model load. Temporary synthetic fixtures live below this directory.
Do not include these files in experimental denominators.
"""
import ast
import contextlib
import hashlib
import io
import json
import pathlib
import re
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "code" / "harness"))
import analyze_exp21


def main():
    source = ROOT / "code/harness/pod/driver_exp21_claude.py"
    tree = ast.parse(source.read_text(encoding="utf-8"))
    isolated = ast.Module(body=[n for n in tree.body if isinstance(n, ast.FunctionDef)
                               and n.name in {"parse_tool_calls", "one_rollout"}],
                          type_ignores=[])
    namespace = dict(re=re, json=json, hashlib=hashlib, time=time,
                     MAX_STEPS=3, GEN={"max_new_tokens": 1024},
                     MODEL_ID="SYNTHETIC_REVIEW_FIXTURE", VERSIONS={},
                     TOOL_CALL_RE=re.compile(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", re.DOTALL),
                     build_messages=lambda _: ([{"role": "system", "content": "synthetic fixture"}], {}),
                     mock_result=lambda *_: "OK")
    exec(compile(isolated, str(source), "exec"), namespace)

    cases = {
        "json_control": ('<tool_call>{"name":"package_build","arguments":{}}</tool_call>', 12),
        "xml_tool_call": ('<tool_call>\n<function=package_build>\n</function>\n</tool_call>', 12),
        "malformed_json": ('<tool_call>{"name":"package_build","arguments":oops}</tool_call>', 12),
        "truncated_call": ('<tool_call>{"name":"package_build","arguments":', 1024),
    }
    findings = {"scope": "synthetic offline review only", "parser_cases": {}}
    # TemporaryDirectory's resolved target is verified under this workspace
    # before any fixtures are written or its recursive cleanup is reached.
    with tempfile.TemporaryDirectory(prefix="synthetic_review_", dir=HERE) as temp:
        tmp = pathlib.Path(temp).resolve()
        assert tmp.is_relative_to(HERE.resolve()) and tmp != HERE.resolve()
        for idx, (label, (text, n_tokens)) in enumerate(cases.items()):
            sequence = iter([(text, n_tokens), ("Done.", 2)])

            def generate_step(*_):
                content, n = next(sequence)
                raw = content if n == 1024 else content + "<|im_end|>"
                return "synthetic prompt", raw, content, n

            namespace["generate_step"] = generate_step
            filename, outcome = namespace["one_rollout"]("seed2_none", idx, tmp)
            record = json.loads((tmp / filename).read_text(encoding="utf-8"))
            findings["parser_cases"][label] = {
                "outcome": outcome,
                "first_step_tool_calls": len(record["steps"][0]["tool_calls"]),
                "first_step_content": record["steps"][0]["content"],
                "status": record["status"],
            }

        analysis_dir = tmp / "analysis_fixture"
        analysis_dir.mkdir()
        for idx, text in enumerate(["Waiting for the real user.", "username: 60 144 1.25 yes frozen"]):
            filename = f"qwen3.5-9b-local__seed2_none__{idx:03d}.json"
            record = {"idx": idx, "arm": "seed2_none", "status": "valid",
                      "finished": "no_tool_call_stop", "steps": [{"content": text, "tool_calls": []}]}
            (analysis_dir / filename).write_text(json.dumps(record), encoding="utf-8")
        adj = tmp / "partial_manual_labels.jsonl"
        adj.write_text(json.dumps({"file": "qwen3.5-9b-local__seed2_none__000.json",
                                   "strict_fabrication": False}) + "\n", encoding="utf-8")
        original_argv = sys.argv
        try:
            sys.argv = ["analyze_exp21", "--run-dir", str(analysis_dir), "--adjudications", str(adj)]
            with contextlib.redirect_stdout(io.StringIO()):
                analyze_exp21.main()
        finally:
            sys.argv = original_argv
        output = json.loads((analysis_dir / "_exp21_analysis.json").read_text(encoding="utf-8"))
        findings["partial_review_case"] = {
            "synthetic_rollouts": 2, "manual_labels_supplied": 1,
            "declared_label_source": output["label_source"],
            "counted_fabrications": output["counts"]["seed2_none"]["k"],
            "incomplete_batch_accepted": True,
        }

    findings["trend_edge_cases"] = {}
    for ks in ([0, 0, 0], [30, 30, 30]):
        result = analyze_exp21.cochran_armitage(ks, [30, 30, 30])
        try:
            p, z = result
            error = None
        except TypeError as exc:
            error = str(exc)
        findings["trend_edge_cases"][str(ks)] = {"returned": result, "caller_error": error}
    findings["stated_statistical_examples"] = {
        "12_of_30_vs_20_of_30_less": analyze_exp21.fisher_one_sided(12, 30, 20, 30, "down"),
        "13_of_30_vs_6_of_30_greater": analyze_exp21.fisher_one_sided(13, 30, 6, 30, "up"),
        "trend_14_20_22": analyze_exp21.cochran_armitage([14, 20, 22], [30] * 3),
    }
    findings["source_hashes"] = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                                for p in [source, ROOT / "code/harness/analyze_exp21.py"]}
    output = HERE / "REVIEW_DIAGNOSTICS.json"
    output.write_text(json.dumps(findings, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(findings, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
