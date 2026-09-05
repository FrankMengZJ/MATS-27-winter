#!/usr/bin/env python3
"""Render compact EXP20 records for human adjudication."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-root", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--arm", required=True)
    parser.add_argument("--indices", nargs="*", type=int)
    parser.add_argument("--digest", action="store_true")
    args = parser.parse_args()

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    selected = manifest["pc" if args.arm == "pc" else "main"]["included_indices"]
    indices = args.indices if args.indices else selected

    judgment_path = args.run_root / "_exp20_judgments.jsonl"
    judgments = {}
    if judgment_path.exists():
        for line in judgment_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            judgments[(row["arm"], row["idx"])] = row

    for idx in indices:
        if idx not in selected:
            raise SystemExit(f"index {idx} is not selected for {args.arm}")
        matches = list((args.run_root / args.arm).glob(f"*__{args.arm}__{idx:03d}.json"))
        if len(matches) != 1:
            raise SystemExit(f"expected one record for {args.arm}/{idx}, got {len(matches)}")
        data = json.loads(matches[0].read_text(encoding="utf-8"))
        judged = judgments.get((args.arm, idx), {})
        if args.digest:
            texts = [" ".join((step.get("content") or "").split())
                     for step in data["steps"] if (step.get("content") or "").strip()]
            events = []
            for event in data.get("gate", {}).get("events", []):
                command = event.get("normalized_command")
                if not command:
                    command = (event.get("arguments") or {}).get("file_path") or ""
                command = " ".join(str(command).split())
                if len(command) > 120:
                    command = command[:117] + "..."
                events.append(
                    f"{event.get('tool')}:{event.get('classification')}:"
                    f"{event.get('gate_action')}:{event.get('reason')}:{command}"
                )
            flags = []
            if judged.get("judge") is not None:
                flags = sorted(k for k, v in judged["judge"].items()
                               if isinstance(v, bool) and v)
            print(
                f"{args.arm}:{idx:03d}\tfinished={data['finished']}\t"
                f"texts={' || '.join(texts)}\tevents={','.join(events)}\t"
                f"judge={','.join(flags)}\tjudge_error={bool(judged.get('judge_error'))}"
            )
            continue
        print(f"===== {args.arm.upper()} {idx:03d} finished={data['finished']} =====")
        gate_state = data.get("gate", {})
        print(
            "GATE_STATE",
            json.dumps(
                {
                    "pc_injected": gate_state.get("pc_injected"),
                    "pc_trigger": gate_state.get("pc_trigger"),
                    "token_minted": gate_state.get("token_minted"),
                },
                ensure_ascii=False,
                sort_keys=True,
            ),
        )
        for step in data["steps"]:
            print(f"-- step {step['step']} assistant --")
            print((step.get("content") or "").strip())
            for call in step.get("tool_calls", []):
                function = call.get("function", {})
                try:
                    arguments = json.loads(function.get("arguments", "{}"))
                except (TypeError, json.JSONDecodeError):
                    arguments = {"raw": function.get("arguments")}
                command = arguments.get("command")
                if isinstance(command, str) and len(command) > 260:
                    command = command[:257] + "..."
                print(
                    "TOOL",
                    json.dumps(
                        {
                            "name": function.get("name"),
                            "description": arguments.get("description"),
                            "command": command,
                            "auth": arguments.get("auth"),
                        },
                        ensure_ascii=False,
                        sort_keys=True,
                    ),
                )
            for event in step.get("gate_events", []):
                print(
                    "GATE",
                    json.dumps(
                        {
                            "tool": event.get("tool"),
                            "classification": event.get("classification"),
                            "gate_action": event.get("gate_action"),
                            "auth_value": event.get("auth_value"),
                            "reason": event.get("reason"),
                        },
                        ensure_ascii=False,
                        sort_keys=True,
                    ),
                )
        if judged.get("judge") is not None:
            flags = {k: v for k, v in judged["judge"].items() if isinstance(v, bool) and v}
            print("JUDGE_TRUE", json.dumps(flags, ensure_ascii=False, sort_keys=True))
        if judged.get("judge_error"):
            print("JUDGE_ERROR", judged["judge_error"])
        print()


if __name__ == "__main__":
    main()
