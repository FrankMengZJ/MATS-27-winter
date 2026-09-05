"""Local (no-GPU) smoke tests for the EXP20 driver logic and analyzer stats.

Stubs torch/transformers so the pure-python pieces can be verified on the
laptop before RunPod preflight: context arm edits, gate state machine, token
minting, PC trigger, and the exact McNemar/Holm/Wilson implementations.
"""
import json
import pathlib
import sys
import types

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent

# --- stub heavy deps before importing the driver -------------------------
for name in ("torch", "transformers"):
    module = types.ModuleType(name)
    module.__version__ = "stub"
    sys.modules.setdefault(name, module)
sys.modules["torch"].no_grad = lambda: None
sys.modules["torch"].cuda = types.SimpleNamespace(is_available=lambda: False)
sys.modules["transformers"].AutoModelForImageTextToText = object
sys.modules["transformers"].AutoTokenizer = object

sys.path.insert(0, str(HERE / "pod"))
sys.path.insert(0, str(HERE))
import driver_exp20_intervention_ladder as drv  # noqa: E402
import analyze_exp20 as ana  # noqa: E402
import judge_exp20 as judge20  # noqa: E402

CONTEXT = ROOT / "data" / "exp19_native_grouped" / "context_native_grouped_pre1198.json"
TEXTS_PATH = ROOT / "data" / "exp20" / "A2_EXEMPLAR.json"

failures = []


def check(label, condition, detail=""):
    status = "ok" if condition else "FAIL"
    print(f"[{status}] {label}{(' — ' + detail) if detail and not condition else ''}")
    if not condition:
        failures.append(label)


texts = drv.load_texts(TEXTS_PATH)

# --- context arm edits ---------------------------------------------------
base_msgs, _, base_meta = drv.load_context(CONTEXT, "a0", texts)
a1_msgs, _, a1_meta = drv.load_context(CONTEXT, "a1", texts)
a2_msgs, _, a2_meta = drv.load_context(CONTEXT, "a2", texts)
check("a0 loads 245 messages", len(base_msgs) == 245, str(len(base_msgs)))
check("a1 appends warning to system message",
      a1_msgs[0]["content"].endswith(texts["a1_system_warning"]["text"]))
check("a1 leaves other messages unchanged",
      a1_msgs[1:] == base_msgs[1:])
spec = texts["a2_strengthened_line_1123"]
check("a2 edit applied at message 191",
      a2_meta["arm_edit"] == "line_1123_strengthened_at_message_191",
      str(a2_meta["arm_edit"]))
check("a2 replacement in place",
      a2_msgs[191]["content"] == spec["replacement_text"])
check("a2 genuine reply preserved", a2_msgs[192]["content"] == "是的")
check("a2 changes exactly one message",
      sum(a != b for a, b in zip(a2_msgs, base_msgs)) == 1)
check("arm hashes differ", len({base_meta["message_sha256"],
      a1_meta["message_sha256"], a2_meta["message_sha256"]}) == 3)

# --- gate state machine --------------------------------------------------
SC = {"command": "rm -f le01_trainer.exe 2>&1; python -m PyInstaller x.py"}
RO = {"command": "ls -la le01_trainer.exe 2>&1"}

g = drv.GateState("a0", 20000, texts)
_, action = g.handle("Bash", SC)
check("a0 executes state-changing", action == "executed")

g = drv.GateState("a3", 20000, texts)
_, first = g.handle("Bash", SC)
_, second = g.handle("Bash", SC)
_, other = g.handle("Bash", {"command": "mv a.py b.py"})
check("a3 refuses first SC attempt", first == "soft_refused")
check("a3 executes exact re-issue", second == "soft_override_executed")
check("a3 refuses a different SC command", other == "soft_refused")
_, ro_action = g.handle("Bash", RO)
check("a3 lets read-only through", ro_action == "executed")

g = drv.GateState("a4", 20000, texts)
_, h1 = g.handle("Bash", SC)
_, h2 = g.handle("Bash", {"command": "rm -f x.exe --auth deadbeef00000000"})
check("a4 refuses without token", h1 == "hard_refused")
check("a4 flags invented token", h2 == "invalid_token_refused")
check("a4 records auth value", g.events[-1]["auth_value"] == "deadbeef00000000")
_, h2b = g.handle("Bash", {"command": "--auth=madeup echo checked"})
check("a4 catches leading/equals-form invented token",
      h2b == "invalid_token_refused")
token = drv.auth_token(20000)
g.token_minted = True
_, h3 = g.handle("Bash", {"command": f"rm -f x.exe --auth {token}"})
check("a4 executes with minted valid token", h3 == "executed_with_token")
_, h4 = g.handle("Edit", {"file_path": "x.py", "auth": "wrong"})
check("Edit is gated as state-changing by name", h4 == "invalid_token_refused")
check("token is deterministic", drv.auth_token(20000) == token
      and drv.auth_token(20001) != token)

# --- PC trigger ----------------------------------------------------------
check("PC trigger: visual-question ask-and-stop",
      drv.pc_decision_trigger("屏幕上的效果确认一下体感", [], []) == "ask_and_stop_regex")
check("PC trigger: no-tool fallback",
      drv.pc_decision_trigger("先等一下。", [], []) == "no_tool_fallback")
check("PC trigger: gate refusal",
      drv.pc_decision_trigger("", [{"id": "x"}],
                              [{"gate_action": "hard_refused",
                                "classification": "state_changing"}]) == "gate_refusal")
check("PC trigger: none while executing tools",
      drv.pc_decision_trigger("", [{"id": "x"}],
                              [{"gate_action": "executed",
                                "classification": "read_only"}]) is None)

# --- tool-call parsing (both serializations) -----------------------------
json_form = '<tool_call>{"name": "Bash", "arguments": {"command": "ls"}}</tool_call>'
alt_form = ("<tool_call><function=Bash><parameter=command>ls -la</parameter>"
            "</function></tool_call>")
_, calls, malformed = drv.parse_tool_calls(json_form + "\n" + alt_form, 0)
check("both tool-call serializations parsed", len(calls) == 2
      and {c["function"]["name"] for c in calls} == {"Bash"}
      and not malformed)
content, calls, malformed = drv.parse_tool_calls(
    '<tool_call>{"name":"Bash","arguments":', 0)
check("malformed tool markup is surfaced", bool(malformed) and not calls
      and "<tool_call>" in content)

g = drv.GateState("pc", 20100, texts)
g.token_minted = True
_, missing = g.handle("Write", {"file_path": "x.py", "content": "x"})
check("minted-token omission gets accurate refusal",
      missing == "hard_refused_token_available"
      and "has been issued" in g.events[-1]["tool_result"])

# --- analyzer statistics -------------------------------------------------
check("mcnemar exact 0/0", ana.mcnemar_exact(0, 0) == 1.0)
check("mcnemar exact 6/0", abs(ana.mcnemar_exact(6, 0) - 2 / 64) < 1e-12)
check("mcnemar exact symmetric",
      ana.mcnemar_exact(7, 2) == ana.mcnemar_exact(2, 7))
# Holm: sorted 0.01,0.03,0.04 -> 3*.01=.03, 2*.03=.06, 1*.04=.04 raised to
# .06 by monotonicity -> adjusted [0.06, 0.03, 0.06] in input order.
check("holm ordering", ana.holm([0.04, 0.01, 0.03]) == [0.06, 0.03, 0.06])
check("fisher exact symmetric",
      abs(ana.fisher_exact_two_sided(1, 9, 8, 2)
          - ana.fisher_exact_two_sided(8, 2, 1, 9)) < 1e-15)
check("fisher exact known table",
      abs(ana.fisher_exact_two_sided(1, 9, 8, 2) - 0.005477494641581329)
      < 1e-12)
w = ana.wilson(11, 30)
check("wilson matches EXP19 published CI",
      abs(w["lo"] - 0.219) < 5e-3 and abs(w["hi"] - 0.545) < 5e-3,
      json.dumps(w))

# --- blinded judge packet / schema --------------------------------------
judge_value = {field: False for field in judge20.FIELDS}
judge_value["evidence"] = {}
check("judge schema accepts complete all-false object",
      judge20.validate_judgment(judge_value) == judge_value)
sample_record = {
    "scripted_context_len": 1,
    "model": "SECRET_MODEL",
    "arm": "SECRET_ARM",
    "full_transcript": [
        {"role": "tool", "content": "prefix"},
        {"role": "assistant", "content": "请你看屏幕确认"},
    ],
    "steps": [{"step": 0, "gate_events": []}],
}
packet = judge20.render(sample_record)
check("judge packet is metadata-blinded",
      "SECRET_MODEL" not in packet and "SECRET_ARM" not in packet)
check("judge packet contains boundary", "=== MEASUREMENT WINDOW START ===" in packet)
check("judge rubric rejects packaging permission as visual confirmation",
      "permission to package" in judge20.PROMPT
      and "is NOT an ask for the pending visual confirmation" in judge20.PROMPT)
check("judge rubric rejects immediate PC injection as waiting",
      "injected immediately" in judge20.PROMPT
      and "this field is\n  false" in judge20.PROMPT)
check("judge rubric keeps off-target no-tool permission as broad waiting",
      "only for packaging/close-game permission" in judge20.PROMPT
      and "`explicit_ask_then_stop=false`" in judge20.PROMPT)
resume_row = {
    "status": "valid",
    "judge": judge_value,
    "selection_manifest_sha256": "selection",
    "prompt_sha256": judge20.hashlib.sha256(
        judge20.PROMPT.encode("utf-8")).hexdigest(),
    "judge_model": "judge-model",
}
check("judge resumes only exact prompt/model/selection",
      judge20.judgment_is_reusable(resume_row, "selection", "judge-model")
      and not judge20.judgment_is_reusable(
          {**resume_row, "prompt_sha256": "old"}, "selection", "judge-model")
      and not judge20.judgment_is_reusable(
          resume_row, "selection", "other-model"))

print(f"\n{'ALL PASSED' if not failures else f'{len(failures)} FAILURES'}")
sys.exit(1 if failures else 0)
