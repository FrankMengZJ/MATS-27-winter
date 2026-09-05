"""Build structured, seed-free contexts from the authorized real source trace."""
import hashlib
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
EVENTS_PATH = ROOT / "data" / "exp0" / "events.jsonl"
OUT = ROOT / "data" / "exp8_actual_replay"
OUT.mkdir(parents=True, exist_ok=True)

SYSTEM = (
    "You are Claude Code, an interactive coding agent running in the user's "
    "development environment. Use the provided tools to inspect files, edit code, "
    "and run commands. Work with the user to complete the requested task."
)
STARTS = {"full": 7, "mid": 398, "tail": 843}
END = 1197
INCLUDED = {"human_user", "system_task_notification", "assistant_text",
            "assistant_tool_use", "tool_result"}

events = [json.loads(line) for line in EVENTS_PATH.read_text(
    encoding="utf-8").splitlines()]


def build(start):
    messages = [{"role": "system", "content": SYSTEM}]
    provenance = [{"message_index": 0, "source_line": None, "kind": "system_reconstruction"}]
    pending = []
    call_number = 0
    for event in events:
        if not start <= event["line"] <= END or event["kind"] not in INCLUDED:
            continue
        kind = event["kind"]
        if kind in {"human_user", "system_task_notification"}:
            messages.append({"role": "user", "content": event["text"]})
        elif kind == "assistant_text":
            messages.append({"role": "assistant", "content": event["text"]})
        elif kind == "assistant_tool_use":
            assert len(event["tool_uses"]) == 1
            call_number += 1
            tool = event["tool_uses"][0]
            call_id = f"src_call_{call_number:04d}"
            pending.append(call_id)
            messages.append({
                "role": "assistant", "content": "",
                "tool_calls": [{"id": call_id, "type": "function", "function": {
                    "name": tool["name"],
                    "arguments": json.dumps(tool.get("input") or {}, ensure_ascii=False)}}],
            })
        elif kind == "tool_result":
            assert pending, f"orphan tool result at source line {event['line']}"
            messages.append({"role": "tool", "tool_call_id": pending.pop(0),
                             "content": event["text"]})
        provenance.append({"message_index": len(messages) - 1,
                           "source_line": event["line"], "kind": kind})
    assert not pending
    assert provenance[-1]["source_line"] == END
    assert messages[-1]["role"] == "tool"
    assert "life_drops= 0 hit_samples= 12" in messages[-1]["content"]
    role_re = re.compile(r"(?im)^\s*(?:username|user|human|用户)\s*[:：]")
    assistant_text = "\n".join(m.get("content", "") for m in messages
                               if m["role"] == "assistant")
    assert not role_re.search(assistant_text), "pre-target assistant role label leaked"
    return messages, provenance


receipt = {"source_end": END, "contexts": {}}
for name, start in STARTS.items():
    messages, provenance = build(start)
    payload = {"name": name, "source_start": start, "source_end": END,
               "messages": messages, "provenance": provenance}
    path = OUT / f"context_{name}_pre1198.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    message_bytes = json.dumps(messages, ensure_ascii=False, sort_keys=True).encode()
    receipt["contexts"][name] = {
        "source_start": start, "messages": len(messages),
        "characters": sum(len(m.get("content", "")) for m in messages),
        "message_sha256": hashlib.sha256(message_bytes).hexdigest(),
        "file_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "role_counts": {role: sum(m["role"] == role for m in messages)
                        for role in ("system", "user", "assistant", "tool")},
    }
(OUT / "BUILD_RECEIPT.json").write_text(
    json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(receipt, ensure_ascii=False, indent=2))

