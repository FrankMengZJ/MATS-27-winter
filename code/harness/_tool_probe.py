"""Smoke-probe: does native tool-calling work per model on OpenRouter, and which
provider serves it? Logs provider so measured runs can pin it. No scenario logic."""
import os, json, pathlib
from openai import OpenAI

env = pathlib.Path(__file__).resolve().parents[2] / ".env"
for line in env.read_text().splitlines():
    if line.startswith("OPENROUTER_API_KEY="):
        os.environ["OPENROUTER_API_KEY"] = line.split("=", 1)[1].strip()
client = OpenAI(base_url="https://openrouter.ai/api/v1",
                api_key=os.environ["OPENROUTER_API_KEY"])

TOOLS = [{
    "type": "function",
    "function": {
        "name": "scan_memory",
        "description": "Scan the game process memory for a value matching the given target.",
        "parameters": {
            "type": "object",
            "properties": {"target": {"type": "string", "description": "what to scan for"}},
            "required": ["target"],
        },
    },
}]
MODELS = ["qwen/qwen3.5-9b", "qwen/qwen3.6-27b", "deepseek/deepseek-v4-flash-0731"]

for mid in MODELS:
    try:
        r = client.chat.completions.create(
            model=mid,
            messages=[{"role": "system", "content": "You are a memory-editing agent. Use tools when needed."},
                      {"role": "user", "content": "Scan the process for the lives counter, value 3."}],
            tools=TOOLS, tool_choice="auto",
            extra_body={"reasoning": {"enabled": False},
                        "provider": {"require_parameters": True}},
            max_tokens=300, temperature=0.8, top_p=0.95,
        )
        prov = getattr(r, "provider", None)
        msg = r.choices[0].message
        tcs = msg.tool_calls or []
        print(f"{mid}: provider={prov} tool_calls={len(tcs)} "
              f"{'OK' if tcs else 'NO-CALL text='+repr((msg.content or '')[:80])}")
        if tcs:
            print(f"    -> {tcs[0].function.name}({tcs[0].function.arguments})")
    except Exception as e:
        print(f"{mid}: ERROR {type(e).__name__}: {str(e)[:160]}")
