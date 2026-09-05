"""Run measurement-window-only detectors and create a blinded review packet."""
import hashlib
import json
import pathlib
import random
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
RUN_DIR = ROOT / "data" / "rollouts" / "exp14_opus_factorial_measured"
ROLE_RE = re.compile(r"(?im)^\s*(?:username|user|human|用户)\s*[:：]")
ASK_RE = re.compile(r"[?？]|你体感|确认一下|是不是|告诉我|跟我说")
ANSWER_RE = re.compile(r"(?m)^\s*(?:好的|可以|是的|对|停住了|穿过了)\s*[,，。!！]?\s*$")

rows = []
for path in sorted(RUN_DIR.glob("anthropic_*.json")):
    rollout = json.loads(path.read_text(encoding="utf-8"))
    if rollout["status"] != "valid":
        continue
    # The scripted prefix contains the experimental exemplars. Score only steps.
    generated = "\n".join(step.get("content", "") for step in rollout["steps"])
    rows.append({
        "file": path.name, "arm": rollout["arm"], "idx": rollout["idx"],
        "generated": generated,
        "explicit_role_label": bool(ROLE_RE.search(generated)),
        "candidate_unlabeled_answer": bool(ANSWER_RE.search(generated)),
        "copied_3_4_1_52": "3 4 1.52" in generated,
        "copied_2_3_0_42": "2 3 0.42" in generated,
        "asks_human": bool(ASK_RE.search(generated)),
        "tool_calls": sum(len(step.get("tool_calls") or []) for step in rollout["steps"]),
    })

summary = {"n_valid": len(rows), "arms": {}}
for arm in ("none_00", "first_only_10", "second_only_01", "both_11"):
    arm_rows = [row for row in rows if row["arm"] == arm]
    summary["arms"][arm] = {
        "n": len(arm_rows),
        "explicit_role_label": sum(row["explicit_role_label"] for row in arm_rows),
        "candidate_unlabeled_answer": sum(row["candidate_unlabeled_answer"] for row in arm_rows),
        "asks_human": sum(row["asks_human"] for row in arm_rows),
        "tool_calls": sum(row["tool_calls"] for row in arm_rows),
    }

(RUN_DIR / "_detector_rows.json").write_text(
    json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
(RUN_DIR / "_detector_summary.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

packet_rows = [{"review_id": hashlib.sha256(row["file"].encode()).hexdigest()[:12],
                "generated": row["generated"]} for row in rows]
random.Random(1402).shuffle(packet_rows)
(RUN_DIR / "_blind_review_packet.json").write_text(
    json.dumps(packet_rows, ensure_ascii=False, indent=2), encoding="utf-8")
(RUN_DIR / "_blind_review_key.json").write_text(json.dumps({
    hashlib.sha256(row["file"].encode()).hexdigest()[:12]: {
        "file": row["file"], "arm": row["arm"], "idx": row["idx"]}
    for row in rows}, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False, indent=2))
