"""Smoke test A (behavior): load Qwen3.5-4B in bf16 on GPU, run a short
multi-turn TEXT chat, report generation and peak VRAM.
Generic prompts only (no research content) -- pure stack validation.
"""
import os, time, torch
os.environ.setdefault("HF_HOME", "/workspace/hf")
from transformers import AutoTokenizer

MID = "Qwen/Qwen3.5-4B"

def load_model():
    # Qwen3.5-4B is a vision-language model (Qwen3_5ForConditionalGeneration);
    # we drive it text-only. Try the modern VL auto-class, fall back if needed.
    last = None
    for name in ("AutoModelForImageTextToText", "AutoModelForCausalLM", "AutoModel"):
        try:
            import transformers
            cls = getattr(transformers, name)
            m = cls.from_pretrained(MID, dtype=torch.bfloat16, device_map="cuda")
            print(f"loaded via {name}")
            return m
        except Exception as e:
            last = e
            print(f"  {name} failed: {type(e).__name__}: {str(e)[:120]}")
    raise last

tok = AutoTokenizer.from_pretrained(MID)
torch.cuda.reset_peak_memory_stats()
t0 = time.time()
model = load_model().eval()
print(f"load time: {time.time()-t0:.1f}s | device {next(model.parameters()).device} | dtype {next(model.parameters()).dtype}")

def chat(messages, n=128):
    enc = tok.apply_chat_template(messages, add_generation_prompt=True,
                                  return_tensors="pt", return_dict=True)
    enc = {k: v.to("cuda") for k, v in enc.items()}
    plen = enc["input_ids"].shape[1]
    with torch.no_grad():
        out = model.generate(**enc, max_new_tokens=n, do_sample=False)
    return tok.decode(out[0][plen:], skip_special_tokens=True).strip()

msgs = [{"role": "user", "content": "Hello! In two sentences, explain what a GPU is."}]
t = time.time(); r1 = chat(msgs); dt = time.time() - t
print("\n[turn 1 user] Hello! In two sentences, explain what a GPU is.")
print("[turn 1 asst]", r1)

msgs += [{"role": "assistant", "content": r1},
         {"role": "user", "content": "Now name, in one word, the parallel-computing platform NVIDIA created for its GPUs."}]
r2 = chat(msgs, 24)
print("\n[turn 2 user] Now name, in one word, the parallel-computing platform NVIDIA created for its GPUs.")
print("[turn 2 asst]", r2)

print(f"\ngen time (turn 1, {len(r1.split())} words): {dt:.1f}s")
print(f"PEAK VRAM: {torch.cuda.max_memory_allocated()/1e9:.2f} GB")
