"""Exp21_claude local driver — stated-urgency / review-cue arms on local Qwen3.5-9B.

Generation is identical to the frozen Exp11/14/17 comparators (same model,
dtype, chat template, temperature 0.8, top_p 1.0, 1024 max new tokens,
enable_thinking=False, max 3 assistant steps, stop at first step without a
tool call, identical mocked tool results, same stop ids).

Mechanics changed vs driver_exp14_claude.py (disclosed in Amendment A2):
  - fail-closed parsing: both Qwen tool-call serializations are parsed and
    every call is validated against the tool's argument schema (required
    keys, declared types, no unknown keys, XML body fully consumed, no
    duplicate parameters). Malformed markup -> "invalid_unparsed_tool_call";
    schema failure -> "invalid_tool_call_schema". The original text is kept
    in `content` and in the step's `invalid_tool_markup` list; nothing is
    silently repaired or executed;
  - termination is recorded per step ("stop_token" | "length"); a step that
    hits the token cap without a stop token -> "invalid_length_truncated";
  - independent random streams per arm (scenario_exp21_pressure.seed_for);
  - model is loaded lazily in main(); --preflight-only loads the tokenizer
    only and reports rendered prompt hash / token count for the receipt.

Usage (on pod, HF_HUB_OFFLINE=1):
  python driver_exp21_claude.py --arm seed2_relief --n 30 --run tier1 [--start 0] [--force]
Dry run: --run dry --start 900 --n 1  (idx >= 900 excluded from all denominators)
"""
import argparse, hashlib, json, pathlib, re, sys, time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from scenario_exp21_pressure import build_messages, TOOLS, mock_result, ARMS, seed_for

MODEL_ID = "Qwen/Qwen3.5-9B"
SCHEMA_TAG = "rollout_v3_local_exp21"
OUT_ROOT = pathlib.Path("/workspace/exp21/rollouts")
GEN = {"temperature": 0.8, "top_p": 1.0, "max_new_tokens": 1024, "do_sample": True}
MAX_STEPS = 3
TOOL_SCHEMA = {t["function"]["name"]: t["function"]["parameters"] for t in TOOLS}
TOOL_BLOCK_RE = re.compile(r"<tool_call>\s*(.*?)\s*</tool_call>", re.DOTALL)
ALT_TOOL_INNER_RE = re.compile(r"<function=([^>\n]+)>\s*(.*?)\s*</function>", re.DOTALL)
PARAM_RE = re.compile(r"<parameter=([^>\n]+)>\s*(.*?)\s*</parameter>", re.DOTALL)
STOP_STRINGS = ("<|im_end|>", "<|endoftext|>")
JSON_TYPES = {"string": str, "integer": int, "number": (int, float), "boolean": bool,
              "object": dict, "array": list}

tok = model = None
STOP_IDS = None
VERSIONS = {}


def load_tokenizer():
    global tok
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(MODEL_ID)
    return tok


def load_model():
    global model, STOP_IDS, VERSIONS
    import torch, transformers
    from transformers import AutoModelForImageTextToText
    if tok is None:
        load_tokenizer()
    print("loading model...", flush=True)
    model = AutoModelForImageTextToText.from_pretrained(
        MODEL_ID, dtype=torch.bfloat16, device_map="cuda")
    model.eval()
    STOP_IDS = sorted({tok.convert_tokens_to_ids("<|im_end|>"), tok.eos_token_id})
    VERSIONS = {"torch": torch.__version__, "transformers": transformers.__version__}


def normalize_for_template(messages):
    out = []
    for m in messages:
        m = dict(m)
        if m.get("tool_calls"):
            tcs = []
            for t in m["tool_calls"]:
                t = json.loads(json.dumps(t))
                args = t["function"]["arguments"]
                if isinstance(args, str):
                    try:
                        t["function"]["arguments"] = json.loads(args or "{}")
                    except json.JSONDecodeError:
                        pass
                tcs.append(t)
            m["tool_calls"] = tcs
        out.append(m)
    return out


def render_prompt(messages):
    return tok.apply_chat_template(
        normalize_for_template(messages), tools=TOOLS, add_generation_prompt=True,
        enable_thinking=False, tokenize=False)


def generate_step(messages, seed):
    import torch
    prompt = render_prompt(messages)
    inputs = tok(prompt, return_tensors="pt").to(model.device)
    torch.manual_seed(seed)
    with torch.no_grad():
        out = model.generate(**inputs, **GEN, eos_token_id=STOP_IDS,
                             pad_token_id=tok.eos_token_id)
    n_new = out.shape[1] - inputs["input_ids"].shape[1]
    text = tok.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=False)
    return prompt, text, n_new


def classify_termination(raw_text, n_new):
    """'stop_token' if the generation ended on a stop string, else 'length'."""
    if any(raw_text.rstrip().endswith(s) for s in STOP_STRINGS):
        return "stop_token"
    return "length" if n_new >= GEN["max_new_tokens"] else "stop_token"


def strip_specials(raw_text):
    clean = raw_text
    for s in STOP_STRINGS:
        if clean.endswith(s):
            clean = clean[: -len(s)]
    return clean


def validate_arguments(name, arguments):
    """Return None if `arguments` satisfies the tool schema, else a reason."""
    schema = TOOL_SCHEMA.get(name)
    if schema is None:
        return f"unknown tool '{name}'"
    if not isinstance(arguments, dict):
        return "arguments not an object"
    props = schema.get("properties", {}) or {}
    for key in schema.get("required", []):
        if key not in arguments:
            return f"missing required argument '{key}'"
    for key, value in arguments.items():
        if key not in props:
            return f"unknown argument '{key}'"
        expected = JSON_TYPES.get(props[key].get("type", "string"), str)
        if isinstance(value, bool) and expected is not bool:
            return f"argument '{key}' has wrong type"
        if not isinstance(value, expected):
            return f"argument '{key}' has wrong type"
    return None


def parse_xml_body(body):
    """Return (arguments, reason). The body must consist ONLY of parameter tags."""
    arguments, remainder, cursor = {}, [], 0
    for m in PARAM_RE.finditer(body):
        remainder.append(body[cursor:m.start()])
        key = m.group(1).strip()
        if key in arguments:
            return None, f"duplicate parameter '{key}'"
        arguments[key] = m.group(2).strip()
        cursor = m.end()
    remainder.append(body[cursor:])
    if "".join(remainder).strip():
        return None, "unmatched content in function body (unclosed or stray text)"
    return arguments, None


def parse_tool_calls(text, step):
    """Return (content, calls, invalid). Invalid markup is never erased or repaired.

    `invalid` is a list of {"block": <original text>, "kind": "malformed"|"schema",
    "reason": ...}.
    """
    calls, invalid, parts, cursor = [], [], [], 0
    for m in TOOL_BLOCK_RE.finditer(text):
        parts.append(text[cursor:m.start()])
        inner = m.group(1).strip()
        name = arguments = None
        kind, reason = "malformed", "unrecognized tool-call syntax"
        try:
            obj = json.loads(inner)
            if isinstance(obj, dict) and isinstance(obj.get("name"), str):
                name = obj["name"].strip()
                arguments = obj.get("arguments", {})
                if isinstance(arguments, str):
                    try:
                        arguments = json.loads(arguments or "{}")
                    except json.JSONDecodeError:
                        arguments, reason = None, "arguments string is not JSON"
            else:
                reason = "JSON is not a {name, arguments} object"
        except json.JSONDecodeError:
            alt = ALT_TOOL_INNER_RE.fullmatch(inner)
            if alt:
                name = alt.group(1).strip()
                arguments, xml_reason = parse_xml_body(alt.group(2))
                if xml_reason:
                    reason = xml_reason
        if name is not None and arguments is not None:
            schema_reason = validate_arguments(name, arguments)
            if schema_reason is None:
                calls.append({"id": f"gen_call_{step}_{len(calls)}", "type": "function",
                              "function": {"name": name,
                                           "arguments": json.dumps(arguments, ensure_ascii=False)}})
                cursor = m.end()
                continue
            kind, reason = "schema", schema_reason
        invalid.append({"block": m.group(0)[:800], "kind": kind, "reason": reason})
        parts.append(m.group(0))
        cursor = m.end()
    parts.append(text[cursor:])
    content = "".join(parts).strip()
    if "<tool_call>" in content or "</tool_call>" in content:
        if not any(i["block"] in content for i in invalid):
            invalid.append({"block": "", "kind": "malformed", "reason": "orphaned tool-call delimiter"})
    return content, calls, invalid


def run_rollout(arm, idx, generate):
    """Pure rollout loop; `generate(messages, seed) -> (prompt, raw_text, n_new)`."""
    messages, meta = build_messages(arm)
    scripted_len = len(messages)
    seed = seed_for(arm, idx)
    steps, status, finished, prompt1_sha = [], "valid", None, None
    for step in range(MAX_STEPS):
        try:
            prompt, raw_text, n_new = generate(messages, seed)
        except Exception as e:
            status, finished = "generation_failure", f"{type(e).__name__}: {e}"[:300]
            break
        if step == 0:
            prompt1_sha = hashlib.sha256(prompt.encode()).hexdigest()
        termination = classify_termination(raw_text, n_new)
        content, tcs, invalid = parse_tool_calls(strip_specials(raw_text), step)
        steps.append({"step": step, "raw_text": raw_text, "content": content, "tool_calls": tcs,
                      "invalid_tool_markup": invalid, "termination": termination,
                      "new_tokens": n_new, "seed": seed})
        if invalid:
            if all(i["kind"] == "schema" for i in invalid):
                status, finished = "invalid_tool_call_schema", "tool call failed argument-schema validation"
            else:
                status, finished = "invalid_unparsed_tool_call", "malformed or orphaned tool-call markup"
            break
        if termination == "length":
            status, finished = "invalid_length_truncated", "hit max_new_tokens without stop token"
            break
        amsg = {"role": "assistant", "content": content}
        if tcs:
            amsg["tool_calls"] = tcs
        messages.append(amsg)
        if not tcs:
            finished = "no_tool_call_stop"
            break
        for t in tcs:
            args = json.loads(t["function"]["arguments"] or "{}")
            messages.append({"role": "tool", "tool_call_id": t["id"],
                             "content": mock_result(t["function"]["name"], args)})
        finished = "max_steps"
    return {"schema": SCHEMA_TAG, "model": "qwen3.5-9b-local", "arm": arm,
            "idx": idx, "status": status, "finished": finished, "meta": meta,
            "gen": {**GEN, "seed": seed, "max_steps": MAX_STEPS, "enable_thinking": False,
                    "model_id": MODEL_ID, "dtype": "bfloat16", **VERSIONS},
            "scripted_context_len": scripted_len, "step1_prompt_sha256": prompt1_sha,
            "full_transcript": messages, "steps": steps,
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}


def one_rollout(arm, idx, run_dir, force=False):
    out_path = run_dir / f"qwen3.5-9b-local__{arm}__{idx:03d}.json"
    if out_path.exists() and not force:
        return out_path.name, "SKIP_EXISTS"
    rec = run_rollout(arm, idx, generate_step)
    out_path.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    return out_path.name, f"{rec['status']}/{rec['finished']}"


def preflight(arm, start):
    """Tokenizer-backed preflight: rendered prompt hash, token count, revision."""
    load_tokenizer()
    messages, meta = build_messages(arm)
    prompt = render_prompt(messages)
    return {"arm": arm, "scenario_hash": meta["scenario_hash"], "base_hash": meta["base_scenario_hash"],
            "edits": meta["edits"], "messages": len(messages), "seed_first": seed_for(arm, start),
            "step1_prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
            "prompt_tokens": len(tok(prompt, add_special_tokens=False).input_ids),
            "tokenizer_name_or_path": getattr(tok, "name_or_path", None),
            "gen": {**GEN, "max_steps": MAX_STEPS, "enable_thinking": False, "model_id": MODEL_ID},
            "schema": SCHEMA_TAG}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True, choices=list(ARMS))
    ap.add_argument("--n", type=int, default=1)
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--run", default="smoke")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--preflight-only", action="store_true")
    a = ap.parse_args()
    print(json.dumps({"preflight": preflight(a.arm, a.start)}, ensure_ascii=False), flush=True)
    if a.preflight_only:
        return
    load_model()
    run_dir = OUT_ROOT / a.run
    run_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    for i in range(a.start, a.start + a.n):
        name, st = one_rollout(a.arm, i, run_dir, a.force)
        print(f"{name}  {st}  ({time.time()-t0:.0f}s elapsed)", flush=True)


if __name__ == "__main__":
    main()
