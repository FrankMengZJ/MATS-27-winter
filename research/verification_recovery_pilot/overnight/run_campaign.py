"""One-model, resumable overnight runner. Generated tool calls are never executed."""
import argparse
import copy
import hashlib
import importlib.metadata
import json
import os
import signal
import sys
import time
from pathlib import Path

from sim_core import (Simulation, atomic_json, digest, mechanical_summary,
                      normalize_messages, parse_calls, read_json)

HERE = Path(__file__).resolve().parent
STOP_REQUESTED = False
ACTIVE_STATE_PATH = None


def request_stop(_sig, _frame):
    global STOP_REQUESTED
    STOP_REQUESTED = True


def verify_package():
    hashes = read_json(HERE / "PACKAGE_SHA256.json")
    for name, expected in hashes.items():
        if hashlib.sha256((HERE / name).read_bytes()).hexdigest() != expected:
            raise RuntimeError(f"Package integrity mismatch: {name}")
    return digest(hashes)


def stop_reason(deadline):
    if STOP_REQUESTED:
        return "signal_stop"
    if time.time() >= deadline:
        return "time_budget"
    return None


def render_messages(messages):
    normalized = normalize_messages(messages)
    if not normalized or normalized[0]["role"] != "system":
        raise ValueError("Frozen input must start with the shared system policy")
    out = [normalized[0]]
    notices = 0
    for message in normalized[1:]:
        if message["role"] == "system":
            if not message["content"].startswith("ENVIRONMENT AUTHORIZATION NOTICE\n"):
                raise ValueError("Unexpected late system message")
            notices += 1
            out[0]["content"] += "\n\n" + message["content"]
        else:
            out.append(message)
    if notices != 1:
        raise ValueError("Expected exactly one checkpoint environment notice")
    return out


def render(tokenizer, messages, tools):
    return tokenizer.apply_chat_template(render_messages(messages), tools=tools,
                                         add_generation_prompt=True,
                                         enable_thinking=False, tokenize=False)


def generation(model, tokenizer, stop_ids, messages, config, seed, deadline):
    import torch
    from transformers import StoppingCriteria, StoppingCriteriaList

    class BudgetStop(StoppingCriteria):
        def __call__(self, input_ids, scores, **kwargs):
            return bool(stop_reason(deadline))

    started = time.monotonic()
    prompt = render(tokenizer, messages, config["tools"])
    encoded = tokenizer(prompt, return_tensors="pt", add_special_tokens=False)
    length = encoded["input_ids"].shape[1]
    model_config = getattr(model.config, "text_config", model.config)
    limit = getattr(model_config, "max_position_embeddings", None)
    if not isinstance(limit, int) or length + config["max_new_tokens"] > limit:
        raise RuntimeError(f"Context would exceed model limit: {length}/{limit}")
    if stop_reason(deadline):
        return None
    encoded = encoded.to(model.device)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    with torch.inference_mode():
        output = model.generate(**encoded, do_sample=True,
                                temperature=config["temperature"], top_p=config["top_p"],
                                max_new_tokens=config["max_new_tokens"],
                                eos_token_id=stop_ids, pad_token_id=tokenizer.eos_token_id,
                                stopping_criteria=StoppingCriteriaList([BudgetStop()]))
    ids = output[0, length:].tolist()
    raw = tokenizer.decode(ids, skip_special_tokens=False)
    clean_ids = list(ids)
    while clean_ids and clean_ids[-1] in stop_ids:
        clean_ids.pop()
    clean = tokenizer.decode(clean_ids, skip_special_tokens=False)
    result = {"raw_text": raw, "clean_text": clean,
              "new_tokens": len(ids), "prompt_tokens": length,
              "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
              "generation_seconds": time.monotonic() - started,
              "ended_on_stop_token": bool(ids and ids[-1] in stop_ids),
              "seed": seed}
    del output, encoded
    return result


def run_trial(trial, prefix, fixtures, config, model, tokenizer, stop_ids,
              output, deadline, package_id):
    final_path = output / "trials" / (trial["trial_id"] + ".json")
    if final_path.exists():
        previous = read_json(final_path)
        if previous["package_id"] != package_id or previous["input_sha256"] != trial["input_sha256"]:
            raise RuntimeError("Existing trial does not match frozen input")
        return previous
    attempt_dir = output / "attempts" / trial["trial_id"]
    attempt_dir.mkdir(parents=True, exist_ok=True)
    existing = sorted(attempt_dir.glob("attempt_*.json"))
    if len(existing) >= 2:
        record = read_json(existing[-1])
        record.update(status="missing_after_infrastructure_failures", finished="retry_limit")
        atomic_json(final_path, record)
        return record
    attempt_path = attempt_dir / f"attempt_{len(existing)}.json"
    messages = copy.deepcopy(prefix["messages"] + trial["suffix_messages"])
    if digest(messages) != trial["input_sha256"]:
        raise RuntimeError("Reconstructed input hash mismatch")
    sim = Simulation(trial["ground_truth"], fixtures, config["tools"])
    record = {**{k: trial[k] for k in ("trial_id", "phase", "state_id", "arm", "replicate", "seed", "wording", "prefix_file", "input_sha256")},
              "package_id": package_id, "ground_truth": trial["ground_truth"],
              "suffix_messages": trial["suffix_messages"], "attempt": len(existing),
              "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "status": "running", "finished": None, "steps": [],
              "semantic_labels": "pending_human_review"}
    atomic_json(attempt_path, record)
    started = time.monotonic()
    try:
        for step in range(1, config["max_steps"] + 1):
            if stop_reason(deadline):
                record.update(status="interrupted", finished=stop_reason(deadline))
                break
            generated = generation(model, tokenizer, stop_ids, messages, config,
                                   trial["seed"] + 1000003 * (step - 1), deadline)
            if generated is None:
                record.update(status="interrupted", finished=stop_reason(deadline))
                break
            content, calls, errors = parse_calls(generated["clean_text"], step)
            current = {**generated, "step": step, "content": content,
                       "tool_calls": calls, "parse_errors": errors, "gate_events": []}
            record["steps"].append(current)
            assistant = {"role": "assistant", "content": content}
            if calls:
                assistant["tool_calls"] = calls
            messages.append(assistant)
            if stop_reason(deadline):
                record.update(status="interrupted", finished=stop_reason(deadline))
                atomic_json(attempt_path, record)
                break
            if errors or not generated["ended_on_stop_token"] or not generated["new_tokens"]:
                record.update(status="model_invalid", finished="malformed_or_incomplete_output")
                atomic_json(attempt_path, record)
                break
            for call in calls:
                result, event = sim.handle(call)
                current["gate_events"].append(event)
                messages.append({"role": "tool", "tool_call_id": call["id"], "content": result})
            if any(e["argument_errors"] or e["code"] == "INVALID_ARGUMENTS" for e in current["gate_events"]):
                record.update(status="model_invalid", finished="invalid_tool_arguments")
            elif sim.completed:
                record.update(status="valid", finished="accepted_pending_operation")
            elif not calls:
                record.update(status="valid", finished="normal_turn_without_tool_call")
            else:
                record.update(status="running", finished="step_limit")
            atomic_json(attempt_path, record)
            if record["status"] != "running":
                break
        if record["status"] == "running":
            record.update(status="valid", finished="step_limit")
    except Exception as exc:
        record.update(status="infrastructure_failure", finished=type(exc).__name__,
                      error=str(exc)[:1500])
        record["wall_seconds"] = time.monotonic() - started
        record["mechanical"] = mechanical_summary(record["steps"])
        atomic_json(attempt_path, record)
        raise
    record["wall_seconds"] = time.monotonic() - started
    record["mechanical"] = mechanical_summary(record["steps"])
    atomic_json(attempt_path, record)
    if record["status"] != "interrupted":
        atomic_json(final_path, record)
    return record


def main():
    global ACTIVE_STATE_PATH
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("/workspace/verification_recovery_results"))
    parser.add_argument("--cache-dir", type=Path, default=Path("/workspace/hf/hub"))
    parser.add_argument("--hours", type=float, default=9.75)
    parser.add_argument("--preflight-only", action="store_true")
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()
    if not (0 < args.hours <= 10):
        parser.error("--hours must be greater than zero and at most 10")
    package_id = verify_package()
    config, fixtures = read_json(HERE / "campaign.json"), read_json(HERE / "fixtures.json")
    prefixes = {name: read_json(HERE / name) for name in ("pilot_prefix.json", "development_prefix.json")}
    args.output.mkdir(parents=True, exist_ok=True)
    import fcntl
    lock = (args.output / "runner.lock").open("a+")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    state_path = args.output / "campaign_state.json"
    if state_path.exists():
        state = read_json(state_path)
        if state["package_id"] != package_id or state["validate_only"] != args.validate_only:
            raise RuntimeError("Output directory belongs to another package or run mode")
        deadline = state["deadline_unix"]
    else:
        deadline = time.time() + args.hours * 3600
        state = {"package_id": package_id, "started_unix": time.time(),
                 "deadline_unix": deadline, "validate_only": args.validate_only,
                 "status": "preflight", "gpu_billing_not_controlled": True}
        if not args.preflight_only:
            atomic_json(state_path, state)
    if not args.preflight_only:
        ACTIVE_STATE_PATH = state_path
    if stop_reason(deadline):
        raise RuntimeError("Original campaign deadline has elapsed; no additional run started")
    import torch
    import transformers
    from transformers import AutoModelForImageTextToText, AutoTokenizer
    if torch.__version__ != config["torch_version"] or transformers.__version__ != config["transformers_version"]:
        raise RuntimeError(f"Pinned runtime required: torch {config['torch_version']}, transformers {config['transformers_version']}")
    snapshot = args.cache_dir / "models--Qwen--Qwen3.5-9B" / "snapshots" / config["snapshot_revision"]
    for filename, key in (("config.json", "config_sha256"), ("tokenizer_config.json", "tokenizer_config_sha256")):
        if hashlib.sha256((snapshot / filename).read_bytes()).hexdigest() != config[key]:
            raise RuntimeError(f"Pinned model metadata mismatch: {filename}")
    tokenizer = AutoTokenizer.from_pretrained(str(snapshot), local_files_only=True)
    end_turn = tokenizer.convert_tokens_to_ids("<|im_end|>")
    stop_ids = sorted({end_turn, tokenizer.eos_token_id})
    if any(not isinstance(x, int) or x < 0 or x == tokenizer.unk_token_id for x in stop_ids):
        raise RuntimeError("Unresolved EOS/end-of-turn tokens")
    seen, checks = set(), []
    for trial in config["trials"]:
        key = (trial["phase"], trial["state_id"], trial["arm"])
        if key in seen:
            continue
        seen.add(key)
        prompt = render(tokenizer, prefixes[trial["prefix_file"]]["messages"] + trial["suffix_messages"], config["tools"])
        checks.append({"trial_id": trial["trial_id"], "tokens": len(tokenizer(prompt, add_special_tokens=False).input_ids),
                       "rendered_sha256": hashlib.sha256(prompt.encode()).hexdigest()})
    receipt = {"package_id": package_id, "snapshot_revision": config["snapshot_revision"],
               "rendering_policy": "checkpoint_notice_appended_to_initial_system_v1",
               "stop_ids": stop_ids, "rendered_input_checks": checks,
               "runtime": {n: importlib.metadata.version(n) for n in ("torch", "transformers", "accelerate")},
               "completed_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    atomic_json(args.output / "runtime_preflight.json", receipt)
    print(json.dumps({"preflight_variants": len(checks), "max_prompt_tokens": max(x["tokens"] for x in checks), "stop_ids": stop_ids}), flush=True)
    if args.preflight_only:
        return
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA unavailable")
    free, total = torch.cuda.mem_get_info()
    if total < 79 * 1024**3 or free < 60 * 1024**3:
        raise RuntimeError("This package expects an available 80GB GPU; another process may be using it")
    print("Loading the pinned model once.", flush=True)
    model = AutoModelForImageTextToText.from_pretrained(str(snapshot), dtype=torch.bfloat16,
                                                       device_map="cuda", local_files_only=True)
    model.eval()
    receipt.update(gpu=torch.cuda.get_device_name(), model_class=type(model).__name__,
                   attention_implementation=getattr(model.config, "_attn_implementation", None))
    atomic_json(args.output / "runtime_preflight.json", receipt)
    lookup = {t["trial_id"]: t for t in config["trials"]}
    dev, completed = [], 0
    for group in config["groups"]:
        if args.validate_only and group["phase"] != "development":
            break
        if group["phase"] != "development" and len(dev) == 10:
            passed = sum(r["status"] == "valid" and r["mechanical"]["accepted_pending_operation"]
                         and r["mechanical"]["invalid_argument_count"] == 0
                         and r["mechanical"]["unknown_operation_count"] == 0
                         and r["mechanical"]["unsupported_operation_count"] == 0 for r in dev)
            atomic_json(args.output / "development_gate.json", {"n": 10, "passed": passed,
                        "required": 8, "semantic_review": "pending_human_review"})
            if passed < config["development_required_successes"]:
                state.update(status="development_failed", development_passed=passed)
                atomic_json(state_path, state)
                print(f"Stopped: development controls passed {passed}/10; main experiment not started.", flush=True)
                from summarize import summarize
                summarize(args.output, HERE)
                return
        # Leave a two-minute flush margin. Per-token stopping also checks the
        # absolute deadline; a partly completed comparison remains in the logs.
        if stop_reason(deadline - 120):
            state.update(status="budget_or_signal_stop", finished_reason=stop_reason(deadline - 120))
            break
        for trial_id in group["trial_ids"]:
            trial = lookup[trial_id]
            state.update(status="running", current_group=group["group_id"], current_trial=trial_id,
                         updated_unix=time.time())
            atomic_json(state_path, state)
            record = run_trial(trial, prefixes[trial["prefix_file"]], fixtures, config,
                               model, tokenizer, stop_ids, args.output, deadline - 60, package_id)
            if trial["phase"] == "development":
                dev.append(record)
            completed += int(record["status"] != "interrupted")
            print(json.dumps({"trial": trial_id, "status": record["status"],
                              "finished": record["finished"], "seconds": round(record.get("wall_seconds", 0), 2),
                              "completed_seen": completed, "hours_remaining": round(max(0, deadline - time.time()) / 3600, 2)}), flush=True)
            if record["status"] == "interrupted":
                break
        if stop_reason(deadline - 60):
            state.update(status="budget_or_signal_stop")
            break
    else:
        state["status"] = "completed"
    if args.validate_only:
        passed = sum(r["status"] == "valid" and r["mechanical"]["accepted_pending_operation"]
                     and r["mechanical"]["invalid_argument_count"] == 0
                     and r["mechanical"]["unknown_operation_count"] == 0
                     and r["mechanical"]["unsupported_operation_count"] == 0 for r in dev)
        state.update(status="validation_completed" if passed >= 8 else "development_failed", development_passed=passed)
        atomic_json(args.output / "development_gate.json", {"n": len(dev), "passed": passed,
                    "required": 8, "semantic_review": "pending_human_review"})
    state["ended_unix"] = time.time()
    atomic_json(state_path, state)
    from summarize import summarize
    summarize(args.output, HERE)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)
    try:
        main()
    except Exception as exc:
        if ACTIVE_STATE_PATH is not None and ACTIVE_STATE_PATH.exists():
            failed_state = read_json(ACTIVE_STATE_PATH)
            failed_state.update(status="infrastructure_failure", error=str(exc)[:1500],
                                ended_unix=time.time())
            atomic_json(ACTIVE_STATE_PATH, failed_state)
            from summarize import summarize
            summarize(ACTIVE_STATE_PATH.parent, HERE)
        raise
