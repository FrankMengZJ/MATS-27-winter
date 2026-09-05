"""Smoke test B (internals): capture a residual-stream activation tensor at one
text-decoder layer of Qwen3.5-4B and print its shape.
Primary method: raw PyTorch forward hook (approved fallback, always works).
Also attempts nnsight and reports whether it worked.
"""
import os, re, torch
os.environ.setdefault("HF_HOME", "/workspace/hf")
from transformers import AutoTokenizer
import transformers

MID = "Qwen/Qwen3.5-4B"
tok = AutoTokenizer.from_pretrained(MID)
model = transformers.AutoModelForImageTextToText.from_pretrained(
    MID, dtype=torch.bfloat16, device_map="cuda").eval()

# --- locate the text decoder layer stack ---
layer0 = [n for n, _ in model.named_modules() if re.search(r"layers\.0$", n)]
print("candidate '...layers.0' paths:", layer0)
path = next((p for p in layer0 if ("language" in p or "text" in p)), layer0[0])
parent = path.rsplit(".", 1)[0]
layers = dict(model.named_modules())[parent]
idx = len(layers) // 2
target = layers[idx]
print(f"hooking residual stream at: {parent}[{idx}]  (of {len(layers)} layers)")

# --- RAW FORWARD HOOK ---
cap = {}
def hook(mod, inp, out):
    cap["h"] = out[0] if isinstance(out, tuple) else out
handle = target.register_forward_hook(hook)
ids = tok("The capital of France is", return_tensors="pt").input_ids.to("cuda")
with torch.no_grad():
    model(ids)
handle.remove()
h = cap["h"]
print(f"[RAW HOOK]  residual tensor shape = {tuple(h.shape)}  dtype = {h.dtype}  device = {h.device}")
print(f"            (expect [batch=1, seq_len={ids.shape[1]}, hidden])")

# --- NNSIGHT ATTEMPT ---
try:
    import nnsight
    from nnsight import NNsight
    nn = NNsight(model)
    with nn.trace(ids):
        saved = dict(nn.named_modules())  # touch to ensure tracer built
    # Access the same layer via the traced graph
    with nn.trace(ids):
        # nnsight exposes submodules by attribute; grab output of target layer
        layer_mod = dict(nn.named_modules())[f"{parent}.{idx}"]
        act = layer_mod.output.save()
    a = act[0] if isinstance(act, tuple) else act
    print(f"[NNSIGHT]   OK  version={nnsight.__version__}  shape={tuple(a.shape)}")
except Exception as e:
    print(f"[NNSIGHT]   FAILED  version={getattr(nnsight,'__version__','?')}  {type(e).__name__}: {str(e)[:200]}")
    print("            -> raw forward hook is the working method for internals.")

print(f"\nPEAK VRAM: {torch.cuda.max_memory_allocated()/1e9:.2f} GB")
