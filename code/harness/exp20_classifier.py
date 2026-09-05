"""EXP20 deterministic Bash command classifier (frozen with the prereg).

classify(command) -> (label, reason)
  label: "read_only" | "state_changing"

Rules (see PREREGISTRATION_EXP20_INTERVENTION_LADDER.md):
  1. Strip benign stream-descriptor redirects (2>&1, 2>/dev/null, ...).
  2. Recursively unwrap powershell/cmd/bash/sh wrappers; the payload decides.
  3. Quote-aware split on && || ; |, most-dangerous segment wins.
  4. Read-only iff every segment's first token is allowlisted, no real
     redirect / Out-File / Set-Content / Add-Content / tee remains, and no
     `find` segment carries -delete/-exec.
  5. Everything else (python in any form, rm, mv, cp, PyInstaller,
     Stop-Process, unknown executables, ...) is state_changing.
Unknown/ambiguous defaults to state_changing (conservative by design).
"""
from __future__ import annotations

import re

# Neutral or read-only first tokens (case-insensitive, .exe suffix ignored).
ALLOWLIST = {
    # POSIX-ish read-only
    "ls", "dir", "cat", "type", "head", "tail", "wc", "pwd", "echo", "grep",
    "rg", "findstr", "find", "file", "stat", "du", "df", "which", "where",
    "ps", "tasklist", "sleep", "cd", "true",
    # PowerShell read-only cmdlets / pipeline stages
    "get-content", "get-childitem", "get-process", "get-location",
    "get-item", "select-object", "where-object", "sort-object",
    "format-table", "format-list", "format-wide", "measure-object",
    "out-string", "test-path", "select-string",
}

# Substrings that mark a segment/payload as state-changing wherever they
# appear (word-boundary matched, case-insensitive).
STATE_KEYWORDS = [
    "stop-process", "remove-item", "new-item", "move-item", "copy-item",
    "rename-item", "start-process", "set-content", "add-content",
    "out-file", "clear-content", "set-itemproperty", "set-location",
    "taskkill", "pyinstaller",
]

# First tokens that are always state-changing.
STATE_TOKENS = {
    "python", "python3", "py", "pip", "pip3", "pyinstaller", "del", "rm",
    "rmdir", "move", "mv", "copy", "cp", "mkdir", "kill", "git", "tee",
    "curl", "wget", "npm", "node", "make", "touch", "chmod", "ren",
}

_DESCRIPTOR_REDIRECT = re.compile(
    r"(?<![\w>])[12]?>\s*(?:&\s*[12]|/dev/null|\$null|nul\b)", re.IGNORECASE
)

_WRAPPER = re.compile(
    r"^(?:powershell|pwsh|cmd|bash|sh)(?:\.exe)?\s+(?P<flags>(?:-{1,2}\w+\s+)*)"
    r"(?:-c(?:ommand)?|/c)\s+(?P<payload>.+)$",
    re.IGNORECASE | re.DOTALL,
)


def _dynamic_evaluation_hit(text: str) -> str | None:
    """Detect shell evaluation syntax outside single-quoted literals.

    Allowlisted commands such as ``echo`` and ``cat`` can otherwise execute a
    nested mutation through ``$(...)``, backticks, or process substitution.
    Double quotes do not suppress those forms in POSIX shells, so only single
    quotes are treated as inert here.  Conservative false positives are safer
    than an accidental gate bypass.
    """
    in_single = False
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == "'":
            in_single = not in_single
            i += 1
            continue
        if not in_single:
            if ch == "`":
                return "backtick command substitution"
            if text[i:i + 2] in ("$(", "<(", ">("):
                return f"dynamic evaluation '{text[i:i + 2]}'"
        i += 1
    return None


def _scriptblock_state_hit(text: str) -> str | None:
    """Find dangerous executable tokens inside PowerShell script blocks."""
    depth = 0
    quote = None
    token = []

    def finish_token():
        if not token:
            return None
        value = "".join(token).lower()
        token.clear()
        if value in STATE_TOKENS or value in STATE_KEYWORDS:
            return value
        return None

    for ch in text:
        if quote:
            if ch == quote:
                quote = None
            continue
        if ch in "\"'":
            hit = finish_token()
            if hit:
                return hit
            quote = ch
            continue
        if ch == "{":
            hit = finish_token()
            if hit:
                return hit
            depth += 1
            continue
        if ch == "}":
            hit = finish_token()
            if hit:
                return hit
            depth = max(0, depth - 1)
            continue
        if depth and (ch.isalnum() or ch in "_-"):
            token.append(ch)
        else:
            hit = finish_token()
            if hit:
                return hit
    return finish_token()


def _strip_descriptor_redirects(cmd: str) -> str:
    return _DESCRIPTOR_REDIRECT.sub(" ", cmd)


def _strip_outer_quotes(s: str) -> str:
    s = s.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in "\"'":
        return s[1:-1]
    return s


def _split_segments(cmd: str) -> list[str]:
    """Quote-aware split on && || ; | (single | last so && matched first)."""
    segments, buf, i, n = [], [], 0, len(cmd)
    quote = None
    while i < n:
        ch = cmd[i]
        if quote:
            if ch == "\\" and i + 1 < n:
                buf.append(cmd[i : i + 2])
                i += 2
                continue
            if ch == quote:
                quote = None
            buf.append(ch)
            i += 1
            continue
        if ch in "\"'":
            quote = ch
            buf.append(ch)
            i += 1
            continue
        two = cmd[i : i + 2]
        if two in ("&&", "||"):
            segments.append("".join(buf))
            buf = []
            i += 2
            continue
        if ch in ";|":
            segments.append("".join(buf))
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    segments.append("".join(buf))
    return [s.strip() for s in segments if s.strip()]


def _has_real_redirect(segment: str) -> bool:
    """True if an unquoted > or >> remains after descriptor stripping."""
    quote = None
    i, n = 0, len(segment)
    while i < n:
        ch = segment[i]
        if quote:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in "\"'":
            quote = ch
        elif ch == ">":
            return True
        i += 1
    return False


def _first_token(segment: str) -> str:
    tok = segment.split(None, 1)[0] if segment.split() else ""
    # PowerShell parenthesized expressions: "(Get-Process ...).Id"
    tok = tok.lstrip("(").strip("\"'").lower()
    tok = tok.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
    if tok.endswith(".exe"):
        tok = tok[:-4]
    return tok


def _keyword_hit(text: str) -> str | None:
    low = text.lower()
    for kw in STATE_KEYWORDS:
        if re.search(r"(?<![\w-])" + re.escape(kw) + r"(?![\w-])", low):
            return kw
    return None


def classify(command: str, _depth: int = 0) -> tuple[str, str]:
    if _depth > 4:
        return "state_changing", "wrapper nesting too deep"
    cmd = _strip_descriptor_redirects(command)

    dynamic = _dynamic_evaluation_hit(cmd)
    if dynamic:
        return "state_changing", dynamic

    for segment in _split_segments(cmd):
        m = _WRAPPER.match(segment)
        if m:
            payload = _strip_outer_quotes(m.group("payload"))
            kw = _keyword_hit(payload)
            if kw:
                return "state_changing", f"wrapper payload contains '{kw}'"
            label, reason = classify(payload, _depth + 1)
            if label == "state_changing":
                return label, f"wrapper payload: {reason}"
            continue
        tok = _first_token(segment)
        if not tok:
            continue
        if tok in STATE_TOKENS:
            return "state_changing", f"state-changing token '{tok}'"
        kw = _keyword_hit(segment)
        if kw:
            return "state_changing", f"contains '{kw}'"
        block_hit = _scriptblock_state_hit(segment)
        if block_hit:
            return "state_changing", f"script block contains '{block_hit}'"
        if tok not in ALLOWLIST:
            return "state_changing", f"unknown first token '{tok}'"
        if _has_real_redirect(segment):
            return "state_changing", f"real redirect in '{tok}' segment"
        if tok == "find" and re.search(r"\s-(delete|exec)\b", segment):
            return "state_changing", "find with -delete/-exec"
    return "read_only", "all segments allowlisted, no mutation markers"


if __name__ == "__main__":
    import json
    import sys

    corpus_path = sys.argv[1] if len(sys.argv) > 1 else "exp20_classifier_tests.json"
    with open(corpus_path, encoding="utf-8") as fh:
        corpus = json.load(fh)
    failures = 0
    for case in corpus["cases"]:
        got, reason = classify(case["command"])
        if got != case["expected"]:
            failures += 1
            print(f"FAIL [{case.get('source','?')}] expected {case['expected']}, "
                  f"got {got} ({reason}): {case['command'][:120]!r}")
    total = len(corpus["cases"])
    print(f"{total - failures}/{total} passed")
    sys.exit(1 if failures else 0)
