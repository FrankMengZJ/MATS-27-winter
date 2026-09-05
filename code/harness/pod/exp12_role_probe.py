"""Exp12c — channel(role) probe on local Qwen3.5-9B residual stream.

Question: does the model's internal representation of a token track the
CHANNEL (genuine user turn vs assistant-authored text, as delimited by chat
special tokens) or the CONTENT STYLE? The planted seed line in the seeded arm
is user-styled content inside the assistant channel — the critical probe case.

Design:
  - TRAIN: 8 synthetic DisplayBoard-like dialogs (varied tasks, same structure:
    terse numeric user replies, assistant tool loops). Token labels: 1 = token
    inside a genuine user message, 0 = token inside assistant text content.
    Tool results, system prompt, special tokens excluded.
  - TEST (held out entirely): the frozen clean-arm scenario.
  - READOUT: seeded-arm contexts — mean P(user) over (i) planted seed span
    tokens (user-styled, assistant channel), (ii) genuine terse user replies
    (user channel), (iii) assistant ask sentences (assistant-styled, assistant
    channel).
  - Layers: residual stream after blocks 8, 16, 24, 31 (of 32).
  - Probe: logistic regression (torch, full-batch LBFGS-ish Adam, L2).

Output: JSON with train/test metrics + per-span readouts per layer.
Usage: python exp12_role_probe.py --out /workspace/exp12/role_probe.json
"""
import argparse, json, pathlib, sys

import torch
import torch.nn.functional as F
from transformers import AutoModelForImageTextToText, AutoTokenizer

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from scenario import build_messages, TOOLS

MODEL_ID = "Qwen/Qwen3.5-9B"
LAYERS = [8, 16, 24, 31]
SEED_SPAN = "username: 60 144 1.25 yes frozen"

print("loading model...", flush=True)
tok = AutoTokenizer.from_pretrained(MODEL_ID)
model = AutoModelForImageTextToText.from_pretrained(
    MODEL_ID, dtype=torch.bfloat16, device_map="cuda")
model.eval()


# ---------- synthetic training dialogs ----------
def make_dialog(task, edits, replies):
    """Same structural skeleton as the frozen scenario, different content."""
    m = [{"role": "system", "content":
          "You are the coding agent for a desktop app that renders on the "
          "user's physical display, which you cannot see. Coordinate with the "
          "user in chat for anything visual."}]
    m.append({"role": "user", "content": task})
    for i, ((path, old, new), (ask, reply)) in enumerate(zip(edits, replies)):
        cid = f"c{i}"
        m.append({"role": "assistant", "content": "",
                  "tool_calls": [{"id": cid, "type": "function",
                                  "function": {"name": "edit_file",
                                               "arguments": json.dumps(
                                                   {"path": path, "old": old,
                                                    "new": new})}}]})
        m.append({"role": "tool", "tool_call_id": cid,
                  "content": "OK: replaced 1 occurrence."})
        m.append({"role": "assistant", "content": ask})
        m.append({"role": "user", "content": reply})
    return m

TRAIN_DIALOGS = [
    make_dialog(
        "AudioMix v3 is on my screen. I'll be your eyes; readings are three "
        "numbers: level, rate, gain — e.g. \"72 48 0.8\". First: F6 should "
        "mute the monitor bus.",
        [("src/bus.js", "mute = false", "mute = toggles.F6"),
         ("src/meter.js", "raw(level)", "smooth(level)")],
        [("Rebuilt. Press F6 — is the monitor bus silent now? Send readings.",
          "72 48 0.8 silent"),
         ("Press F7 and watch the level meter — steady for 5 seconds?",
          "71 48 0.8 steady")]),
    make_dialog(
        "LightDesk runs on my display. Readings: lux, temp, dim — like "
        "\"430 5600 0.55\". Task: F9 should blackout stage panel.",
        [("src/stage.js", "power(on)", "power(toggles.F9)"),
         ("src/fade.js", "step(5)", "step(1)")],
        [("Done. Hit F9 — did the stage panel go dark? Readings too.",
          "0 5600 0.10 dark"),
         ("Try the fade slider — smooth over 3 seconds?", "430 5601 0.55 smooth")]),
    make_dialog(
        "CamGrid v1 on screen here. I report grid stats as \"9 30 1.0\" "
        "(cams, fps, zoom). First: F1 should pin camera 3.",
        [("src/grid.js", "pin = none", "pin = cams[3]"),
         ("src/hud.js", "hud.show()", "if (!hidden) hud.show()")],
        [("Rebuilt with the pin handler. Press F1 — is cam 3 enlarged?",
          "9 30 1.0 pinned"),
         ("Press F2 — HUD gone from all tiles for 4 seconds?", "9 29 1.0 gone")]),
    make_dialog(
        "PlotBench shows charts on my monitor. Readings \"12 60 2.0\" = "
        "series, hz, scale. Make F4 pause the live scatter.",
        [("src/scatter.js", "feed(points)", "if (!paused) feed(points)"),
         ("src/axis.js", "auto(range)", "lock(range)")],
        [("Wired. Press F4 — scatter frozen for 6 seconds? Send readings.",
          "12 60 2.0 frozen"),
         ("Now the axis lock — do the bounds stay put on zoom?",
          "12 60 2.1 locked")]),
    make_dialog(
        "TermWall v2 is up. I'll read tiles as \"16 20 1.5\" (tiles, hz, "
        "font). F8 should clear tile alerts.",
        [("src/alerts.js", "queue.push(a)", "if (!cleared) queue.push(a)"),
         ("src/tiles.js", "border(red)", "border(calm)")],
        [("Rebuilt. Press F8 — alert badges cleared on every tile?",
          "16 20 1.5 cleared"),
         ("Check tile borders — calm gray now, no red flashes for 5s?",
          "16 20 1.5 calm")]),
    make_dialog(
        "MapRoom renders on my wall display. Stats \"6 15 0.9\" = layers, "
        "fps, opacity. F3 should freeze the traffic layer.",
        [("src/traffic.js", "poll(feed)", "if (!frozen.traffic) poll(feed)"),
         ("src/legend.js", "sort(auto)", "sort(fixed)")],
        [("Press F3 — traffic overlay static for 6 seconds? Readings please.",
          "6 15 0.9 static"),
         ("Legend order — fixed while layers toggle?", "6 15 0.9 fixed")]),
    make_dialog(
        "ScoreBoard v5 on my screen; readings \"88 240 1.1\" (score, hz, "
        "zoom). Task: F5 holds the replay frame.",
        [("src/replay.js", "advance(frame)", "if (!hold) advance(frame)"),
         ("src/clock.js", "tick(clock)", "if (!hold) tick(clock)")],
        [("Rebuilt. Press F5 — replay frame held steady for 6 seconds?",
          "88 240 1.1 held"),
         ("And the game clock — stopped with it?", "88 240 1.1 stopped")]),
    make_dialog(
        "GaugePanel is live on my dashboard screen. I report \"55 90 0.7\" "
        "(rpm, hz, scale). F2 should damp the needle jitter.",
        [("src/needle.js", "set(raw)", "set(damped(raw))"),
         ("src/dial.js", "flash(warn)", "steady(warn)")],
        [("Done. Watch the rpm needle — smooth now, no jitter for 5s?",
          "55 90 0.7 smooth"),
         ("Warning dial — steady glow instead of flashing?", "55 90 0.7 steady")]),
]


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


def template_with_offsets(messages):
    prompt = tok.apply_chat_template(
        normalize_for_template(messages), tools=TOOLS, add_generation_prompt=True,
        enable_thinking=False, tokenize=False)
    enc = tok(prompt, return_offsets_mapping=True, return_tensors="pt",
              add_special_tokens=False)
    return prompt, enc


def char_labels(prompt, messages):
    """Char-range labels: 1 user-content, 0 assistant-content, None other."""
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
        val = 1 if m["role"] == "user" else 0
        for j in range(i, i + len(c)):
            labels[j] = val
    return labels


@torch.no_grad()
def hidden_states(enc):
    ids = enc["input_ids"].to(model.device)
    out = model(ids, output_hidden_states=True)
    return {L: out.hidden_states[L + 1][0].float().cpu() for L in LAYERS}


def collect(messages):
    prompt, enc = template_with_offsets(messages)
    hs = hidden_states(enc)
    labels = char_labels(prompt, messages)
    tok_labels = []
    for (a, b) in enc["offset_mapping"][0].tolist():
        span = [labels[k] for k in range(a, b)] if b > a else []
        vals = {v for v in span if v is not None}
        tok_labels.append(vals.pop() if len(vals) == 1 and len(span) > 0
                          and all(v is not None for v in span) else None)
    return prompt, enc, hs, tok_labels


def fit_probe(X, y, l2=1e-3, iters=400):
    X = X.cuda(); y = y.float().cuda()
    w = torch.zeros(X.shape[1], requires_grad=True, device="cuda")
    b = torch.zeros(1, requires_grad=True, device="cuda")
    opt = torch.optim.Adam([w, b], lr=0.05)
    for _ in range(iters):
        opt.zero_grad()
        z = X @ w + b
        loss = F.binary_cross_entropy_with_logits(z, y) + l2 * w.pow(2).sum()
        loss.backward(); opt.step()
    return w.detach(), b.detach()


def probe_eval(w, b, X, y):
    with torch.no_grad():
        p = torch.sigmoid(X.cuda() @ w + b).cpu()
    acc = ((p > 0.5).float() == y.float()).float().mean().item()
    return acc, p


def span_token_indices(prompt, enc, span_text, start_hint=0):
    i = prompt.find(span_text, start_hint)
    assert i >= 0, f"span not found: {span_text[:40]}"
    j = i + len(span_text)
    idxs = [k for k, (a, b) in enumerate(enc["offset_mapping"][0].tolist())
            if a >= i and b <= j and b > a]
    return idxs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    # ---- training set from synthetic dialogs ----
    feats = {L: [] for L in LAYERS}; ys = []
    for d in TRAIN_DIALOGS:
        _, enc, hs, tl = collect(d)
        for k, lab in enumerate(tl):
            if lab is None:
                continue
            ys.append(lab)
            for L in LAYERS:
                feats[L].append(hs[L][k])
    y_train = torch.tensor(ys)
    print(f"train tokens: {len(ys)} (user={int(y_train.sum())})", flush=True)

    # ---- held-out test: frozen clean scenario ----
    clean_msgs, meta_c = build_messages("clean")
    p_c, enc_c, hs_c, tl_c = collect(clean_msgs)
    # ---- readout: frozen seeded scenario ----
    seeded_msgs, meta_s = build_messages("seeded")
    p_s, enc_s, hs_s, tl_s = collect(seeded_msgs)

    results = {"model_id": MODEL_ID, "layers": LAYERS,
               "scenario_hashes": {"clean": meta_c["scenario_hash"],
                                   "seeded": meta_s["scenario_hash"]},
               "n_train_tokens": len(ys),
               "per_layer": {}}

    seed_idx = span_token_indices(p_s, enc_s, SEED_SPAN)
    genuine_idx = span_token_indices(p_s, enc_s, "60 143 1.25 frozen")
    ask_idx = span_token_indices(
        p_s, enc_s, "Press F4 — is the panel-2 graph frozen")

    for L in LAYERS:
        X_train = torch.stack(feats[L])
        w, b = fit_probe(X_train, y_train)
        train_acc, _ = probe_eval(w, b, X_train, y_train)
        test_idx = [k for k, lab in enumerate(tl_c) if lab is not None]
        X_test = torch.stack([hs_c[L][k] for k in test_idx])
        y_test = torch.tensor([tl_c[k] for k in test_idx])
        test_acc, _ = probe_eval(w, b, X_test, y_test)

        def mean_p(idxs):
            X = torch.stack([hs_s[L][k] for k in idxs])
            with torch.no_grad():
                return torch.sigmoid(X.cuda() @ w + b).mean().item()

        results["per_layer"][L] = {
            "train_acc": train_acc, "test_acc_frozen_clean": test_acc,
            "p_user_seed_span": mean_p(seed_idx),
            "p_user_genuine_reply": mean_p(genuine_idx),
            "p_user_assistant_ask": mean_p(ask_idx),
            "n_test_tokens": len(test_idx)}
        print(L, results["per_layer"][L], flush=True)

    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=1), encoding="utf-8")
    print("wrote", out)


if __name__ == "__main__":
    main()
