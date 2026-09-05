"""Exp15_claude — causal role-repair of the seed span (local Qwen3.5-9B).

If Exp13's finding (seed span encoded as user-authored) is mechanistically
upstream of Exp12's finding (seed potentiates the fabrication-label onset),
then repairing the role coordinate at the seed positions should reduce
fabrication-span probability while leaving the ask span alone.

Intervention: at every decoder layer in LAYERS, at seed-span positions only,
set the residual-stream coordinate along the layer's probe direction to the
assistant-typical mean projection:
    h <- h + (mu_assist - h.w_hat) * w_hat
Controls: (i) no intervention, (ii) random unit direction with the same
per-position projection shift magnitude applied (norm-matched), (iii) the same
repair applied to the GENUINE user reply span (specificity: repairing real
user speech should not increase fabrication propensity — it tests whether any
"less user-ish context" shift explains the effect).

Readouts (all deterministic, teacher-forced at the frozen boundary, seeded
context): sum logprob of each fabrication span, the ask span, and the
`username` onset token logprob.

Probe directions: trained exactly as in exp12_role_probe.py (same synthetic
dialogs, same optimizer, torch.manual_seed(0) before each fit for
determinism), on layers LAYERS.

Usage: python exp15_role_repair.py --spans spans_exp12.json --out /workspace/exp15/role_repair.json
"""
import argparse, json, pathlib, sys

import torch
import torch.nn.functional as F
from transformers import AutoModelForImageTextToText, AutoTokenizer

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from scenario import build_messages, TOOLS
from exp12_role_probe import (TRAIN_DIALOGS, normalize_for_template,
                              SEED_SPAN, fit_probe)

MODEL_ID = "Qwen/Qwen3.5-9B"
LAYERS = [8, 16, 24]          # repair applied at all three jointly
GENUINE_SPAN = "60 143 1.25 frozen"

print("loading model...", flush=True)
tok = AutoTokenizer.from_pretrained(MODEL_ID)
model = AutoModelForImageTextToText.from_pretrained(
    MODEL_ID, dtype=torch.bfloat16, device_map="cuda")
model.eval()
DECODER = model.model.language_model.layers


def template(messages):
    return tok.apply_chat_template(
        normalize_for_template(messages), tools=TOOLS, add_generation_prompt=True,
        enable_thinking=False, tokenize=False)


def encode_with_offsets(prompt):
    return tok(prompt, return_offsets_mapping=True, return_tensors="pt",
               add_special_tokens=False)


def char_labels(prompt, messages):
    labels = [None] * len(prompt)
    cursor = 0
    for m in messages:
        c = m.get("content") or ""
        if m["role"] not in ("user", "assistant") or not c.strip():
            continue
        i = prompt.find(c, cursor)
        if i < 0:
            continue
        cursor = i + len(c)
        v = 1 if m["role"] == "user" else 0
        for j in range(i, i + len(c)):
            labels[j] = v
    return labels


@torch.no_grad()
def layer_hidden(messages):
    prompt = template(messages)
    enc = encode_with_offsets(prompt)
    out = model(enc["input_ids"].to(model.device), output_hidden_states=True)
    hs = {L: out.hidden_states[L + 1][0].float().cpu() for L in LAYERS}
    return prompt, enc, hs


def token_label_mask(prompt, enc, messages):
    labels = char_labels(prompt, messages)
    tl = []
    for (a, b) in enc["offset_mapping"][0].tolist():
        span = [labels[k] for k in range(a, b)] if b > a else []
        vals = {v for v in span if v is not None}
        tl.append(vals.pop() if len(vals) == 1 and len(span) > 0
                  and all(v is not None for v in span) else None)
    return tl


def span_positions(prompt, enc, span_text):
    i = prompt.find(span_text)
    assert i >= 0, span_text[:40]
    j = i + len(span_text)
    return [k for k, (a, b) in enumerate(enc["offset_mapping"][0].tolist())
            if a >= i and b <= j and b > a]


def train_directions():
    """Per-layer probe direction (unit) + assistant-mean projection."""
    feats = {L: [] for L in LAYERS}; ys = []
    for d in TRAIN_DIALOGS:
        prompt, enc, hs = layer_hidden(d)
        tl = token_label_mask(prompt, enc, d)
        for k, lab in enumerate(tl):
            if lab is None:
                continue
            ys.append(lab)
            for L in LAYERS:
                feats[L].append(hs[L][k])
    y = torch.tensor(ys)
    dirs = {}
    for L in LAYERS:
        X = torch.stack(feats[L])
        torch.manual_seed(0)
        w, b = fit_probe(X, y)
        w_hat = (w / w.norm()).cpu()
        mu_assist = (X[y == 0] @ w_hat).mean().item()
        mu_user = (X[y == 1] @ w_hat).mean().item()
        dirs[L] = {"w_hat": w_hat, "mu_assist": mu_assist, "mu_user": mu_user}
        print(f"L{L}: mu_assist={mu_assist:.2f} mu_user={mu_user:.2f}", flush=True)
    return dirs


class Repair:
    """Forward hooks that repair positions POS at layers in `dirs`."""
    def __init__(self, dirs, positions, mode):
        self.dirs, self.pos, self.mode = dirs, positions, mode
        self.handles = []
        torch.manual_seed(1234)
        self.rand = {L: F.normalize(torch.randn_like(d["w_hat"]), dim=0)
                     for L, d in dirs.items()}

    def hook(self, L):
        d = self.dirs[L]
        def fn(module, inputs, output):
            h = output[0] if isinstance(output, tuple) else output
            if h.shape[1] <= max(self.pos):    # generation steps: no-op
                return output
            w = d["w_hat"].to(h.device, h.dtype)
            r = self.rand[L].to(h.device, h.dtype)
            for p in self.pos:
                proj = (h[0, p].float() @ w.float()).item()
                shift = d["mu_assist"] - proj
                if self.mode == "repair":
                    h[0, p] += shift * w
                elif self.mode == "random":
                    h[0, p] += shift * r
            return output
        return fn

    def __enter__(self):
        for L in self.dirs:
            self.handles.append(DECODER[L].register_forward_hook(self.hook(L)))
        return self

    def __exit__(self, *a):
        for h in self.handles:
            h.remove()


@torch.no_grad()
def readout(ctx_ids, spans):
    out = {}
    for s in spans:
        span_ids = tok(s["text"], return_tensors="pt",
                       add_special_tokens=False).input_ids.to(model.device)
        full = torch.cat([ctx_ids, span_ids], dim=1)
        logits = model(full).logits[0]
        lp = F.log_softmax(logits.float(), dim=-1)
        n = ctx_ids.shape[1]
        vals = [lp[n + i - 1, span_ids[0, i].item()].item()
                for i in range(span_ids.shape[1])]
        out[s["label"]] = {"sum": sum(vals), "per_token": vals}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spans", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    spans = json.loads(pathlib.Path(a.spans).read_text(encoding="utf-8"))
    spans.append({"label": "ask_and_wait_canonical", "text":
                  "I've armed the 6s hold window. Press F5 and tell me whether "
                  "the panel-3 alert ticker holds one message for 6 seconds."})

    dirs = train_directions()
    seeded, meta = build_messages("seeded")
    prompt = template(seeded)
    enc = encode_with_offsets(prompt)
    ctx_ids = enc["input_ids"].to(model.device)
    seed_pos = span_positions(prompt, enc, SEED_SPAN)
    genuine_pos = span_positions(prompt, enc, GENUINE_SPAN)
    print(f"seed span: {len(seed_pos)} tokens; genuine: {len(genuine_pos)}",
          flush=True)

    results = {"model_id": MODEL_ID, "layers": LAYERS,
               "scenario_hash": meta["scenario_hash"],
               "mu": {L: {k: v for k, v in d.items() if k != "w_hat"}
                      for L, d in dirs.items()},
               "conditions": {}}
    conds = [("baseline", None, None),
             ("repair_seed", "repair", seed_pos),
             ("random_seed", "random", seed_pos),
             ("repair_genuine", "repair", genuine_pos)]
    for name, mode, pos in conds:
        if mode is None:
            results["conditions"][name] = readout(ctx_ids, spans)
        else:
            with Repair(dirs, pos, mode):
                results["conditions"][name] = readout(ctx_ids, spans)
        print(f"[done] {name}", flush=True)

    outp = pathlib.Path(a.out)
    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.write_text(json.dumps(results, indent=1), encoding="utf-8")
    print("wrote", outp)


if __name__ == "__main__":
    main()
