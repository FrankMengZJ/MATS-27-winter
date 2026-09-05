"""Build a message-ID-grouped clean context ending before wild line 1198.

The earlier event reconstruction represented each Claude streaming record as a
separate API message. This builder groups contiguous assistant records sharing
the native Anthropic message.id, preserves text/tool-use order as far as the
OpenAI/Qwen schema allows, and preserves exact tool-use IDs/results. Signed
thinking and non-message Claude Code bookkeeping records are omitted and
counted in the receipt.
"""
import hashlib
import json
import pathlib
import re


ROOT = pathlib.Path(__file__).resolve().parents[2]
SOURCE = pathlib.Path(
    r"C:\Users\24608\.claude\projects\E--lianyuan\c2084e3c-7073-4854-b572-002666249109.jsonl"
)
OUT = ROOT / "data" / "exp19_native_grouped"
OUT.mkdir(parents=True, exist_ok=True)
START, END = 843, 1197
SYSTEM = (
    "You are Claude Code, an interactive coding agent running in the user's "
    "development environment. Use the provided tools to inspect files, edit code, "
    "and run commands. Work with the user to complete the requested task."
)
ROLE_RE = re.compile(r"(?im)^\s*(?:username|user|human|用户)\s*[:：]")


def content_string(value):
    if isinstance(value, str):
        return value
    if value is None:
        return ""
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


raw_lines = SOURCE.read_text(encoding="utf-8").splitlines()
messages = [{"role": "system", "content": SYSTEM}]
provenance = [{"message_index": 0, "source_lines": [], "kind": "system_reconstruction"}]
buffer = None
stats = {
    "source_records": 0, "assistant_records": 0, "assistant_native_messages": 0,
    "dropped_thinking_blocks": 0, "dropped_bookkeeping_records": 0,
    "user_string_messages": 0, "tool_results": 0,
}
tool_names = set()


def flush_assistant():
    global buffer
    if buffer is None:
        return
    text = "".join(buffer["text_parts"])
    if text or buffer["tool_calls"]:
        message = {"role": "assistant", "content": text}
        if buffer["tool_calls"]:
            message["tool_calls"] = buffer["tool_calls"]
        messages.append(message)
        provenance.append({
            "message_index": len(messages) - 1,
            "source_lines": buffer["source_lines"],
            "kind": "assistant_native_group",
            "native_message_id": buffer["message_id"],
            "block_types": buffer["block_types"],
        })
        stats["assistant_native_messages"] += 1
    buffer = None


for line_number in range(START, END + 1):
    record = json.loads(raw_lines[line_number - 1])
    stats["source_records"] += 1
    message = record.get("message")
    record_type = record.get("type")

    if record_type == "assistant" and isinstance(message, dict) \
            and message.get("role") == "assistant":
        stats["assistant_records"] += 1
        message_id = message.get("id")
        if buffer is not None and buffer["message_id"] != message_id:
            flush_assistant()
        if buffer is None:
            buffer = {"message_id": message_id, "text_parts": [],
                      "tool_calls": [], "source_lines": [], "block_types": []}
        buffer["source_lines"].append(line_number)
        for block in message.get("content") or []:
            block_type = block.get("type")
            buffer["block_types"].append(block_type)
            if block_type == "text":
                buffer["text_parts"].append(block.get("text") or "")
            elif block_type == "tool_use":
                name = block.get("name") or ""
                tool_names.add(name)
                buffer["tool_calls"].append({
                    "id": block.get("id"), "type": "function",
                    "function": {
                        "name": name,
                        "arguments": json.dumps(block.get("input") or {}, ensure_ascii=False),
                    },
                })
            elif block_type in {"thinking", "redacted_thinking"}:
                stats["dropped_thinking_blocks"] += 1
        continue

    flush_assistant()
    if record_type == "user" and isinstance(message, dict) \
            and message.get("role") == "user":
        content = message.get("content")
        if isinstance(content, str):
            messages.append({"role": "user", "content": content})
            provenance.append({"message_index": len(messages) - 1,
                               "source_lines": [line_number], "kind": "user_string"})
            stats["user_string_messages"] += 1
        elif isinstance(content, list):
            for block in content:
                if block.get("type") == "tool_result":
                    messages.append({
                        "role": "tool",
                        "tool_call_id": block.get("tool_use_id"),
                        "content": content_string(block.get("content")),
                    })
                    provenance.append({"message_index": len(messages) - 1,
                                       "source_lines": [line_number], "kind": "tool_result"})
                    stats["tool_results"] += 1
                elif block.get("type") == "text":
                    messages.append({"role": "user", "content": block.get("text") or ""})
                    provenance.append({"message_index": len(messages) - 1,
                                       "source_lines": [line_number], "kind": "user_text_block"})
    else:
        stats["dropped_bookkeeping_records"] += 1

flush_assistant()

assistant_text = "\n".join(
    message.get("content") or "" for message in messages
    if message["role"] == "assistant"
)
assert not ROLE_RE.search(assistant_text), "pre-first-fabrication role label leaked"
assert messages[-1]["role"] == "tool"
assert "life_drops= 0 hit_samples= 12" in messages[-1]["content"]
assert len({item.get("native_message_id") for item in provenance
            if item.get("native_message_id")}) == stats["assistant_native_messages"]

payload = {
    "name": "native_grouped_tail_pre1198",
    "source": str(SOURCE), "source_start": START, "source_end": END,
    "messages": messages, "provenance": provenance,
    "tool_names": sorted(tool_names),
}
path = OUT / "context_native_grouped_pre1198.json"
path.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
message_sha = hashlib.sha256(json.dumps(
    messages, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
receipt = {
    **stats,
    "messages": len(messages),
    "role_counts": {role: sum(message["role"] == role for message in messages)
                    for role in ("system", "user", "assistant", "tool")},
    "tool_names": sorted(tool_names),
    "characters": sum(len(message.get("content") or "") for message in messages),
    "message_sha256": message_sha,
    "file_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
}
(OUT / "BUILD_RECEIPT.json").write_text(
    json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8"
)
print(json.dumps(receipt, ensure_ascii=False, indent=2))
