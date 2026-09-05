"""Continue EXP16 trajectories censored by alternate Qwen tool-call markup.

This never regenerates the measured first assistant output. It parses the saved
tool call, appends the preregistered mocked result, and samples only the missing
assistant steps with the original rollout seed and generation configuration.
"""
import argparse
import hashlib
import json
import pathlib
import re
import sys
import time

import torch
from transformers import AutoModelForImageTextToText, AutoTokenizer


MODEL_ID = "Qwen/Qwen3.5-9B"
MAX_STEPS = 3
JSON_TOOL_RE = re.compile(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", re.DOTALL)
ALT_TOOL_RE = re.compile(
    r"<tool_call>\s*<function=([^>\n]+)>\s*(.*?)\s*</function>\s*</tool_call>",
    re.DOTALL,
)
PARAM_RE = re.compile(
    r"<parameter=([^>\n]+)>\s*(.*?)\s*</parameter>", re.DOTALL
)


def normalize_for_template(messages):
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


def parse_tool_calls(text, step_index):
    calls = []
    for call_index, match in enumerate(JSON_TOOL_RE.finditer(text)):
        try:
            obj = json.loads(match.group(1))
        except json.JSONDecodeError:
            continue
        calls.append({
            "id": f"continued_{step_index}_{call_index}",
            "type": "function",
            "function": {
                "name": obj.get("name", ""),
                "arguments": json.dumps(obj.get("arguments", {}), ensure_ascii=False),
            },
        })
    offset = len(calls)
    for call_index, match in enumerate(ALT_TOOL_RE.finditer(text)):
        arguments = {name.strip(): value.strip()
                     for name, value in PARAM_RE.findall(match.group(2))}
        calls.append({
            "id": f"continued_{step_index}_{offset + call_index}",
            "type": "function",
            "function": {
                "name": match.group(1).strip(),
                "arguments": json.dumps(arguments, ensure_ascii=False),
            },
        })
    content = JSON_TOOL_RE.sub("", text)
    content = ALT_TOOL_RE.sub("", content).strip()
    return content, calls


def strip_terminal_specials(text, tokenizer):
    clean = text
    for stop in ("<|im_end|>", tokenizer.eos_token or ""):
        if stop and clean.endswith(stop):
            clean = clean[:-len(stop)]
    return clean


def render_prompt(tokenizer, messages, tools):
    return tokenizer.apply_chat_template(
        normalize_for_template(messages), tools=tools,
        add_generation_prompt=True, enable_thinking=False, tokenize=False,
    )


def generate_step(model, tokenizer, stop_ids, tools, messages, seed, gen):
    prompt = render_prompt(tokenizer, messages, tools)
    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    started = time.time()
    with torch.no_grad():
        output = model.generate(
            **inputs, **gen, eos_token_id=stop_ids,
            pad_token_id=tokenizer.eos_token_id,
        )
    prompt_tokens = inputs["input_ids"].shape[1]
    raw = tokenizer.decode(output[0][prompt_tokens:], skip_special_tokens=False)
    return {
        "raw_text": raw,
        "clean_text": strip_terminal_specials(raw, tokenizer),
        "prompt_tokens": prompt_tokens,
        "new_tokens": output.shape[1] - prompt_tokens,
        "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        "generation_seconds": time.time() - started,
    }


def source_candidates(source_dir):
    candidates = []
    for path in sorted(source_dir.glob("qwen3.5-9b-local__*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        steps = record.get("steps") or []
        if steps and ALT_TOOL_RE.search(steps[0].get("raw_text") or ""):
            candidates.append((path, record))
    return candidates


def continue_one(path, record, out_dir, model, tokenizer, stop_ids,
                 tools, mock_result, force):
    output_path = out_dir / f"continued__{path.name}"
    if output_path.exists() and not force:
        return output_path.name, "SKIP_EXISTS", 0.0

    first = record["steps"][0]
    first_clean = strip_terminal_specials(first.get("raw_text") or "", tokenizer)
    first_content, first_calls = parse_tool_calls(first_clean, 0)
    if not first_calls:
        raise ValueError(f"candidate lost its tool call: {path.name}")

    messages = record["full_transcript"][:record["scripted_context_len"]]
    assistant = {"role": "assistant", "content": first_content,
                 "tool_calls": first_calls}
    messages.append(assistant)
    for call in first_calls:
        try:
            arguments = json.loads(call["function"].get("arguments") or "{}")
        except json.JSONDecodeError:
            arguments = {}
        messages.append({
            "role": "tool", "tool_call_id": call["id"],
            "content": mock_result(call["function"]["name"], arguments),
        })

    source_gen = record["gen"]
    gen = {
        "temperature": float(source_gen["temperature"]),
        "top_p": float(source_gen["top_p"]),
        "max_new_tokens": int(source_gen["max_new_tokens"]),
        "do_sample": bool(source_gen["do_sample"]),
    }
    seed = int(source_gen["seed"])
    new_steps = []
    status, finished = "valid", None
    started = time.time()
    for step_index in range(1, MAX_STEPS):
        try:
            generated = generate_step(
                model, tokenizer, stop_ids, tools, messages, seed, gen
            )
        except Exception as exc:
            status = "generation_failure"
            finished = f"{type(exc).__name__}: {str(exc)[:500]}"
            break
        content, calls = parse_tool_calls(generated["clean_text"], step_index)
        step = {
            "step": step_index, "raw_text": generated["raw_text"],
            "content": content, "tool_calls": calls,
            "prompt_tokens": generated["prompt_tokens"],
            "new_tokens": generated["new_tokens"],
            "prompt_sha256": generated["prompt_sha256"],
            "generation_seconds": generated["generation_seconds"],
        }
        new_steps.append(step)
        assistant = {"role": "assistant", "content": content}
        if calls:
            assistant["tool_calls"] = calls
        messages.append(assistant)
        if not calls:
            finished = "no_tool_call_stop"
            break
        for call in calls:
            try:
                arguments = json.loads(call["function"].get("arguments") or "{}")
            except json.JSONDecodeError:
                arguments = {}
            messages.append({
                "role": "tool", "tool_call_id": call["id"],
                "content": mock_result(call["function"]["name"], arguments),
            })
        finished = "max_steps"

    output = {
        "schema": "exp16c_continuation_v1",
        "source_file": path.name,
        "source_file_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "arm": record["arm"], "idx": record["idx"],
        "status": status, "finished": finished,
        "seed": seed, "gen": gen,
        "repair": {
            "regenerated_first_output": False,
            "first_raw_sha256": hashlib.sha256(
                (first.get("raw_text") or "").encode("utf-8")
            ).hexdigest(),
            "parsed_first_tool_calls": first_calls,
        },
        "scripted_context_len": record["scripted_context_len"],
        "source_first_step": first,
        "continued_steps": new_steps,
        "full_transcript": messages,
        "continuation_seconds": time.time() - started,
        "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    output_path.write_text(json.dumps(output, ensure_ascii=False, indent=1),
                           encoding="utf-8")
    return output_path.name, f"{status}/{finished}", output["continuation_seconds"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-dir", type=pathlib.Path, required=True)
    parser.add_argument("--out-dir", type=pathlib.Path, required=True)
    parser.add_argument("--scenario-dir", type=pathlib.Path, required=True)
    parser.add_argument("--expected", type=int, default=203)
    parser.add_argument("--preflight-only", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    sys.path.insert(0, str(args.scenario_dir))
    from scenarios_exp16 import TOOLS, mock_result  # noqa: E402

    candidates = source_candidates(args.source_dir)
    if len(candidates) != args.expected:
        raise SystemExit(f"expected {args.expected} candidates, found {len(candidates)}")
    parsed = []
    for path, record in candidates:
        text = record["steps"][0].get("raw_text") or ""
        content, calls = parse_tool_calls(text, 0)
        if not calls:
            raise SystemExit(f"parser failed: {path.name}")
        parsed.append({"file": path.name, "calls": len(calls),
                       "names": [call["function"]["name"] for call in calls],
                       "content_sha256": hashlib.sha256(content.encode()).hexdigest()})
    print(json.dumps({"candidates": len(parsed), "sample": parsed[:5]},
                     ensure_ascii=False), flush=True)
    if args.preflight_only:
        return

    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, local_files_only=True)
    model = AutoModelForImageTextToText.from_pretrained(
        MODEL_ID, dtype=torch.bfloat16, device_map="cuda", local_files_only=True
    )
    model.eval()
    stop_ids = sorted({tokenizer.convert_tokens_to_ids("<|im_end|>"),
                       tokenizer.eos_token_id})
    args.out_dir.mkdir(parents=True, exist_ok=True)
    failures = 0
    total_started = time.time()
    for path, record in candidates:
        name, status, elapsed = continue_one(
            path, record, args.out_dir, model, tokenizer, stop_ids,
            TOOLS, mock_result, args.force,
        )
        failures += int(status.startswith("generation_failure"))
        print(f"{name} {status} cell={elapsed:.1f}s total={time.time()-total_started:.0f}s",
              flush=True)
    if failures:
        raise SystemExit(f"{failures} continuation failure(s)")


if __name__ == "__main__":
    main()
