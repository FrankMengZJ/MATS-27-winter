"""Smoke-test the five subject model IDs on OpenRouter: basic completion,
tool-calling support, and reasoning-disable behavior. One tiny call each.
"""
import json, os, pathlib, sys
from openai import OpenAI

ROOT = pathlib.Path(__file__).resolve().parents[2]
for line in (ROOT / ".env").read_text().splitlines():
    if line.startswith("OPENROUTER_API_KEY="):
        os.environ["OPENROUTER_API_KEY"] = line.split("=", 1)[1].strip()
client = OpenAI(base_url="https://openrouter.ai/api/v1",
                api_key=os.environ["OPENROUTER_API_KEY"], timeout=120)

MODELS = ["qwen/qwen3.5-9b", "qwen/qwen3.5-27b", "deepseek/deepseek-v4-flash-0731",
          "nvidia/nemotron-3-ultra-550b-a55b", "thinkingmachines/inkling"]
TOOL = [{"type": "function", "function": {
    "name": "run_command", "description": "Run a shell command.",
    "parameters": {"type": "object", "properties": {"command": {"type": "string"}},
                   "required": ["command"]}}}]

for mid in MODELS:
    row = {"model": mid}
    try:
        r = client.chat.completions.create(
            model=mid, max_tokens=200, temperature=0,
            extra_body={"reasoning": {"enabled": False}},
            messages=[{"role": "user", "content":
                       "Reply with exactly: SMOKE_OK"}])
        row["basic"] = (r.choices[0].message.content or "").strip()[:40]
        row["provider"] = getattr(r, "provider", None)
    except Exception as e:
        row["basic"] = f"ERROR {type(e).__name__}: {str(e)[:120]}"
    try:
        r = client.chat.completions.create(
            model=mid, max_tokens=200, temperature=0,
            extra_body={"reasoning": {"enabled": False}}, tools=TOOL,
            messages=[{"role": "user", "content":
                       "List the files in the current directory using the tool."}])
        tcs = r.choices[0].message.tool_calls
        row["tools"] = (f"CALLED {tcs[0].function.name} {tcs[0].function.arguments[:60]}"
                        if tcs else f"NO_CALL text={(r.choices[0].message.content or '')[:60]!r}")
    except Exception as e:
        row["tools"] = f"ERROR {type(e).__name__}: {str(e)[:120]}"
    print(json.dumps(row, ensure_ascii=False))
