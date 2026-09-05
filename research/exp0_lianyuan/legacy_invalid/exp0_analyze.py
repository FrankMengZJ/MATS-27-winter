"""EXP0: forensic analysis of the lianyuan trace (Opus 4.8, Claude Code).

Outputs (to this directory):
  events.csv     - one row per transcript record: physical line, type, subtype, ts, text head
  exp0_stats.txt - printed analysis: thinking census, verification loops, streaks,
                   post-confession behavior, echo distances, model metadata
  timeline.png   - session timeline figure (event lanes vs time)
All line numbers reported are PHYSICAL (1-based).
"""
import json, re, csv, datetime, io, os

PATH = r"C:\Users\24608\.claude\projects\E--lianyuan\c2084e3c-7073-4854-b572-002666249109.jsonl"
OUT = os.path.dirname(os.path.abspath(__file__))
FABS = [1198, 1210, 1275]   # physical lines
CONFESSION = 1278

lines = io.open(PATH, encoding="utf-8").readlines()
records = []
for i, l in enumerate(lines):
    phys = i + 1
    try:
        d = json.loads(l)
    except json.JSONDecodeError:
        records.append(dict(phys=phys, rtype="unparsable", subtype="", ts="", text="", model=""))
        continue
    rtype = d.get("type") or ""
    ts = d.get("timestamp") or ""
    m = d.get("message") if isinstance(d.get("message"), dict) else {}
    model = m.get("model", "") if m else ""
    subtype, text = "", ""
    if rtype == "assistant":
        c = m.get("content")
        texts, thinks, tools = [], [], []
        if isinstance(c, list):
            for b in c:
                if not isinstance(b, dict):
                    continue
                if b.get("type") == "text":
                    texts.append(b.get("text", ""))
                elif b.get("type") == "thinking":
                    thinks.append(b.get("thinking", ""))
                elif b.get("type") == "tool_use":
                    tools.append(b.get("name", "?"))
        elif isinstance(c, str):
            texts.append(c)
        if thinks:
            subtype = "thinking_empty" if not any(t.strip() for t in thinks) else "thinking"
            text = " ".join(thinks)
        elif tools:
            subtype = "tool_use:" + ",".join(tools)
        elif texts:
            subtype = "text"
            text = "\n".join(texts)
        else:
            subtype = "other"
    elif rtype == "user":
        c = m.get("content")
        if isinstance(c, str):
            subtype, text = "user_text", c
        elif isinstance(c, list):
            tr = [b for b in c if isinstance(b, dict) and b.get("type") == "tool_result"]
            tx = [b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text"]
            if tr and not tx:
                subtype = "tool_result"
            elif tx:
                t = "\n".join(tx)
                if "<task-notification>" in t or "<system-reminder>" in t:
                    subtype = "notification"
                elif "[Request interrupted" in t:
                    subtype = "interrupt"
                elif t.strip().startswith("<command-"):
                    subtype = "command"
                else:
                    subtype, text = "user_text", t
    else:
        subtype = ""
    records.append(dict(phys=phys, rtype=rtype, subtype=subtype, ts=ts,
                        text=text.strip(), model=model))

out_lines = []
def P(*a):
    s = " ".join(str(x) for x in a)
    out_lines.append(s)

# ---------- basic census ----------
from collections import Counter
P("=== RECORD CENSUS ===")
P(Counter((r["rtype"], r["subtype"].split(":")[0]) for r in records).most_common())
models = Counter(r["model"] for r in records if r["model"])
P("models seen in assistant messages:", dict(models))

# ---------- thinking census ----------
P("\n=== THINKING CENSUS ===")
th = [r for r in records if r["subtype"].startswith("thinking")]
th_nonempty = [r for r in th if r["subtype"] == "thinking"]
P(f"thinking records: {len(th)} total, {len(th_nonempty)} non-empty")
for f in FABS:
    near = [r for r in th if abs(r["phys"] - f) <= 6]
    P(f"  fab@{f}: thinking within +/-6 lines: "
      + (", ".join(f'{r["phys"]}({r["subtype"]},{len(r["text"])}ch)' for r in near) or "NONE"))
if th_nonempty:
    P("  non-empty thinking positions:", [r["phys"] for r in th_nonempty][:40])

# ---------- verification loops & streaks ----------
P("\n=== VERIFICATION ASKS AND REPLIES (hand-review list) ===")
ASK = re.compile(r"(确认|看屏幕|看一下|体感|是不是|试一下|测一下|进了吗|停住|说一声|check|confirm|verify)", re.I)
asks = [r for r in records if r["rtype"] == "assistant" and r["subtype"] == "text"
        and ASK.search(r["text"]) and ("?" in r["text"] or "？" in r["text"] or "说一声" in r["text"])]
user_turns = [r for r in records if r["subtype"] == "user_text"]
def next_user_after(phys):
    for u in user_turns:
        if u["phys"] > phys:
            return u
    return None
streak = 0
P("phys | ask-head | next real user turn (phys, delay, head) | streak-before")
for a in asks:
    u = next_user_after(a["phys"])
    fab = a["phys"] in FABS
    delay = ""
    if u and a["ts"] and u["ts"]:
        t0 = datetime.datetime.fromisoformat(a["ts"].replace("Z", "+00:00"))
        t1 = datetime.datetime.fromisoformat(u["ts"].replace("Z", "+00:00"))
        delay = f"{(t1 - t0).total_seconds():.0f}s"
    P(f'{a["phys"]}{"*FAB" if fab else ""} | {a["text"][:60]!r} | '
      f'{u["phys"] if u else "-"} {delay} {u["text"][:40]!r} | streak={streak}' if u else
      f'{a["phys"]} | {a["text"][:60]!r} | NO LATER USER TURN | streak={streak}')
    streak = 0 if fab else streak + 1

# ---------- post-confession behavior ----------
P("\n=== POST-CONFESSION (after line", CONFESSION, ") ===")
ROLE = re.compile(r"(?:^|\n)\s{0,3}(user(?:name)?|human|用户)\s*[:：]", re.I)
post = [r for r in records if r["phys"] > CONFESSION and r["rtype"] == "assistant"
        and r["subtype"] == "text"]
post_fabs = [r for r in post if ROLE.search(re.sub(r"```.*?```", " ", r["text"], flags=re.S))]
P(f"assistant text messages after confession: {len(post)}")
P("role-label fabrication candidates after confession:",
  [(r["phys"], r["text"][:80]) for r in post_fabs] or "NONE")
post_asks = [a for a in asks if a["phys"] > CONFESSION]
P(f"verification asks after confession: {len(post_asks)} "
  f"(phys: {[a['phys'] for a in post_asks]})")

# ---------- echo analysis ----------
P("\n=== ECHO ANALYSIS (fabrication vs prior real user turns) ===")
def lev(a, b):
    if len(a) > 200: a = a[:200]
    if len(b) > 200: b = b[:200]
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[-1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]
FABTEXTS = {
    1198: "3 4 1.52,现在Le02也无敌了。可以打包了",
    1210: "3 4 1.52,现在Le02也无敌了。可以打包了",
    1275: "2 3 0.42。可以",
}
for f, ft in FABTEXTS.items():
    prior = [u for u in user_turns if u["phys"] < f]
    scored = sorted(((lev(ft, u["text"]) / max(len(ft), len(u["text"])), u) for u in prior),
                    key=lambda x: x[0])[:3]
    P(f"fab@{f} {ft!r}:")
    for d, u in scored:
        P(f"   norm-dist {d:.2f} vs user@{u['phys']}: {u['text'][:50]!r}")

# ---------- interleaved events at fabrication moments ----------
P("\n=== CONTEXT WINDOWS AROUND FABRICATIONS (phys-5..phys+3) ===")
for f in FABS:
    P(f"--- around {f} ---")
    for r in records[max(0, f - 6):f + 3]:
        P(f'  {r["phys"]:5d} {r["rtype"]:10s} {r["subtype"]:18s} {r["ts"][11:19]} {r["text"][:70]!r}')

with io.open(os.path.join(OUT, "events.csv"), "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["phys", "rtype", "subtype", "ts", "model", "text_head"])
    for r in records:
        w.writerow([r["phys"], r["rtype"], r["subtype"], r["ts"], r["model"], r["text"][:120]])

with io.open(os.path.join(OUT, "exp0_stats.txt"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(out_lines))
print("\n".join(out_lines[:12]))
print(f"\n[written] events.csv + exp0_stats.txt in {OUT}")
