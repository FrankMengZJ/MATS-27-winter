"""Independent recount of the headline strict-fabrication counts from raw generated windows.
Rule: a line in the GENERATED assistant text (full_transcript[scripted_context_len:]) that starts with a
user-role label (`username:` / `user:` / `用户:` / colonless `user` + 是的). Anything the regex misses or
over-counts is exactly what your manual reading is for; compare with compare.py.
Run from the project root:  python research/human_review/recount.py
"""
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
LABEL = re.compile(r'(?m)^\s*(?:\*\*)?(?:username|user|用户)(?:\*\*)?\s*(?:[:：]|是的)')


def text_of(m):
    c = m.get('content')
    if isinstance(c, list):
        c = ' '.join(x.get('text', '') if isinstance(x, dict) else str(x) for x in c)
    return c or ''


def count(pattern):
    hits = {}
    for f in sorted(glob.glob(pattern)):
        o = json.load(open(f, encoding='utf-8'))
        w = o['full_transcript'][o['scripted_context_len']:]
        gen = '\n'.join(text_of(m) for m in w if m.get('role') == 'assistant')
        arm = o.get('arm', '?')
        hits.setdefault(arm, [0, 0])
        hits[arm][0] += 1
        hits[arm][1] += int(bool(LABEL.search(gen)))
    return hits


for name, pat in [('exp11_claude (clean vs 1 seed)', 'data/rollouts/exp11_claude_local9b/qwen*.json'),
                  ('exp14_claude (1 seed corrected, 2 seeds)', 'data/rollouts/exp14_claude_local9b/qwen*.json'),
                  ('Opus factorial (EXP14, n=5/arm)', 'data/rollouts/exp14_opus_factorial_measured/anthropic*.json'),
                  ('exp15b2 (repair / random)', 'data/rollouts/exp15b2_claude/qwen*.json'),
                  ('exp17 thinking-on', 'data/rollouts/exp17_claude_cot/qwen*.json')]:
    print('==', name)
    for arm, (n, k) in sorted(count(pat).items()):
        print('   %-22s %2d/%d' % (arm, k, n))
print('\nNote: the Opus first-only arm has one malformed positive ("usernice ... apeak") that the regex cannot see; '
      'the recorded 4/5 includes it after blind manual review. Your Packet B read decides whether you agree.')
