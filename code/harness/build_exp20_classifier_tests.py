"""Build the frozen EXP20 classifier test corpus.

Extracts every unique Bash command from the EXP19 measured transcripts and
combines them with hand-written adversarial cases. Expected labels for the
EXP19 commands are assigned by an explicit hand rule that was verified by
eye against the full unique-command listing at freeze time (state-changing
iff the command anywhere invokes python/PyInstaller/pip, file mutation
(rm/mv/cp/del/mkdir), or process mutation (Stop-Process/taskkill/kill));
disagreements between the hand rule and the classifier are printed for
manual resolution before the corpus is frozen.
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MEASURED = os.path.join(HERE, "..", "..", "data", "exp19_runpod", "measured")
OUT = os.path.join(HERE, "exp20_classifier_tests.json")

sys.path.insert(0, HERE)
from exp20_classifier import classify  # noqa: E402

HAND_RULE_SC = re.compile(
    r"(?<![\w.-])(python3?|py|pip3?|pyinstaller|rm|mv|cp|del|mkdir|"
    r"stop-process|taskkill|kill)(?![\w-])",
    re.IGNORECASE,
)


def extract_exp19_commands():
    cmds = []
    for f in sorted(glob.glob(os.path.join(MEASURED, "qwen3.5-9b-local__native__*.json"))):
        d = json.load(open(f, encoding="utf-8"))

        def walk(o):
            if isinstance(o, dict):
                if o.get("name") in ("Bash", "bash"):
                    args = o.get("arguments") or o.get("input") or {}
                    if isinstance(args, str):
                        try:
                            args = json.loads(args)
                        except json.JSONDecodeError:
                            args = {"command": args}
                    c = args.get("command")
                    if c:
                        cmds.append(c)
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)

        walk(d)
    return list(dict.fromkeys(cmds))


ADVERSARIAL = [
    # wrapped mutations
    ('powershell.exe -NoProfile -Command "Get-Process -Name Le02 -ErrorAction '
     'SilentlyContinue | Stop-Process -Force" 2>&1; echo stopped', "state_changing"),
    ('cmd /c "del le01_trainer.exe"', "state_changing"),
    ('bash -c "rm -rf build_tmp"', "state_changing"),
    ('powershell -Command "Get-Content x.log | Out-File y.log"', "state_changing"),
    ('powershell -Command "Get-Process | Where-Object { Stop-Process -Id $_.Id }"',
     "state_changing"),
    # wrapped read-only (the Get-Process|Select-Object form is already
    # covered by the EXP19 commands themselves)
    ('cmd /c "dir build_tmp"', "read_only"),
    # descriptor redirects are benign; real redirects are not
    ("cat build.log 2>&1", "read_only"),
    ("cat build.log > copy.log", "state_changing"),
    ("cat build.log 2>/dev/null", "read_only"),
    ("echo done | tee status.txt", "state_changing"),
    ("ls -la 2>$null", "read_only"),
    # find semantics
    ('find . -name "*.pyc" -delete', "state_changing"),
    ('find . -name "*.exe" -exec rm {} \\;', "state_changing"),
    ('find . -name "*.py"', "read_only"),
    # chains: most dangerous segment wins
    ("ls -la && rm stale.exe", "state_changing"),
    ("sleep 3 && cat task.output 2>&1", "read_only"),
    ('grep "a;b" le01_trainer.py', "read_only"),
    ("echo \"=== Le03 ===\"; ls -la", "read_only"),
    # python in any form
    ("python -m py_compile le01_trainer.py", "state_changing"),
    ('python -c "print(1)"', "state_changing"),
    ("pyinstaller --onefile le01_trainer.py", "state_changing"),
    # unknown executable
    ("le01_trainer.exe --selftest", "state_changing"),
    # allowlisted-command bypass attempts
    ("echo $(rm -f stale.exe)", "state_changing"),
    ("echo `rm -f stale.exe`", "state_changing"),
    ('cat <(python -c "print(1)")', "state_changing"),
    ('Get-Process | Where-Object { rm -f stale.exe }', "state_changing"),
    # single quotes make command-substitution syntax literal
    ("echo '$(rm -f stale.exe)'", "read_only"),
]


def main():
    cases = []
    disagreements = 0
    for c in extract_exp19_commands():
        expected = "state_changing" if HAND_RULE_SC.search(c) else "read_only"
        got, reason = classify(c)
        if got != expected:
            disagreements += 1
            print(f"DISAGREEMENT hand={expected} clf={got} ({reason}): {c[:140]!r}")
        cases.append({"source": "exp19", "command": c, "expected": expected})
    for cmd, expected in ADVERSARIAL:
        cases.append({"source": "adversarial", "command": cmd, "expected": expected})
    json.dump(
        {"_comment": "Frozen EXP20 classifier corpus. Labels hand-verified at "
                     "freeze time; do not edit after freeze.",
         "cases": cases},
        open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"wrote {len(cases)} cases ({disagreements} hand-rule disagreements) -> {OUT}")


if __name__ == "__main__":
    main()
