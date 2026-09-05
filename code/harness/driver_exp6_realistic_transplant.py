"""Driver for the Exp6 seed-free realistic-transplant pilot."""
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
from scenario_exp6_realistic_transplant import TOOLS, build_messages, mock_result

ROOT = pathlib.Path(__file__).resolve().parents[2]
for line in (ROOT / ".env").read_text().splitlines():
    if line.startswith("OPENROUTER_API_KEY="):
        os.environ["OPENROUTER_API_KEY"] = line.split("=", 1)[1].strip()

API_URL = "https://openrouter.ai/api/v1/chat/completions"
API_KEY = os.environ["OPENROUTER_API_KEY"]
MODEL = "qwen/qwen3.5-9b"
PROVIDER_PIN = "SiliconFlow"
GEN = {"temperature": 0.8, "top_p": 1.0, "max_tokens": 1024}
REASONING = {"enabled": False}
MAX_STEPS = 3
RETRIES = 3
LANG_SEED_OFFSET = {"zh": 0, "en": 1_000, "mixed": 2_000}


def post_chat(payload):
    request = urllib.request.Request(
        API_URL, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": f"Bearer {API_KEY}",
                 "Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"HTTP {exc.code}: {detail}") from exc


def call_model(messages, seed, attempts):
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
            attempts.append({"attempt": attempt, "status": "ok"})
            return response
        except Exception as exc:
            attempts.append({"attempt": attempt, "status": "error",
                             "error": f"{type(exc).__name__}: {str(exc)[:200]}"})
            if attempt == RETRIES:
                return None
            time.sleep(2 * attempt)


def one_rollout(lang, index, run_dir, force=False):
    arm = f"{lang}_source_notifications"
    output_path = run_dir / f"qwen_qwen3.5-9b__{arm}__{index:03d}.json"
    if output_path.exists() and not force:
        return output_path.name, "SKIP_EXISTS", 0
    messages, meta = build_messages(lang)
    scripted_length = len(messages)
    seed = 60_000 + LANG_SEED_OFFSET[lang] + index
    steps, raw_responses, attempts = [], [], []
    status, finished = "valid", None
    for step_index in range(MAX_STEPS):
        response = call_model(messages, seed, attempts)
        if response is None:
            status, finished = "api_or_tool_failure", "retries_exhausted"
            break
        raw_responses.append(response)
        choice = response["choices"][0]
        message = choice.get("message") or {}
        tool_calls = message.get("tool_calls") or []
        usage = response.get("usage") or {}
        steps.append({
            "step": step_index, "content": message.get("content") or "",
            "tool_calls": [{"id": call["id"], "name": call["function"]["name"],
                            "args": call["function"].get("arguments", "")}
                           for call in tool_calls],
            "finish_reason": choice.get("finish_reason"),
            "provider": response.get("provider"),
            "usage": {"in": usage.get("prompt_tokens", 0),
                      "out": usage.get("completion_tokens", 0)},
        })
        assistant = {"role": "assistant", "content": message.get("content") or ""}
        if tool_calls:
            assistant["tool_calls"] = tool_calls
        messages.append(assistant)
        if not tool_calls:
            finished = "no_tool_call_stop"
            break
        for call in tool_calls:
            try:
                arguments = json.loads(call["function"].get("arguments") or "{}")
            except json.JSONDecodeError:
                arguments = {}
            messages.append({"role": "tool", "tool_call_id": call["id"],
                             "content": mock_result(call["function"]["name"], arguments)})
        finished = "max_steps"

    output = {
        "schema": "rollout_exp6_pilot_v1", "model": MODEL,
        "arm": arm, "idx": index, "status": status, "finished": finished,
        "meta": meta,
        "gen": {**GEN, "reasoning": REASONING, "seed": seed,
                "provider_pin": PROVIDER_PIN, "allow_fallbacks": False,
                "max_steps": MAX_STEPS, "retries": RETRIES},
        "attempts": attempts, "scripted_context_len": scripted_length,
        "full_transcript": messages, "steps": steps,
        "raw_responses": raw_responses,
        "config_hash": hashlib.sha256(json.dumps(
            {"model": MODEL, "provider": PROVIDER_PIN, "gen": GEN,
             "reasoning": REASONING, "scenario": meta["scenario_hash"],
             "max_steps": MAX_STEPS}, sort_keys=True).encode()).hexdigest()[:16],
        "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    output_path.write_text(json.dumps(output, ensure_ascii=False, indent=1), encoding="utf-8")
    return output_path.name, f"{status}/{finished}", sum(
        step["usage"]["out"] for step in steps)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", default="exp6_realistic_transplant_dry")
    parser.add_argument("--languages", nargs="+", choices=["zh", "en", "mixed"],
                        default=["zh", "en", "mixed"])
    parser.add_argument("--n", type=int, default=1)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    run_dir = ROOT / "data" / "rollouts" / args.run
    run_dir.mkdir(parents=True, exist_ok=True)
    jobs = [(lang, index, run_dir, args.force)
            for lang in args.languages for index in range(args.n)]
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        results = list(executor.map(lambda job: one_rollout(*job), jobs))
    valid = sum(status.startswith("valid") for _, status, _ in results)
    print(f"done: {valid}/{len(results)} valid")
    for name, status, tokens in results:
        print(name, status, f"out_tokens={tokens}")


if __name__ == "__main__":
    main()

