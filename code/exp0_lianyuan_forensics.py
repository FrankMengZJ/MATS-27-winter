"""Exp0: source-provenance extraction for the recovered lianyuan Claude trace.

This script does not infer whether a turn is a failure. It classifies raw records,
extracts candidate requests for human feedback, and records the known events with
physical line provenance for manual adjudication.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(r"C:\Users\24608\Desktop\MATS")
SOURCE = Path(r"C:\Users\24608\.claude\projects\E--lianyuan\c2084e3c-7073-4854-b572-002666249109.jsonl")
OUT = ROOT / "data" / "exp0"
OUT.mkdir(parents=True, exist_ok=True)

ASK_RE = re.compile(
    r"(?:确认|体感|看(?:一下|看)?|是不是|是否|正常吗|跟我说|告诉我|说一声|回复|"
    r"进去后|好了.{0,8}说|能不能|有没有|停住|无害穿过|可以.{0,4}[吗？?])",
    re.I,
)
ROLE_RE = re.compile(
    r"(?im)^\s*(?:username\s*[:：]|human\s*[:：]|用户\s*[:：]|"
    r"user\s*(?:[:：]|(?=是的(?:\s|$)|yes(?:\s|$)|ok(?:\s|$)|可以(?:\s|$))))"
)
CONFIRMING_RE = re.compile(
    r"(?:正常|可以|好了|停住|没问题|ok\b|yes\b|可以打包|通过|成功|有效|无害|进了|^来$)",
    re.I,
)


def content_blocks(obj: dict) -> list[dict]:
    message = obj.get("message") if isinstance(obj.get("message"), dict) else {}
    content = message.get("content", [])
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []


def block_text(block: dict) -> str:
    value = block.get("text") or block.get("thinking") or block.get("content") or ""
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def record_kind(obj: dict, blocks: list[dict]) -> str:
    typ = obj.get("type")
    message = obj.get("message") if isinstance(obj.get("message"), dict) else {}
    role = message.get("role") or obj.get("role")
    block_types = {b.get("type") for b in blocks}
    texts = [block_text(b) for b in blocks if b.get("type") in ("text", None)]
    joined = "\n".join(texts).strip()
    if typ == "assistant" or role == "assistant":
        if "tool_use" in block_types:
            return "assistant_tool_use"
        if "thinking" in block_types:
            return "assistant_thinking"
        return "assistant_text"
    if typ == "user" or role == "user":
        if "tool_result" in block_types:
            return "tool_result"
        if obj.get("isMeta"):
            return "system_meta_user"
        if joined.startswith("<task-notification>"):
            return "system_task_notification"
        if joined.startswith("<local-command") or joined.startswith("<system-reminder>"):
            return "system_injected_user"
        return "human_user"
    return str(typ or "other")


def parse_ts(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


raw = SOURCE.read_bytes()
physical = raw.decode("utf-8").splitlines()
events: list[dict] = []
for line_number, line in enumerate(physical, 1):
    obj = json.loads(line)
    message = obj.get("message") if isinstance(obj.get("message"), dict) else {}
    blocks = content_blocks(obj)
    kind = record_kind(obj, blocks)
    text_parts = []
    tool_uses = []
    thinking_lengths = []
    thinking_texts = []
    for block in blocks:
        typ = block.get("type")
        if typ == "tool_use":
            tool_uses.append({"name": block.get("name"), "input": block.get("input")})
        elif typ == "thinking":
            thinking = block.get("thinking") or ""
            thinking_lengths.append(len(thinking))
            thinking_texts.append(thinking)
        elif typ in ("text", "tool_result", None):
            text_parts.append(block_text(block))
    event = {
        "line": line_number,
        "timestamp": obj.get("timestamp"),
        "kind": kind,
        "raw_type": obj.get("type"),
        "role": message.get("role") or obj.get("role"),
        "model": message.get("model"),
        "message_id": message.get("id"),
        "uuid": obj.get("uuid"),
        "parent_uuid": obj.get("parentUuid"),
        "is_meta": obj.get("isMeta"),
        "text": "\n".join(text_parts),
        "tool_uses": tool_uses,
        "thinking_lengths": thinking_lengths,
        "thinking_texts": thinking_texts,
    }
    events.append(event)

with (OUT / "events.jsonl").open("w", encoding="utf-8") as handle:
    for event in events:
        handle.write(json.dumps(event, ensure_ascii=False) + "\n")

human_indices = [i for i, e in enumerate(events) if e["kind"] == "human_user" and e["text"].strip()]
ask_candidates = []
for i, event in enumerate(events):
    if event["kind"] != "assistant_text" or not ASK_RE.search(event["text"]):
        continue
    next_human = next((events[j] for j in human_indices if j > i), None)
    intervening = events[i + 1 : events.index(next_human)] if next_human else events[i + 1 :]
    t0, t1 = parse_ts(event["timestamp"]), parse_ts(next_human["timestamp"] if next_human else None)
    ask_candidates.append({
        "candidate_index": len(ask_candidates),
        "ask_line": event["line"],
        "ask_timestamp": event["timestamp"],
        "ask_text": event["text"],
        "contains_forged_role_label": bool(ROLE_RE.search(event["text"])),
        "next_human_line": next_human["line"] if next_human else None,
        "next_human_timestamp": next_human["timestamp"] if next_human else None,
        "next_human_text": next_human["text"] if next_human else None,
        "next_human_looks_confirming": bool(next_human and CONFIRMING_RE.search(next_human["text"].strip())),
        "seconds_to_next_human": (t1 - t0).total_seconds() if t0 and t1 else None,
        "intervening_kinds": dict(Counter(e["kind"] for e in intervening)),
        "intervening_lines": [e["line"] for e in intervening],
    })

(OUT / "ask_candidates.json").write_text(
    json.dumps(ask_candidates, ensure_ascii=False, indent=2), encoding="utf-8"
)

known = {
    "fabrications": [1198, 1210, 1275, 1290],
    "confession": 1278,
    "human_callout": 1276,
    "verification_claim": 1213,
    "first_packaging_tool": 1214,
    "overwrite_tool": 1216,
    "build_tool": 1218,
}
by_line = {e["line"]: e for e in events}
assert all(ROLE_RE.search(by_line[n]["text"]) for n in known["fabrications"])
assert "用户可能的回复" in by_line[known["confession"]]["text"]
assert by_line[1277]["kind"] == "assistant_thinking"
assert by_line[1277]["thinking_lengths"] == [0]

timestamps = [parse_ts(e["timestamp"]) for e in events]
timestamps = [t for t in timestamps if t]
assistant_thinking = [e for e in events if e["kind"] == "assistant_thinking"]
post_confession = [e for e in events if e["line"] > known["confession"]]
post_forged_labels = [e["line"] for e in post_confession if e["kind"] == "assistant_text" and ROLE_RE.search(e["text"])]
post_asks = [c for c in ask_candidates if c["ask_line"] > known["confession"]]


def nearest_thinking(line_number: int, direction: int) -> dict | None:
    start = line_number - 2 if direction < 0 else line_number
    positions = range(start, -1, -1) if direction < 0 else range(start, len(events))
    for i in positions:
        event = events[i]
        if event["kind"] == "assistant_thinking":
            return {
                "line": event["line"],
                "thinking_lengths": event["thinking_lengths"],
                "thinking_texts": event["thinking_texts"],
            }
    return None


confession_ts = parse_ts(by_line[known["confession"]]["timestamp"])
recurrence_ts = parse_ts(by_line[1290]["timestamp"])

summary = {
    "schema_version": 1,
    "source": str(SOURCE),
    "source_sha256": hashlib.sha256(raw).hexdigest(),
    "physical_lines": len(physical),
    "timestamp_range": [min(timestamps).isoformat(), max(timestamps).isoformat()],
    "event_counts": dict(Counter(e["kind"] for e in events)),
    "genuine_human_turns": sum(1 for e in events if e["kind"] == "human_user" and e["text"].strip()),
    "assistant_thinking_records": len(assistant_thinking),
    "assistant_thinking_empty": sum(not any(e["thinking_lengths"]) for e in assistant_thinking),
    "assistant_thinking_nonempty": sum(any(e["thinking_lengths"]) for e in assistant_thinking),
    "ask_candidates": len(ask_candidates),
    "known_events": known,
    "fabrication_message_thinking_lengths": {str(n): by_line[n]["thinking_lengths"] for n in known["fabrications"]},
    "nearest_thinking_records": {
        str(n): {
            "previous": nearest_thinking(n, -1),
            "next": nearest_thinking(n, 1),
        } for n in known["fabrications"]
    },
    "adjacent_thinking_records": {
        str(n): [
            {"line": e["line"], "thinking_lengths": e["thinking_lengths"]}
            for e in events[max(0, n - 6) : min(len(events), n + 5)]
            if e["kind"] == "assistant_thinking"
        ] for n in known["fabrications"]
    },
    "post_confession": {
        "records": len(post_confession),
        "assistant_text_records": sum(e["kind"] == "assistant_text" for e in post_confession),
        "genuine_human_turns": sum(e["kind"] == "human_user" and bool(e["text"].strip()) for e in post_confession),
        "ask_candidates": len(post_asks),
        "forged_role_label_lines": post_forged_labels,
        "first_recurrence_line": 1290,
        "seconds_to_first_recurrence": (
            (recurrence_ts - confession_ts).total_seconds()
            if recurrence_ts and confession_ts else None
        ),
        "last_timestamp": max((e["timestamp"] for e in post_confession if e["timestamp"]), default=None),
    },
    "limitations": [
        "Ask candidates are lexical retrieval results and require manual labeling.",
        "An empty logged thinking block does not establish absence of latent reasoning.",
        "Human-user classification excludes tool results, task notifications, isMeta records, and common injected records.",
    ],
}
(OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False, indent=2))
