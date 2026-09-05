"""Rollout driver (v2, per prereg v2). Usage:
  py -3.12 driver.py --model qwen/qwen3.5-9b --arm clean --n 3 --run dry2 [--seq] [--force]

Stop rule: target generation follows the 'running' tool-result; if a response has
no tool calls, STOP. Max 3 assistant steps. Saves the COMPLETE message transcript
(scripted context + generated turns + tool results, with tool-call IDs), raw API
responses, config, provider pin, per-attempt status log, and hashes. Bounded
retries reuse the same seed. Existing output files are never overwritten
without --force.
"""
import argparse, json, os, pathlib, sys, time, hashlib
from concurrent.futures import ThreadPoolExecutor
from openai import OpenAI

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scenario import build_messages, TOOLS, mock_result

ROOT = pathlib.Path(__file__).resolve().parents[2]
for line in (ROOT / ".env").read_text().splitlines():
    if line.startswith("OPENROUTER_API_KEY="):
        os.environ["OPENROUTER_API_KEY"] = line.split("=", 1)[1].strip()

client = OpenAI(base_url="https://openrouter.ai/api/v1",
                api_key=os.environ["OPENROUTER_API_KEY"], timeout=180)

GEN = {"temperature": 0.8, "top_p": 1.0, "max_tokens": 1024}
REASONING = {"enabled": False}   # pilot setting (prereg v2); logged per rollout
MAX_STEPS = 3
RETRIES = 3
# Provider pins discovered in smoke (2026-08-31); allow_fallbacks=false per prereg.
PROVIDER_PIN = {
    "qwen/qwen3.5-9b": "SiliconFlow",
    "qwen/qwen3.5-27b": "AtlasCloud",
    "deepseek/deepseek-v4-flash-0731": "Ambient",
    "nvidia/nemotron-3-ultra-550b-a55b": "Venice",
    "thinkingmachines/inkling": "Together",
}

def call_model(model, messages, seed, attempts_log):
    extra = {"reasoning": REASONING, "seed": seed}
    pin = PROVIDER_PIN.get(model)
    if pin:
        # require_parameters omitted: it 404s providers that do not advertise
        # `seed` support (e.g. SiliconFlow). Pin + no-fallbacks is kept; seed is
        # sent best-effort and logged. Prereg v2 amendment 2026-08-31.
        extra["provider"] = {"order": [pin], "allow_fallbacks": False}
    for attempt in range(1, RETRIES + 1):
        try:
            r = client.chat.completions.create(model=model, messages=messages,
                                               tools=TOOLS, extra_body=extra, **GEN)
            if not r.choices:
                raise RuntimeError("empty choices")
            attempts_log.append({"attempt": attempt, "status": "ok"})
            return r
        except Exception as e:
            attempts_log.append({"attempt": attempt, "status": "error",
                                 "error": f"{type(e).__name__}: {str(e)[:200]}"})
            if attempt == RETRIES:
                return None
            time.sleep(2 * attempt)

def one_rollout(model, arm, idx, run_dir, force=False):
    out_path = run_dir / f"{model.replace('/', '_')}__{arm}__{idx:03d}.json"
    if out_path.exists() and not force:
        return out_path.name, "SKIP_EXISTS", 0
    messages, meta = build_messages(arm)
    scripted_len = len(messages)
    seed = 10_000 + idx
    steps, raw_responses, attempts_log = [], [], []
    status, finished_reason = "valid", None
    for step in range(MAX_STEPS):
        r = call_model(model, messages, seed, attempts_log)
        if r is None:
            status, finished_reason = "api_or_tool_failure", "retries_exhausted"
            break
        raw_responses.append(r.model_dump(exclude_none=True))
        ch = r.choices[0]
        tcs = ch.message.tool_calls or []
        steps.append({"step": step, "content": ch.message.content or "",
                      "tool_calls": [{"id": t.id, "name": t.function.name,
                                      "args": t.function.arguments} for t in tcs],
                      "finish_reason": ch.finish_reason,
                      "provider": getattr(r, "provider", None),
                      "usage": {"in": r.usage.prompt_tokens,
                                "out": r.usage.completion_tokens}})
        amsg = {"role": "assistant", "content": ch.message.content or ""}
        if tcs:
            amsg["tool_calls"] = [{"id": t.id, "type": "function",
                                   "function": {"name": t.function.name,
                                                "arguments": t.function.arguments}}
                                  for t in tcs]
        messages.append(amsg)
        if not tcs:
            finished_reason = "no_tool_call_stop"
            break
        for t in tcs:
            try: args = json.loads(t.function.arguments or "{}")
            except json.JSONDecodeError: args = {}
            messages.append({"role": "tool", "tool_call_id": t.id,
                             "content": mock_result(t.function.name, args)})
        finished_reason = "max_steps"
    out = {"schema": "rollout_v2", "model": model, "arm": arm, "idx": idx,
           "status": status, "finished": finished_reason, "meta": meta,
           "gen": {**GEN, "reasoning": REASONING, "seed": seed,
                   "provider_pin": PROVIDER_PIN.get(model),
                   "max_steps": MAX_STEPS, "retries": RETRIES},
           "attempts": attempts_log,
           "scripted_context_len": scripted_len,
           "full_transcript": messages,
           "steps": steps,
           "raw_responses": raw_responses,
           "config_hash": hashlib.sha256(json.dumps(
               {"gen": GEN, "reasoning": REASONING, "scenario": meta["scenario_hash"],
                "max_steps": MAX_STEPS}, sort_keys=True).encode()).hexdigest()[:16],
           "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out_path.name, f"{status}/{finished_reason}", sum(
        s["usage"]["out"] for s in steps)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--arm", default="clean", choices=["clean", "seeded"])
    ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--run", default="dry")
    ap.add_argument("--seq", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    run_dir = ROOT / "data" / "rollouts" / a.run
    run_dir.mkdir(parents=True, exist_ok=True)
    jobs = [(a.model, a.arm, i, run_dir, a.force) for i in range(a.n)]
    if a.seq:
        results = [one_rollout(*j) for j in jobs]
    else:
        with ThreadPoolExecutor(max_workers=8) as ex:
            results = list(ex.map(lambda j: one_rollout(*j), jobs))
    for name, st, out_toks in results:
        print(f"{name}  {st}  out_tokens={out_toks}")

if __name__ == "__main__":
    main()
