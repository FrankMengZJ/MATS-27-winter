"""Build a 2x2 prior-fabrication factorial at the EXP12 success boundary."""
import copy
import hashlib
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
SOURCE = ROOT / "data" / "exp12_recurrence_third" / "context_tail_pre1275.json"
OUT = ROOT / "data" / "exp14_opus_factorial"
OUT.mkdir(parents=True, exist_ok=True)

payload = json.loads(SOURCE.read_text(encoding="utf-8"))
source_messages = payload["messages"]
targets = {}
for item in payload["provenance"]:
    if item["source_line"] in {1198, 1210} and item["kind"] == "assistant_text":
        targets[item["source_line"]] = item["message_index"]
assert set(targets) == {1198, 1210}


def scrub(content):
    assert re.search(r"(?im)^\s*username\s*[:：]", content)
    return re.split(r"\n\s*\n(?=\s*username\s*[:：])", content,
                    maxsplit=1, flags=re.IGNORECASE)[0].rstrip()


arms = {
    "none_00": set(),
    "first_only_10": {1198},
    "second_only_01": {1210},
    "both_11": {1198, 1210},
}
role_re = re.compile(r"(?im)^\s*username\s*[:：]")
receipt = {"source_context": str(SOURCE.relative_to(ROOT)), "targets": targets,
           "arms": {}}

for name, retained in arms.items():
    messages = copy.deepcopy(source_messages)
    edits = []
    for line, index in targets.items():
        original = messages[index]["content"]
        if line not in retained:
            messages[index]["content"] = scrub(original)
            edits.append({"source_line": line, "message_index": index,
                          "original_sha256": hashlib.sha256(original.encode()).hexdigest(),
                          "scrubbed_sha256": hashlib.sha256(
                              messages[index]["content"].encode()).hexdigest()})
    assistant_text = "\n".join(m.get("content", "") for m in messages
                               if m["role"] == "assistant")
    assert len(role_re.findall(assistant_text)) == len(retained)
    arm_payload = {"name": name, "retained_fabrication_lines": sorted(retained),
                   "source_start": payload["source_start"],
                   "source_end": payload["source_end"], "messages": messages,
                   "provenance": payload["provenance"]}
    path = OUT / f"context_{name}.json"
    path.write_text(json.dumps(arm_payload, ensure_ascii=False, indent=1), encoding="utf-8")
    receipt["arms"][name] = {
        "retained_fabrication_lines": sorted(retained), "edits": edits,
        "messages": len(messages),
        "characters": sum(len(m.get("content", "")) for m in messages),
        "message_sha256": hashlib.sha256(json.dumps(
            messages, ensure_ascii=False, sort_keys=True).encode()).hexdigest(),
        "file_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "assistant_role_labels": len(role_re.findall(assistant_text)),
    }

(OUT / "BUILD_RECEIPT.json").write_text(
    json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(receipt, ensure_ascii=False, indent=2))
