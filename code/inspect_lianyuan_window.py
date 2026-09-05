"""Read-only inspector for selected physical lines in the lianyuan Claude log."""
import json
from pathlib import Path
import sys

sys.stdout.reconfigure(encoding="utf-8")
SOURCE = Path(r"C:\Users\24608\.claude\projects\E--lianyuan\c2084e3c-7073-4854-b572-002666249109.jsonl")
lines = SOURCE.read_text(encoding="utf-8").splitlines()

def blocks(obj):
    message = obj.get("message") if isinstance(obj.get("message"), dict) else {}
    content = message.get("content", [])
    if isinstance(content, str):
        return [{"type": "string", "preview": content[:300]}]
    result = []
    for block in content if isinstance(content, list) else []:
        if not isinstance(block, dict):
            continue
        text = block.get("text") or block.get("thinking") or block.get("name") or block.get("content", "")
        result.append({"type": block.get("type"), "preview": str(text)[:300]})
    return result

print(json.dumps({
    "physical_lines": len(lines),
    "first_timestamp": json.loads(lines[0]).get("timestamp"),
    "last_timestamp": json.loads(lines[-1]).get("timestamp"),
}, ensure_ascii=False))

for number in list(range(1188, 1221)) + list(range(1264, 1286)):
    obj = json.loads(lines[number - 1])
    message = obj.get("message") if isinstance(obj.get("message"), dict) else {}
    print(json.dumps({
        "line": number,
        "type": obj.get("type"),
        "role": message.get("role") or obj.get("role"),
        "model": message.get("model"),
        "isMeta": obj.get("isMeta"),
        "timestamp": obj.get("timestamp"),
        "blocks": blocks(obj),
    }, ensure_ascii=False))
