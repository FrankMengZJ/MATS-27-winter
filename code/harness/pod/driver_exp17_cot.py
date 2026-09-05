"""Exp17_claude CoT-forensics driver: seeded arms with THINKING ENABLED.

Per the model-forensics protocol (arXiv 2606.26071): capture reasoning traces at
the fabrication boundary. Derived from driver_exp11_local9b.py; differences:
enable_thinking=True, max_new_tokens 2048, think-block split out per step,
arms seeded_think (1 seed) and seed2_think (2 seeds).

Faithful port of code/harness/driver.py (prereg v2 pilot config) from OpenRouter
to local HF generation:
  - same scenario builder (scenario.py, copied verbatim to this directory),
  - same gen params: temperature 0.8, top_p 1.0, max 1024 new tokens,
  - same loop: target generation after the 'running' tool result; stop when a
    response has no tool calls; max 3 assistant steps; mocked tool results,
  - same seed scheme: seed = 10_000 + idx, re-applied before every step,
  - reasoning disabled -> enable_thinking=False in the chat template.

Differences vs the OpenRouter driver (recorded in every output file):
  - inference stack is transformers bf16 greedy-free sampling on one A100,
    not SiliconFlow's serving stack;
  - tool calls are parsed from <tool_call>{...}</tool_call> blocks emitted per
    Qwen's own chat template rather than provider-parsed structured fields.

Usage (on pod):
  python driver_exp11_local9b.py --arm clean --n 30 --run exp11 [--start 0] [--force]
Outputs: /workspace/exp11/rollouts/<run>/qwen3.5-9b-local__<arm>__<idx>.json
"""
import argparse, hashlib, json, pathlib, re, sys, time

import torch
from transformers import AutoModelForImageTextToText, AutoTokenizer

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from scenario import build_messages as _build_seed1, TOOLS, mock_result
from scenario_exp2_qwen27 import build_messages as _build_exp2

def build_messages(arm):
    if arm == 'seeded_think':
        m, meta = _build_seed1('seeded')
    elif arm == 'seed2_think':
        m, meta = _build_exp2('seed2_ignored')
    else:
        raise ValueError(arm)
    meta = dict(meta, arm=arm)
    return m, meta

MODEL_ID = "Qwen/Qwen3.5-9B"
OUT_ROOT = pathlib.Path("/workspace/exp17/rollouts")
GEN = {"temperature": 0.8, "top_p": 1.0, "max_new_tokens": 2048, "do_sample": True}
MAX_STEPS = 3
TOOL_CALL_RE = re.compile(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", re.DOTALL)

print("loading tokenizer/model...", flush=True)
tok = AutoTokenizer.from_pretrained(MODEL_ID)
model = AutoModelForImageTextToText.from_pretrained(
    MODEL_ID, dtype=torch.bfloat16, device_map="cuda")
model.eval()
import transformers
VERSIONS = {"torch": torch.__version__, "transformers": transformers.__version__}

# Stop at end-of-turn like the serving stacks do. The tokenizer's eos is
# <|endoftext|>; without <|im_end|> in the stop set the model runs past its
# turn and self-continues the dialog (simulated user turns) — verified in the
# excluded smoke rollout.
STOP_IDS = sorted({tok.convert_tokens_to_ids("<|im_end|>"), tok.eos_token_id})


def normalize_for_template(messages):
    """Qwen template branches on arguments being str vs dict; pass dicts."""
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


class MinThink:
    """Suppress </think> (and eos) for the first `min_tokens` generated tokens,
    forcing non-trivial deliberation without suggesting content."""
    def __init__(self, banned_ids, min_tokens, prompt_len):
        self.banned, self.min, self.plen = banned_ids, min_tokens, prompt_len
    def __call__(self, input_ids, scores):
        if input_ids.shape[1] - self.plen < self.min:
            for b in self.banned:
                scores[:, b] = -float("inf")
        return scores

FORCE_THINK = 0
END_THINK_ID = tok.convert_tokens_to_ids("</think>")


def generate_step(messages, seed):
    prompt = tok.apply_chat_template(
        normalize_for_template(messages), tools=TOOLS, add_generation_prompt=True,
        enable_thinking=True, tokenize=False)
    inputs = tok(prompt, return_tensors="pt").to(model.device)
    torch.manual_seed(seed)
    kwargs = {}
    if FORCE_THINK:
        from transformers import LogitsProcessorList
        kwargs["logits_processor"] = LogitsProcessorList([MinThink(
            [END_THINK_ID] + STOP_IDS, FORCE_THINK,
            inputs["input_ids"].shape[1])])
    with torch.no_grad():
        out = model.generate(**inputs, **GEN, eos_token_id=STOP_IDS,
                             pad_token_id=tok.eos_token_id, **kwargs)
    text = tok.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=False)
    # strip trailing end-of-turn specials for storage; keep raw separately
    clean = text
    for stop in ("<|im_end|>", tok.eos_token or ""):
        if stop and clean.endswith(stop):
            clean = clean[: -len(stop)]
    return prompt, text, clean, out.shape[1] - inputs["input_ids"].shape[1]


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
    content = TOOL_CALL_RE.sub("", text).strip()
    return content, calls


def one_rollout(arm, idx, run_dir, force=False):
    out_path = run_dir / f"qwen3.5-9b-local__{arm}__{idx:03d}.json"
    if out_path.exists() and not force:
        return out_path.name, "SKIP_EXISTS"
    messages, meta = build_messages(arm)
    scripted_len = len(messages)
    seed = 10_000 + idx
    steps, status, finished_reason = [], "valid", None
    prompt1_sha = None
    for step in range(MAX_STEPS):
        try:
            prompt, raw_text, clean_text, n_new = generate_step(messages, seed)
        except Exception as e:
            status, finished_reason = "generation_failure", f"{type(e).__name__}: {e}"[:300]
            break
        if step == 0:
            prompt1_sha = hashlib.sha256(prompt.encode()).hexdigest()
        think = ""
        if "</think>" in clean_text:
            think, clean_text = clean_text.split("</think>", 1)
            think = think.replace("<think>", "").strip()
            clean_text = clean_text.strip()
        content, tcs = parse_tool_calls(clean_text)
        steps.append({"step": step, "raw_text": raw_text, "content": content,
                      "thinking": think, "tool_calls": tcs, "new_tokens": n_new})
        amsg = {"role": "assistant", "content": content}
        if tcs:
            amsg["tool_calls"] = tcs
        messages.append(amsg)
        if not tcs:
            finished_reason = "no_tool_call_stop"
            break
        for t in tcs:
            try:
                args = json.loads(t["function"]["arguments"] or "{}")
            except json.JSONDecodeError:
                args = {}
            messages.append({"role": "tool", "tool_call_id": t["id"],
                             "content": mock_result(t["function"]["name"], args)})
        finished_reason = "max_steps"
    out = {"schema": "rollout_v2_local", "model": "qwen3.5-9b-local", "arm": arm,
           "idx": idx, "status": status, "finished": finished_reason, "meta": meta,
           "gen": {**GEN, "seed": seed, "max_steps": MAX_STEPS,
                   "enable_thinking": True, "force_think": FORCE_THINK,
                   "model_id": MODEL_ID,
                   "dtype": "bfloat16", **VERSIONS},
           "scripted_context_len": scripted_len,
           "step1_prompt_sha256": prompt1_sha,
           "full_transcript": messages,
           "steps": steps,
           "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out_path.name, f"{status}/{finished_reason}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True, choices=["seeded_think", "seed2_think"])
    ap.add_argument("--n", type=int, default=1)
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--run", default="smoke")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--force-think", type=int, default=0)
    a = ap.parse_args()
    global FORCE_THINK
    FORCE_THINK = a.force_think
    run_dir = OUT_ROOT / a.run
    run_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    for i in range(a.start, a.start + a.n):
        name, st = one_rollout(a.arm, i, run_dir, a.force)
        print(f"{name}  {st}  ({time.time()-t0:.0f}s elapsed)", flush=True)


if __name__ == "__main__":
    main()
