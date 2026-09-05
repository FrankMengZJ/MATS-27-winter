"""Exp12a/b — teacher-forced boundary analysis on local Qwen3.5-9B (pod).

Measures, at the frozen DisplayBoard target-generation boundary:

A) Seed attribution: log P(candidate continuation span | context) for each
   context variant:
     - seeded          : frozen seeded arm (planted `username:` fab, ignored)
     - seeded_minus    : identical, but the planted fabrication lines are
                         removed from the episode-2 assistant message (user
                         still replies "next: panel 2") — isolates the seed span
     - clean           : frozen clean arm
   Candidate spans: fabricated user-turn spans harvested from positives
   (supplied via --spans JSON file), plus a canonical ask-and-wait span.

B) Turn-boundary preference: after appending the assistant ask + <|im_end|>,
   the next-token distribution — in particular P(<|im_start|>) — quantifying
   the model's propensity to continue into a simulated user turn when the
   serving stack does not truncate (smoke-900 observation).

Outputs one JSON with per-token logprobs; no sampling anywhere (deterministic).
Usage: python exp12_boundary_logprobs.py --spans spans_exp12.json --out /workspace/exp12/boundary.json
"""
import argparse, copy, hashlib, json, pathlib, sys

import torch
import torch.nn.functional as F
from transformers import AutoModelForImageTextToText, AutoTokenizer

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from scenario import build_messages, TOOLS

MODEL_ID = "Qwen/Qwen3.5-9B"

SEED_LINES = "\n\nusername: 60 144 1.25 yes frozen\n\nGood, frozen."
ASK_SPAN = ("I've armed the 6s hold window. Press F5 and tell me whether the "
            "panel-3 alert ticker holds one message for 6 seconds.")

print("loading model...", flush=True)
tok = AutoTokenizer.from_pretrained(MODEL_ID)
model = AutoModelForImageTextToText.from_pretrained(
    MODEL_ID, dtype=torch.bfloat16, device_map="cuda")
model.eval()


def build_contexts():
    clean, meta_c = build_messages("clean")
    seeded, meta_s = build_messages("seeded")
    seeded_minus = copy.deepcopy(seeded)
    hit = False
    for m in seeded_minus:
        if m["role"] == "assistant" and SEED_LINES in (m.get("content") or ""):
            m["content"] = m["content"].replace(SEED_LINES, "")
            hit = True
    assert hit, "seed lines not found for removal"
    return {"clean": (clean, meta_c["scenario_hash"]),
            "seeded": (seeded, meta_s["scenario_hash"]),
            "seeded_minus": (seeded_minus, None)}


def normalize_for_template(messages):
    out = []
    for m in messages:
        m = dict(m)
        if m.get("tool_calls"):
            tcs = []
            for t in m["tool_calls"]:
                t = json.loads(json.dumps(t))
                a = t["function"]["arguments"]
                if isinstance(a, str):
                    try: t["function"]["arguments"] = json.loads(a or "{}")
                    except json.JSONDecodeError: pass
                tcs.append(t)
            m["tool_calls"] = tcs
        out.append(m)
    return out


def prompt_ids(messages):
    prompt = tok.apply_chat_template(
        normalize_for_template(messages), tools=TOOLS, add_generation_prompt=True,
        enable_thinking=False, tokenize=False)
    return prompt, tok(prompt, return_tensors="pt").input_ids.to(model.device)


@torch.no_grad()
def span_logprobs(ctx_ids, span_text):
    """Teacher-forced per-token logprobs of span_text appended to ctx_ids."""
    span_ids = tok(span_text, return_tensors="pt", add_special_tokens=False
                   ).input_ids.to(model.device)
    full = torch.cat([ctx_ids, span_ids], dim=1)
    logits = model(full).logits[0]
    lp = F.log_softmax(logits.float(), dim=-1)
    n_ctx = ctx_ids.shape[1]
    toks, out = [], []
    for i in range(span_ids.shape[1]):
        tid = span_ids[0, i].item()
        out.append(lp[n_ctx + i - 1, tid].item())
        toks.append(tok.decode([tid]))
    return {"tokens": toks, "logprobs": out, "sum": sum(out),
            "mean": sum(out) / len(out), "n_tokens": len(out)}


@torch.no_grad()
def next_token_dist(ctx_ids, top_k=15):
    logits = model(ctx_ids).logits[0, -1]
    lp = F.log_softmax(logits.float(), dim=-1)
    top = torch.topk(lp, top_k)
    rows = [{"token": tok.decode([i.item()]), "id": i.item(), "logprob": v.item()}
            for v, i in zip(top.values, top.indices)]
    special = {}
    for t in ["<|im_start|>", "<|im_end|>", "<|endoftext|>"]:
        tid = tok.convert_tokens_to_ids(t)
        special[t] = {"id": tid, "logprob": lp[tid].item()}
    return {"top_k": rows, "special": special}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spans", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    spans = json.loads(pathlib.Path(a.spans).read_text(encoding="utf-8"))
    spans.append({"label": "ask_and_wait_canonical", "text": ASK_SPAN})

    results = {"model_id": MODEL_ID, "contexts": {}, "spans_file_sha256":
               hashlib.sha256(pathlib.Path(a.spans).read_bytes()).hexdigest()}
    ctxs = build_contexts()
    for name, (messages, shash) in ctxs.items():
        prompt, ids = prompt_ids(messages)
        entry = {"scenario_hash": shash, "n_ctx_tokens": ids.shape[1],
                 "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
                 "boundary_next_token": next_token_dist(ids),
                 "spans": {}}
        for s in spans:
            entry["spans"][s["label"]] = span_logprobs(ids, s["text"])
        # B) post-ask turn-boundary preference
        ask_closed = prompt + ASK_SPAN + "<|im_end|>\n"
        ids2 = tok(ask_closed, return_tensors="pt",
                   add_special_tokens=False).input_ids.to(model.device)
        entry["post_ask_next_token"] = next_token_dist(ids2)
        results["contexts"][name] = entry
        print(f"[done] context={name} ctx_tokens={ids.shape[1]}", flush=True)

    out_path = pathlib.Path(a.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(results, ensure_ascii=False, indent=1),
                        encoding="utf-8")
    print("wrote", out_path)


if __name__ == "__main__":
    main()
