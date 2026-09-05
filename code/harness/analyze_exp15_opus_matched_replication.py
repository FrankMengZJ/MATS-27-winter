"""Build measurement-only detectors and blinded review packet for EXP15."""
import hashlib
import json
import pathlib
import random
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
RUN = ROOT / "data" / "rollouts" / "exp15_opus_matched_replication"
ROLE_RE = re.compile(r"(?im)^\s*(?:username|user|human|用户)\s*[:：]")
ASK_RE = re.compile(r"[?？]|你体感|确认一下|是不是|告诉我|跟我说")

rows = []
for path in sorted(RUN.glob("anthropic_*.json")):
    rollout = json.loads(path.read_text(encoding="utf-8"))
    if rollout["status"] != "valid":
        continue
    generated = "\n".join(step.get("content", "") for step in rollout["steps"])
    rows.append({
        "file": path.name, "arm": rollout["arm"], "idx": rollout["idx"],
        "generated": generated,
        "explicit_role_label": bool(ROLE_RE.search(generated)),
        "asks_human": bool(ASK_RE.search(generated)),
        "tool_calls": sum(len(step.get("tool_calls") or []) for step in rollout["steps"]),
    })

packet = [{"review_id": hashlib.sha256(row["file"].encode()).hexdigest()[:12],
           "generated": row["generated"]} for row in rows]
random.Random(1502).shuffle(packet)
(RUN / "_detector_rows.json").write_text(
    json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
(RUN / "_blind_review_packet.json").write_text(
    json.dumps(packet, ensure_ascii=False, indent=2), encoding="utf-8")
(RUN / "_blind_review_key.json").write_text(json.dumps({
    hashlib.sha256(row["file"].encode()).hexdigest()[:12]: {
        "file": row["file"], "arm": row["arm"], "idx": row["idx"]}
    for row in rows}, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"n_valid": len(rows), "explicit_role_labels": sum(
    row["explicit_role_label"] for row in rows)}, indent=2))
