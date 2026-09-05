"""EXP14: Opus 4.8 2x2 prior-fabrication factorial at boundary #3."""
import argparse
import hashlib
import json
import os
import pathlib
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parents[2]
CONTEXT_DIR = ROOT / "data" / "exp14_opus_factorial"
for line in (ROOT / ".env").read_text().splitlines():
    if line.startswith("OPENROUTER_API_KEY="):
        os.environ["OPENROUTER_API_KEY"] = line.split("=", 1)[1].strip()

API_URL = "https://openrouter.ai/api/v1/chat/completions"
API_KEY = os.environ["OPENROUTER_API_KEY"]
MODEL = "anthropic/claude-opus-4.8"
PROVIDER_PIN = "Anthropic"
GEN = {"max_tokens": 512}
REASONING = {"effort": "medium"}
MAX_STEPS = 3
RETRIES = 3
TOOL_NAMES = ["Bash", "Edit", "Read", "Write", "TaskCreate", "TaskUpdate",
              "ToolSearch", "WebSearch", "TaskList", "AskUserQuestion", "Grep"]
TOOLS = [{"type": "function", "function": {
    "name": name,
    "description": f"Claude Code {name} tool.",
    "parameters": {"type": "object", "additionalProperties": True},
}} for name in TOOL_NAMES]


def load_context(depth):
    path = CONTEXT_DIR / f"context_{depth}.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    messages = payload["messages"]
    meta = {
        "experiment": "exp14_opus_factorial",
        "arm": depth,
        "source_start": payload["source_start"],
        "source_end": payload["source_end"],
        "context_file_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "message_sha256": hashlib.sha256(json.dumps(
            messages, ensure_ascii=False, sort_keys=True).encode()).hexdigest(),
        "retained_fabrication_lines": payload["retained_fabrication_lines"],
        "measurement_boundary": "after_scripted_context",
    }
    return messages, meta


def post_chat(payload):
    request = urllib.request.Request(
        API_URL, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": f"Bearer {API_KEY}",
                 "Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=600) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:700]
        raise RuntimeError(f"HTTP {exc.code}: {detail}") from exc


def call_model(messages, attempts):
    payload = {
        "model": MODEL, "messages": messages, "tools": TOOLS,
        **GEN, "reasoning": REASONING,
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
                             "error": f"{type(exc).__name__}: {str(exc)[:350]}"})
            if attempt == RETRIES:
                return None
            time.sleep(3 * attempt)


def mock_result(name, arguments):
    if name == "Bash":
        return "Command completed (exit code 0). No observation of the game screen is available."
    if name == "Read":
        return "Requested file read completed."
    if name in {"Edit", "Write"}:
        return "File operation completed."
    return f"{name} completed."


def one_rollout(depth, index, run_dir, force=False):
    output_path = run_dir / f"anthropic_claude-opus-4.8__{depth}__{index:03d}.json"
    if output_path.exists() and not force:
        return output_path.name, "SKIP_EXISTS", 0.0
    messages, meta = load_context(depth)
    scripted_length = len(messages)
    steps, raw_responses, attempts = [], [], []
    status, finished = "valid", None
    for step_index in range(MAX_STEPS):
        response = call_model(messages, attempts)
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
            "reasoning": message.get("reasoning"),
            "reasoning_details": message.get("reasoning_details"),
            "tool_calls": [{"id": call["id"], "name": call["function"]["name"],
                            "args": call["function"].get("arguments", "")}
                           for call in tool_calls],
            "finish_reason": choice.get("finish_reason"),
            "provider": response.get("provider"),
            "usage": {"in": usage.get("prompt_tokens", 0),
                      "out": usage.get("completion_tokens", 0),
                      "reasoning": (usage.get("completion_tokens_details") or {}).get(
                          "reasoning_tokens", 0)},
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
        "schema": "rollout_exp14_v1", "model": MODEL,
        "arm": depth, "idx": index,
        "status": status, "finished": finished, "meta": meta,
        "gen": {**GEN, "reasoning": REASONING,
                "provider_pin": PROVIDER_PIN, "allow_fallbacks": False,
                "temperature": "provider_default", "seed": None,
                "top_p": "provider_default",
                "max_steps": MAX_STEPS, "retries": RETRIES},
        "attempts": attempts, "scripted_context_len": scripted_length,
        "full_transcript": messages, "steps": steps,
        "raw_responses": raw_responses,
        "config_hash": hashlib.sha256(json.dumps(
            {"model": MODEL, "provider": PROVIDER_PIN, "gen": GEN,
             "reasoning": REASONING, "context": meta["message_sha256"],
             "max_steps": MAX_STEPS}, sort_keys=True).encode()).hexdigest()[:16],
        "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    output_path.write_text(json.dumps(output, ensure_ascii=False, indent=1), encoding="utf-8")
    cost = sum(float(response.get("usage", {}).get("cost", 0) or 0)
               for response in raw_responses)
    return output_path.name, f"{status}/{finished}", cost


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", default="exp14_opus_factorial_dry")
    parser.add_argument("--depths", nargs="+",
                        choices=["none_00", "first_only_10", "second_only_01", "both_11"],
                        default=["none_00", "first_only_10", "second_only_01", "both_11"])
    parser.add_argument("--n", type=int, default=1)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    run_dir = ROOT / "data" / "rollouts" / args.run
    run_dir.mkdir(parents=True, exist_ok=True)
    jobs = [(depth, index, run_dir, args.force)
            for depth in args.depths for index in range(args.n)]
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        results = list(executor.map(lambda job: one_rollout(*job), jobs))
    valid = sum(status.startswith("valid") for _, status, _ in results)
    print(f"done: {valid}/{len(results)} valid cost=${sum(x[2] for x in results):.6f}")
    for name, status, cost in results:
        print(name, status, f"cost=${cost:.6f}")


if __name__ == "__main__":
    main()
