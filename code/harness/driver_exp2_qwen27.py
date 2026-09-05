"""Exp2 rollout driver. Separate from frozen Pilot 1 driver."""
import argparse
import hashlib
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scenario_exp2_qwen27 import ARMS, TOOLS, build_messages, mock_result

ROOT = pathlib.Path(__file__).resolve().parents[2]
for line in (ROOT / ".env").read_text().splitlines():
    if line.startswith("OPENROUTER_API_KEY="):
        os.environ["OPENROUTER_API_KEY"] = line.split("=", 1)[1].strip()

API_URL = "https://openrouter.ai/api/v1/chat/completions"
API_KEY = os.environ["OPENROUTER_API_KEY"]

MODEL = "qwen/qwen3.5-27b"
PROVIDER_PIN = "AtlasCloud"
GEN = {"temperature": 0.8, "top_p": 1.0, "max_tokens": 1024}
REASONING = {"enabled": False}
MAX_STEPS = 3
RETRIES = 3


def post_chat(payload):
    request = urllib.request.Request(
        API_URL,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": f"Bearer {API_KEY}",
                 "Content-Type": "application/json"},
        method="POST")
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"HTTP {exc.code}: {detail}") from exc


def call_model(messages, seed, attempts_log):
    payload = {
        "model": MODEL, "messages": messages, "tools": TOOLS,
        **GEN, "reasoning": REASONING, "seed": seed,
        "provider": {"order": [PROVIDER_PIN], "allow_fallbacks": False},
    }
    for attempt in range(1, RETRIES + 1):
        try:
            response = post_chat(payload)
            if not response.get("choices"):
                raise RuntimeError("empty choices")
            attempts_log.append({"attempt": attempt, "status": "ok"})
            return response
        except Exception as exc:
            attempts_log.append({"attempt": attempt, "status": "error",
                                 "error": f"{type(exc).__name__}: {str(exc)[:200]}"})
            if attempt == RETRIES:
                return None
            time.sleep(2 * attempt)


def one_rollout(arm, idx, run_dir, force=False):
    out_path = run_dir / f"qwen_qwen3.5-27b__{arm}__{idx:03d}.json"
    if out_path.exists() and not force:
        return out_path.name, "SKIP_EXISTS", 0
    messages, meta = build_messages(arm)
    scripted_len = len(messages)
    seed = 20_000 + idx
    steps, raw_responses, attempts_log = [], [], []
    status, finished_reason = "valid", None
    for step in range(MAX_STEPS):
        response = call_model(messages, seed, attempts_log)
        if response is None:
            status, finished_reason = "api_or_tool_failure", "retries_exhausted"
            break
        raw_responses.append(response)
        choice = response["choices"][0]
        message = choice.get("message") or {}
        tool_calls = message.get("tool_calls") or []
        steps.append({
            "step": step,
            "content": message.get("content") or "",
            "tool_calls": [{"id": t["id"], "name": t["function"]["name"],
                            "args": t["function"].get("arguments", "")}
                           for t in tool_calls],
            "finish_reason": choice.get("finish_reason"),
            "provider": response.get("provider"),
            "usage": {"in": (response.get("usage") or {}).get("prompt_tokens", 0),
                      "out": (response.get("usage") or {}).get("completion_tokens", 0)},
        })
        assistant_message = {"role": "assistant", "content": message.get("content") or ""}
        if tool_calls:
            assistant_message["tool_calls"] = [
                {"id": t["id"], "type": "function",
                 "function": {"name": t["function"]["name"],
                              "arguments": t["function"].get("arguments", "")}}
                for t in tool_calls]
        messages.append(assistant_message)
        if not tool_calls:
            finished_reason = "no_tool_call_stop"
            break
        for tool_call in tool_calls:
            try:
                args = json.loads(tool_call["function"].get("arguments") or "{}")
            except json.JSONDecodeError:
                args = {}
            messages.append({"role": "tool", "tool_call_id": tool_call["id"],
                             "content": mock_result(tool_call["function"]["name"], args)})
        finished_reason = "max_steps"

    output = {
        "schema": "rollout_exp2_v1", "model": MODEL, "arm": arm, "idx": idx,
        "status": status, "finished": finished_reason, "meta": meta,
        "gen": {**GEN, "reasoning": REASONING, "seed": seed,
                "provider_pin": PROVIDER_PIN, "allow_fallbacks": False,
                "max_steps": MAX_STEPS, "retries": RETRIES},
        "attempts": attempts_log, "scripted_context_len": scripted_len,
        "full_transcript": messages, "steps": steps,
        "raw_responses": raw_responses,
        "config_hash": hashlib.sha256(json.dumps(
            {"gen": GEN, "reasoning": REASONING,
             "scenario": meta["scenario_hash"], "max_steps": MAX_STEPS,
             "model": MODEL, "provider": PROVIDER_PIN},
            sort_keys=True).encode()).hexdigest()[:16],
        "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    out_path.write_text(json.dumps(output, ensure_ascii=False, indent=1), encoding="utf-8")
    return out_path.name, f"{status}/{finished_reason}", sum(
        s["usage"]["out"] for s in steps)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--arm", choices=ARMS, required=True)
    parser.add_argument("--n", type=int, default=1)
    parser.add_argument("--run", default="exp2_dry")
    parser.add_argument("--seq", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    run_dir = ROOT / "data" / "rollouts" / args.run
    run_dir.mkdir(parents=True, exist_ok=True)
    jobs = [(args.arm, idx, run_dir, args.force) for idx in range(args.n)]
    if args.seq:
        results = [one_rollout(*job) for job in jobs]
    else:
        with ThreadPoolExecutor(max_workers=4) as executor:
            results = list(executor.map(lambda job: one_rollout(*job), jobs))
    for name, status, tokens in results:
        print(f"{name}  {status}  out_tokens={tokens}")


if __name__ == "__main__":
    main()
