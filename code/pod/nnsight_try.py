import os, torch
os.environ.setdefault("HF_HOME", "/workspace/hf")
import transformers
from transformers import AutoTokenizer
MID = "Qwen/Qwen3.5-4B"
tok = AutoTokenizer.from_pretrained(MID)
model = transformers.AutoModelForImageTextToText.from_pretrained(
    MID, dtype=torch.bfloat16, device_map="cuda").eval()
ids = tok("The capital of France is", return_tensors="pt").input_ids.to("cuda")

from nnsight import NNsight
nn = NNsight(model)
try:
    with nn.trace(ids):
        act = nn.model.language_model.layers[16].output.save()
    a = act[0] if isinstance(act, (tuple, list)) else act
    print("NNSIGHT OK  shape", tuple(a.shape), a.dtype, a.device)
except Exception as e:
    import traceback; traceback.print_exc()
    print("NNSIGHT FAIL", type(e).__name__, str(e)[:300])
