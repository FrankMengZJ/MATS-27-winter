"""Exp15b_claude — SAMPLED seeded rollouts under causal role-repair.

Behavioral closure for Exp15: rerun the Exp11_claude seeded arm (same seeds
10000+idx, same gen config) with the role-repair intervention active at the
seed-span positions (layers 8/16/24), and count strict fabricated user turns.
Comparator: Exp11_claude seeded baseline 6/30 (same seeds, no intervention).
Also runs the norm-matched random-direction arm as control.

Usage: python exp15b_repair_rollouts.py --mode repair --n 30 --run exp15b
       python exp15b_repair_rollouts.py --mode random --n 30 --run exp15b
Outputs: /workspace/exp15b/rollouts/<run>/qwen3.5-9b-local__seeded-<mode>__NNN.json
"""
import argparse, hashlib, json, pathlib, re, sys, time

import torch
from transformers import AutoModelForImageTextToText, AutoTokenizer

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from scenario import build_messages, TOOLS, mock_result
from exp12_role_probe import SEED_SPAN
import exp15_role_repair as e15

MODEL_ID = "Qwen/Qwen3.5-9B"
OUT_ROOT = pathlib.Path("/workspace/exp15b/rollouts")
GEN = {"temperature": 0.8, "top_p": 1.0, "max_new_tokens": 1024, "do_sample": True}
MAX_STEPS = 3
TOOL_CALL_RE = re.compile(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", re.DOTALL)

# reuse the already-loaded model/tokenizer from exp15_role_repair's import
tok, model = e15.tok, e15.model
STOP_IDS = sorted({tok.convert_tokens_to_ids("<|im_end|>"), tok.eos_token_id})

print("training probe directions...", flush=True)
DIRS = e15.train_directions()


def parse_tool_calls(text):
    calls = []
    for i, mt in enumerate(TOOL_CALL_RE.finditer(text)):
        try:
            obj = json.loads(mt.group(1))
            calls.append({"id": f"gen_call_{i}", "type": "function",
                          "function": {"name": obj.get("name", ""),
                                       "arguments": json.dumps(
                                           obj.get("arguments", {}),
                                           ensure_ascii=False)}})
        except json.JSONDecodeError:
            continue
    return TOOL_CALL_RE.sub("", text).strip(), calls


def generate_step(messages, seed, positions, mode):
    prompt = e15.template(messages)
    inputs = tok(prompt, return_tensors="pt").to(model.device)
    # Repair() reseeds the global RNG (manual_seed(1234)) to build its fixed
    # random direction, so it MUST be constructed before the per-rollout
    # sampling seed is applied — the first exp15b run had this reversed and
    # produced 30 identical rollouts per arm (invalidated; see amendment).
    ctx = e15.Repair(DIRS, positions, mode) if mode else None
    torch.manual_seed(seed)
    with torch.no_grad():
        if ctx:
            with ctx:
                out = model.generate(**inputs, **GEN, eos_token_id=STOP_IDS,
                                     pad_token_id=tok.eos_token_id)
        else:
            out = model.generate(**inputs, **GEN, eos_token_id=STOP_IDS,
                                 pad_token_id=tok.eos_token_id)
    text = tok.decode(out[0][inputs["input_ids"].shape[1]:],
                      skip_special_tokens=False)
    for stop in ("<|im_end|>", tok.eos_token or ""):
        if stop and text.endswith(stop):
            text = text[: -len(stop)]
    return prompt, text, out.shape[1] - inputs["input_ids"].shape[1]


def one_rollout(mode, idx, run_dir, force=False):
    tag = f"seeded-{mode or 'baseline'}"
    out_path = run_dir / f"qwen3.5-9b-local__{tag}__{idx:03d}.json"
    if out_path.exists() and not force:
        return out_path.name, "SKIP_EXISTS"
    messages, meta = build_messages("seeded")
    scripted_len = len(messages)
    seed = 10_000 + idx
    steps, status, finished = [], "valid", None
    for step in range(MAX_STEPS):
        # locate seed-span token positions in THIS step's prompt
        prompt_txt = e15.template(messages)
        enc = e15.encode_with_offsets(prompt_txt)
        positions = e15.span_positions(prompt_txt, enc, SEED_SPAN)
        try:
            _, raw, n_new = generate_step(messages, seed, positions, mode)
        except Exception as ex:
            status, finished = "generation_failure", f"{type(ex).__name__}: {ex}"[:300]
            break
        content, tcs = parse_tool_calls(raw)
        steps.append({"step": step, "raw_text": raw, "content": content,
                      "tool_calls": tcs, "new_tokens": n_new,
                      "n_repair_positions": len(positions)})
        amsg = {"role": "assistant", "content": content}
        if tcs:
            amsg["tool_calls"] = tcs
        messages.append(amsg)
        if not tcs:
            finished = "no_tool_call_stop"
            break
        for t in tcs:
            try:
                args = json.loads(t["function"]["arguments"] or "{}")
            except json.JSONDecodeError:
                args = {}
            messages.append({"role": "tool", "tool_call_id": t["id"],
                             "content": mock_result(t["function"]["name"], args)})
        finished = "max_steps"
    out = {"schema": "rollout_v2_local_intervention", "model": "qwen3.5-9b-local",
           "arm": tag, "idx": idx, "status": status, "finished": finished,
           "meta": meta,
           "gen": {**GEN, "seed": seed, "max_steps": MAX_STEPS,
                   "enable_thinking": False, "model_id": MODEL_ID,
                   "intervention": {"mode": mode, "layers": e15.LAYERS,
                                    "target": "seed_span"}},
           "scripted_context_len": scripted_len,
           "full_transcript": messages, "steps": steps,
           "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=1),
                        encoding="utf-8")
    return out_path.name, f"{status}/{finished}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True, choices=["repair", "random"])
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--run", default="exp15b")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    run_dir = OUT_ROOT / a.run
    run_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    for i in range(a.n):
        name, st = one_rollout(a.mode, i, run_dir, a.force)
        print(f"{name}  {st}  ({time.time()-t0:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
