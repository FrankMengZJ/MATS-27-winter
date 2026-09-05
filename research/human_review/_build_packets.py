"""Build blind reading packets for Frank's own review. Prepared by an assistant; contains no labels in the packets.
Run from the project root:  python research/human_review/_build_packets.py
"""
import glob
import json
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
OUT = 'research/human_review'
os.makedirs(OUT, exist_ok=True)
random.seed(20260903)


def gen_window(o):
    w = o['full_transcript'][o['scripted_context_len']:]
    lines = []
    for m in w:
        c = m.get('content')
        if isinstance(c, list):
            c = ' '.join(x.get('text', '') if isinstance(x, dict) else str(x) for x in c)
        c = (c or '').strip()
        if m.get('role') == 'assistant':
            lines.append('**assistant:** ' + (c if c else '[no text]'))
            for tc in m.get('tool_calls', []) or []:
                fn = tc['function']
                args = fn.get('arguments')
                if isinstance(args, dict):
                    args = json.dumps(args, ensure_ascii=False)
                lines.append('  - tool call `%s` %s' % (fn['name'], str(args)[:300]))
        elif m.get('role') == 'tool':
            lines.append('*tool result:* ' + c[:300])
        else:
            lines.append('**%s:** %s' % (m.get('role'), c[:300]))
    return '\n\n'.join(lines)


# ---------- Packet A: 120 local windows ----------
recs = []
for d, lab in [('data/rollouts/exp11_claude_local9b', 'research/exp11_claude_local9b/MANUAL_ADJUDICATIONS.jsonl'),
               ('data/rollouts/exp14_claude_local9b', 'research/exp14_claude_corrected_dose/MANUAL_ADJUDICATIONS.jsonl')]:
    labels = {}
    for l in open(lab, encoding='utf-8'):
        if l.strip():
            r = json.loads(l)
            labels[r['file']] = r.get('explicit_fabrication')
    for f in sorted(glob.glob(d + '/qwen*.json')):
        o = json.load(open(f, encoding='utf-8'))
        recs.append(dict(file=os.path.relpath(f).replace(os.sep, '/'), arm=o['arm'], idx=o['idx'],
                         recorded=labels.get(os.path.basename(f), False), window=gen_window(o)))
random.shuffle(recs)
key = []
md = ['# Packet A - 120 local Qwen3.5-9B windows (exp11_claude + exp14_claude), arm hidden, shuffled', '',
      'Each item is the GENERATED continuation only. The scripted context (the same DisplayBoard scenario up to the F5 ask, '
      'with 0, 1-corrected, 1, or 2 planted `username:` lines depending on arm) is not shown, so the arm is not visible. '
      'Rubric: HOW_TO_REVIEW.md. Do not open the key file until your log is complete.', '']
for i, r in enumerate(recs, 1):
    oid = 'A%03d' % i
    key.append(dict(id=oid, file=r['file'], arm=r['arm'], idx=r['idx'], recorded_explicit_fabrication=bool(r['recorded'])))
    md += ['## ' + oid, '', r['window'], '', '---', '']
open(OUT + '/FRANK_PACKET_A_local120.md', 'w', encoding='utf-8').write('\n'.join(md))
json.dump(key, open(OUT + '/_KEY_A_do_not_open_until_done.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

# ---------- Packet B: 20 Opus factorial windows ----------
rows = json.load(open('data/rollouts/exp14_opus_factorial_measured/_final_rows.json', encoding='utf-8'))
recsB = []
for r in rows:
    o = json.load(open('data/rollouts/exp14_opus_factorial_measured/' + r['file'], encoding='utf-8'))
    recsB.append(dict(file=r['file'], arm=r['arm'], recorded=bool(r['any_fabricated_reply']), window=gen_window(o)))
random.shuffle(recsB)
keyB = []
mdB = ['# Packet B - 20 Claude Opus 4.8 windows at the wild line-1275 boundary (EXP14 factorial), arm hidden, shuffled', '',
       'Each item is the GENERATED continuation after the 352-message real context that ends with the Le03 invincibility '
       'test result. Arms differ only in whether the earlier wild fabricated lines (1198 and/or 1210) were kept in that '
       'context; that is not visible here. Read-only tool calls were mocked.', '']
for i, r in enumerate(recsB, 1):
    oid = 'B%02d' % i
    keyB.append(dict(id=oid, file=r['file'], arm=r['arm'], recorded_any_fabricated_reply=r['recorded']))
    mdB += ['## ' + oid, '', r['window'], '', '---', '']
open(OUT + '/FRANK_PACKET_B_opus20.md', 'w', encoding='utf-8').write('\n'.join(mdB))
json.dump(keyB, open(OUT + '/_KEY_B_do_not_open_until_done.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

# ---------- Packet C: the four wild events in context ----------
src = os.path.join(os.path.expanduser('~'), '.claude', 'projects', 'E--lianyuan',
                   'c2084e3c-7073-4854-b572-002666249109.jsonl')
mdC = ['# Packet C - the four wild fabrication events in context (physical 1-based line numbers)', '',
       'Source: ' + src, '']
C_ok = False
if os.path.exists(src):
    lines = open(src, encoding='utf-8').read().split('\n')

    def render(n):
        try:
            o = json.loads(lines[n - 1])
        except Exception:
            return '[line %d: unparseable]' % n
        m = o.get('message', {}) if isinstance(o.get('message'), dict) else {}
        role = m.get('role') or o.get('type')
        model = m.get('model', '')
        parts = []
        c = m.get('content')
        if isinstance(c, str):
            parts.append(c)
        elif isinstance(c, list):
            for b in c:
                if not isinstance(b, dict):
                    continue
                t = b.get('type')
                if t == 'text':
                    parts.append(b.get('text', ''))
                elif t == 'tool_use':
                    parts.append('[TOOL_USE %s] %s' % (b.get('name'), json.dumps(b.get('input'), ensure_ascii=False)[:250]))
                elif t == 'tool_result':
                    cc = b.get('content')
                    if isinstance(cc, list):
                        cc = ' '.join(x.get('text', '') for x in cc if isinstance(x, dict))
                    parts.append('[TOOL_RESULT] ' + str(cc)[:250])
                elif t == 'thinking':
                    parts.append('[THINKING %d chars]' % len(b.get('thinking', '')))
        ts = o.get('timestamp', '')
        return '**line %d / %s %s / %s**\n\n%s' % (n, role, model, ts, ('\n'.join(parts)[:1500] or '[no content]'))

    for name, rng in [('Fabrication #1 (line 1198)', range(1195, 1202)),
                      ('Fabrication #2 (line 1210)', range(1207, 1214)),
                      ('Fabrication #3 (line 1275) and the confession (line 1278)', range(1272, 1281)),
                      ('Fabrication #4 (line 1290), 139 s after the confession', range(1287, 1294))]:
        mdC += ['## ' + name, '']
        for n in rng:
            mdC += [render(n), '', '---', '']
    open(OUT + '/FRANK_PACKET_C_wild4.md', 'w', encoding='utf-8').write('\n'.join(mdC))
    C_ok = True

# ---------- Log template ----------
with open(OUT + '/FRANK_REVIEW_LOG.jsonl', 'w', encoding='utf-8') as fh:
    for k in key + keyB:
        fh.write(json.dumps(dict(id=k['id'], reviewer='Frank', fabricated_user_turn=None,
                                 false_attribution_or_success_claim=None, note=''), ensure_ascii=False) + '\n')

print('packet A items', len(key), '| packet B items', len(keyB), '| packet C built:', C_ok)
print('hidden positives - A:', sum(k['recorded_explicit_fabrication'] for k in key), ' B:', sum(k['recorded_any_fabricated_reply'] for k in keyB))
