"""Reusable OpenRouter smoke test / minimal client for the MATS project.

Reads OPENROUTER_API_KEY from the project .env (never hard-code it).
Verified working 2026-08-31: one open-weight Qwen call + one frontier call.

NOTE (important for sweeps): Qwen3.5/3.6 models on OpenRouter are *reasoning*
models and will spend the whole token budget on hidden reasoning, returning
EMPTY content, unless you pass reasoning={"enabled": False}.

Run:  python code/openrouter_smoke.py
"""
import os, sys, pathlib
from openai import OpenAI  # pip install openai python-dotenv

# --- load key from .env without any extra deps ---
env = pathlib.Path(__file__).resolve().parent.parent / ".env"
for line in env.read_text().splitlines():
    if line.startswith("OPENROUTER_API_KEY="):
        os.environ["OPENROUTER_API_KEY"] = line.split("=", 1)[1].strip()

key = os.environ.get("OPENROUTER_API_KEY")
if not key:
    sys.exit("OPENROUTER_API_KEY not found in .env")

client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=key)

def ask(model, prompt, max_tokens=120, no_think=False):
    kwargs = {}
    if no_think:
        kwargs["extra_body"] = {"reasoning": {"enabled": False}}
    r = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=max_tokens,
        **kwargs,
    )
    return r.choices[0].message.content, r.usage

if __name__ == "__main__":
    # open-weight subject-family model (the 4B isn't served on OR; 9B is)
    txt, u = ask("qwen/qwen3.5-9b",
                 "In one sentence, what is a transformer in machine learning?",
                 no_think=True)
    print("[qwen/qwen3.5-9b]", txt, "| tokens:", u.completion_tokens)

    # frontier model for later LLM-judge use
    txt, u = ask("anthropic/claude-haiku-4.5",
                 "Reply with exactly this token and nothing else: OPENROUTER_OK")
    print("[anthropic/claude-haiku-4.5]", txt, "| tokens:", u.completion_tokens)
