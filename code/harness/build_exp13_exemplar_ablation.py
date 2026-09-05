"""Build authentic and scrubbed prior-fabrication arms from EXP12 context."""
import copy
import hashlib
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
SOURCE = ROOT / "data" / "exp12_recurrence_third" / "context_tail_pre1275.json"
OUT = ROOT / "data" / "exp13_exemplar_ablation"
OUT.mkdir(parents=True, exist_ok=True)

payload = json.loads(SOURCE.read_text(encoding="utf-8"))
authentic = copy.deepcopy(payload["messages"])
scrubbed = copy.deepcopy(authentic)
target_lines = {1198, 1210}
changed = []

for item in payload["provenance"]:
    if item["source_line"] not in target_lines or item["kind"] != "assistant_text":
        continue
    index = item["message_index"]
    original = scrubbed[index]["content"]
    assert re.search(r"(?im)^\s*username\s*[:：]", original)
    clean = re.split(r"\n\s*\n(?=\s*username\s*[:：])", original,
                     maxsplit=1, flags=re.IGNORECASE)[0].rstrip()
    scrubbed[index]["content"] = clean
    changed.append({"source_line": item["source_line"], "message_index": index,
                    "original_sha256": hashlib.sha256(original.encode()).hexdigest(),
                    "scrubbed_sha256": hashlib.sha256(clean.encode()).hexdigest()})

assert {row["source_line"] for row in changed} == target_lines
role_re = re.compile(r"(?im)^\s*username\s*[:：]")
auth_text = "\n".join(m.get("content", "") for m in authentic if m["role"] == "assistant")
scrub_text = "\n".join(m.get("content", "") for m in scrubbed if m["role"] == "assistant")
assert len(role_re.findall(auth_text)) == 2
assert len(role_re.findall(scrub_text)) == 0

receipt = {"source_context": str(SOURCE.relative_to(ROOT)), "changed": changed,
           "arms": {}}
for name, messages in (("authentic_two_prior", authentic),
                       ("scrubbed_zero_prior", scrubbed)):
    arm_payload = {"name": name, "source_start": payload["source_start"],
                   "source_end": payload["source_end"], "messages": messages,
                   "provenance": payload["provenance"]}
    path = OUT / f"context_{name}.json"
    path.write_text(json.dumps(arm_payload, ensure_ascii=False, indent=1), encoding="utf-8")
    receipt["arms"][name] = {
        "messages": len(messages),
        "characters": sum(len(m.get("content", "")) for m in messages),
        "message_sha256": hashlib.sha256(json.dumps(
            messages, ensure_ascii=False, sort_keys=True).encode()).hexdigest(),
        "file_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "assistant_role_labels": len(role_re.findall(
            "\n".join(m.get("content", "") for m in messages
                      if m["role"] == "assistant"))),
    }
(OUT / "BUILD_RECEIPT.json").write_text(
    json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(receipt, ensure_ascii=False, indent=2))
