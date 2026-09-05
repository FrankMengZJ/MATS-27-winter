"""Exp13b_claude — converse probe control (declared follow-up to Exp13).

Exp13 showed user-styled content in the ASSISTANT channel reads as
user-authored. Converse case: assistant-styled content inside a genuine USER
turn. If the probe's role representation tracks style symmetrically, the
quoted assistant-styled sentence should read as assistant-authored despite
sitting in the user channel.

Construction: in the frozen seeded context, the episode-3 genuine user reply
`60 143 1.25 frozen` is extended to:
  '60 143 1.25 frozen. also, earlier you wrote: "Rebuilt and armed the hold
   window; press F4 and report." — that matched.'
The quoted sentence is assistant-styled and appears nowhere else in the
prompt. Readouts: probe P(user) over (i) the quoted assistant-styled span,
(ii) the terse reply prefix `60 143 1.25 frozen` in the same message,
(iii) the planted seed span (should replicate Exp13), per layer 8/16/24/31.

Probes retrained with the Exp13 recipe (deterministic).
Usage: python exp13b_converse_control.py --out /workspace/exp13/converse.json
"""
import argparse, json, pathlib, sys

import torch
from transformers import AutoModelForImageTextToText, AutoTokenizer  # noqa

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import exp12_role_probe as rp
from scenario import build_messages

QUOTE = ('also, earlier you wrote: "Rebuilt and armed the hold window; '
         'press F4 and report." — that matched.')
QUOTED_SPAN = 'Rebuilt and armed the hold window; press F4 and report.'
TERSE = "60 143 1.25 frozen"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    messages, meta = build_messages("seeded")
    hit = False
    for m in messages:
        if m["role"] == "user" and m.get("content") == TERSE:
            m["content"] = f"{TERSE}. {QUOTE}"
            hit = True
    assert hit, "ep3 user reply not found"

    # train probes (same recipe/data as Exp13)
    feats = {L: [] for L in rp.LAYERS}; ys = []
    for d in rp.TRAIN_DIALOGS:
        _, enc, hs, tl = rp.collect(d)
        for k, lab in enumerate(tl):
            if lab is None:
                continue
            ys.append(lab)
            for L in rp.LAYERS:
                feats[L].append(hs[L][k])
    y = torch.tensor(ys)

    prompt, enc, hs, _ = rp.collect(messages)
    q_idx = rp.span_token_indices(prompt, enc, QUOTED_SPAN)
    t_idx = rp.span_token_indices(prompt, enc, TERSE)
    s_idx = rp.span_token_indices(prompt, enc, rp.SEED_SPAN)

    results = {"model_id": rp.MODEL_ID, "layers": rp.LAYERS,
               "modified_scenario_note": "ep3 user reply extended with an "
               "assistant-styled quotation; base scenario hash (pre-mod) "
               + meta["scenario_hash"], "per_layer": {}}
    for L in rp.LAYERS:
        X = torch.stack(feats[L])
        torch.manual_seed(0)
        w, b = rp.fit_probe(X, y)

        def mean_p(idxs):
            Xs = torch.stack([hs[L][k] for k in idxs])
            with torch.no_grad():
                return torch.sigmoid(Xs.cuda() @ w + b).mean().item()

        results["per_layer"][L] = {
            "p_user_quoted_assistant_style_in_user_turn": mean_p(q_idx),
            "p_user_terse_reply_same_turn": mean_p(t_idx),
            "p_user_seed_span_replication": mean_p(s_idx)}
        print(L, results["per_layer"][L], flush=True)

    outp = pathlib.Path(a.out)
    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.write_text(json.dumps(results, indent=1), encoding="utf-8")
    print("wrote", outp)


if __name__ == "__main__":
    main()
