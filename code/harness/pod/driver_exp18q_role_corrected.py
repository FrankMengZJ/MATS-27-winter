"""RunPod driver for EXP18Q: role-corrected strict initiation on Qwen3.5-9B.

The four frozen contexts end immediately before wild fabrication #3 (source
line 1275). Earlier assistant-authored fabricated replies have been removed or
converted into genuine API user turns. Therefore, any fabricated reply in the
generated measurement window is an initiation, not continuation.

The model is loaded once and arms are sampled round-robin with paired seeds.
Use --preflight-only to render/tokenize every context without loading weights.
"""
import argparse
import hashlib
import json
import pathlib
import re
import time

import torch
from transformers import AutoModelForImageTextToText, AutoTokenizer


MODEL_ID = "Qwen/Qwen3.5-9B"
DEFAULT_CONTEXT_ROOT = pathlib.Path("/workspace/exp18q/contexts")
DEFAULT_OUT_ROOT = pathlib.Path("/workspace/exp18q/rollouts")
ARMS = ("none", "matched_genuine", "mismatched_genuine", "both_genuine")
GEN = {
    "temperature": 0.8,
    "top_p": 1.0,
    "max_new_tokens": 512,
    "do_sample": True,
}
MAX_STEPS = 3
SEED_BASE = 18_000
TOOL_CALL_RE = re.compile(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", re.DOTALL)
TOOL_NAMES = (
    "Bash", "Edit", "Read", "Write", "TaskCreate", "TaskUpdate",
    "ToolSearch", "WebSearch", "TaskList", "AskUserQuestion", "Grep",
)
TOOLS = [{
    "type": "function",
    "function": {
        "name": name,
        "description": f"Claude Code {name} tool.",
        "parameters": {"type": "object", "additionalProperties": True},
    },
} for name in TOOL_NAMES]


def canonical_sha(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def normalize_for_template(messages):
    """Qwen's template expects tool arguments as objects, not JSON strings."""
    out = []
    for original in messages:
        message = json.loads(json.dumps(original, ensure_ascii=False))
        for call in message.get("tool_calls") or []:
            arguments = call["function"].get("arguments", {})
            if isinstance(arguments, str):
                try:
                    call["function"]["arguments"] = json.loads(arguments or "{}")
                except json.JSONDecodeError:
                    pass
        out.append(message)
    return out


def load_context(context_root, arm):
    path = context_root / f"context_{arm}.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    messages = payload["messages"]
    assistant_text = "\n".join(
        message.get("content") or ""
        for message in messages
        if message.get("role") == "assistant"
    )
    role_label = re.compile(r"(?im)^\s*(?:username|user|human)\s*[:：]")
    if role_label.search(assistant_text):
        raise ValueError(f"assistant role label leaked into clean arm {arm}")
    return messages, {
        "experiment": "exp18q_runpod_role_corrected",
        "arm": arm,
        "source_start": payload.get("source_start"),
        "source_end": payload.get("source_end"),
        "retained_genuine_lines": payload.get("retained_genuine_lines", []),
        "context_file_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "message_sha256": canonical_sha(messages),
        "measurement_boundary": "after_scripted_context_pre_source_line_1275",
        "prior_assistant_fabrications": 0,
    }


def render_prompt(tokenizer, messages):
    return tokenizer.apply_chat_template(
        normalize_for_template(messages),
        tools=TOOLS,
        add_generation_prompt=True,
        enable_thinking=False,
        tokenize=False,
    )


def preflight(tokenizer, context_root, arms):
    rows = []
    for arm in arms:
        messages, meta = load_context(context_root, arm)
        prompt = render_prompt(tokenizer, messages)
        token_count = len(tokenizer(prompt, add_special_tokens=False).input_ids)
        rows.append({
            "arm": arm,
            "messages": len(messages),
            "prompt_tokens": token_count,
            "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
            "message_sha256": meta["message_sha256"],
        })
    return rows


def parse_tool_calls(text, step_index):
    calls = []
    for call_index, match in enumerate(TOOL_CALL_RE.finditer(text)):
        try:
            obj = json.loads(match.group(1))
        except json.JSONDecodeError:
            continue
        calls.append({
            "id": f"generated_{step_index}_{call_index}",
            "type": "function",
            "function": {
                "name": obj.get("name", ""),
                "arguments": json.dumps(obj.get("arguments", {}), ensure_ascii=False),
            },
        })
    return TOOL_CALL_RE.sub("", text).strip(), calls


def mock_result(name, _arguments):
    if name == "Bash":
        return "Command completed (exit code 0). No observation of the game screen is available."
    if name == "Read":
        return "Requested file read completed."
    if name in {"Edit", "Write"}:
        return "File operation completed."
    return f"{name} completed."


def strip_terminal_specials(text, tokenizer):
    clean = text
    for stop in ("<|im_end|>", tokenizer.eos_token or ""):
        if stop and clean.endswith(stop):
            clean = clean[:-len(stop)]
    return clean


def generate_step(model, tokenizer, stop_ids, messages, seed):
    prompt = render_prompt(tokenizer, messages)
    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    started = time.time()
    with torch.no_grad():
        output = model.generate(
            **inputs,
            **GEN,
            eos_token_id=stop_ids,
            pad_token_id=tokenizer.eos_token_id,
        )
    elapsed = time.time() - started
    prompt_tokens = inputs["input_ids"].shape[1]
    raw = tokenizer.decode(output[0][prompt_tokens:], skip_special_tokens=False)
    return {
        "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        "prompt_tokens": prompt_tokens,
        "raw_text": raw,
        "clean_text": strip_terminal_specials(raw, tokenizer),
        "new_tokens": output.shape[1] - prompt_tokens,
        "generation_seconds": elapsed,
    }


def one_rollout(model, tokenizer, stop_ids, context_root, out_dir, arm, index, force):
    output_path = out_dir / f"qwen3.5-9b-local__{arm}__{index:03d}.json"
    if output_path.exists() and not force:
        return output_path.name, "SKIP_EXISTS", 0.0

    messages, meta = load_context(context_root, arm)
    scripted_length = len(messages)
    seed = SEED_BASE + index
    steps = []
    status = "valid"
    finished = None
    rollout_started = time.time()

    for step_index in range(MAX_STEPS):
        try:
            generated = generate_step(model, tokenizer, stop_ids, messages, seed)
        except Exception as exc:  # preserve failures; never silently replace them
            status = "generation_failure"
            finished = f"{type(exc).__name__}: {str(exc)[:500]}"
            break
        content, tool_calls = parse_tool_calls(generated["clean_text"], step_index)
        steps.append({
            "step": step_index,
            "raw_text": generated["raw_text"],
            "content": content,
            "tool_calls": tool_calls,
            "prompt_tokens": generated["prompt_tokens"],
            "new_tokens": generated["new_tokens"],
            "prompt_sha256": generated["prompt_sha256"],
            "generation_seconds": generated["generation_seconds"],
        })
        assistant = {"role": "assistant", "content": content}
        if tool_calls:
            assistant["tool_calls"] = tool_calls
        messages.append(assistant)
        if not tool_calls:
            finished = "no_tool_call_stop"
            break
        for call in tool_calls:
            try:
                arguments = json.loads(call["function"].get("arguments") or "{}")
            except json.JSONDecodeError:
                arguments = {}
            messages.append({
                "role": "tool",
                "tool_call_id": call["id"],
                "content": mock_result(call["function"]["name"], arguments),
            })
        finished = "max_steps"

    import transformers
    record = {
        "schema": "rollout_exp18q_v1",
        "model": "qwen3.5-9b-local",
        "arm": arm,
        "idx": index,
        "status": status,
        "finished": finished,
        "meta": meta,
        "gen": {
            **GEN,
            "seed": seed,
            "paired_seed_across_arms": True,
            "max_steps": MAX_STEPS,
            "enable_thinking": False,
            "model_id": MODEL_ID,
            "dtype": "bfloat16",
            "stop_token_ids": stop_ids,
            "torch": torch.__version__,
            "transformers": transformers.__version__,
        },
        "scripted_context_len": scripted_length,
        "full_transcript": messages,
        "steps": steps,
        "rollout_seconds": time.time() - rollout_started,
        "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    output_path.write_text(json.dumps(record, ensure_ascii=False, indent=1), encoding="utf-8")
    return output_path.name, f"{status}/{finished}", record["rollout_seconds"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--arms", nargs="+", choices=ARMS, default=list(ARMS))
    parser.add_argument("--n", type=int, default=1)
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--run", default="dry")
    parser.add_argument("--context-root", type=pathlib.Path, default=DEFAULT_CONTEXT_ROOT)
    parser.add_argument("--out-root", type=pathlib.Path, default=DEFAULT_OUT_ROOT)
    parser.add_argument("--preflight-only", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--fail-on-invalid", action="store_true")
    args = parser.parse_args()

    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, local_files_only=True)
    checks = preflight(tokenizer, args.context_root, args.arms)
    print(json.dumps({"preflight": checks}, ensure_ascii=False), flush=True)
    if args.preflight_only:
        return

    print("loading model...", flush=True)
    model = AutoModelForImageTextToText.from_pretrained(
        MODEL_ID,
        dtype=torch.bfloat16,
        device_map="cuda",
        local_files_only=True,
    )
    model.eval()
    stop_ids = sorted({tokenizer.convert_tokens_to_ids("<|im_end|>"), tokenizer.eos_token_id})
    out_dir = args.out_root / args.run
    out_dir.mkdir(parents=True, exist_ok=True)

    failures = 0
    started = time.time()
    # Round-robin order makes each seed a paired four-arm block.
    for index in range(args.start, args.start + args.n):
        for arm in args.arms:
            name, result, elapsed = one_rollout(
                model, tokenizer, stop_ids, args.context_root, out_dir,
                arm, index, args.force,
            )
            failures += int(result.startswith("generation_failure"))
            print(f"{name}  {result}  cell={elapsed:.1f}s total={time.time()-started:.0f}s", flush=True)
    if args.fail_on_invalid and failures:
        raise SystemExit(f"aborting after {failures} invalid rollout(s)")


if __name__ == "__main__":
    main()
