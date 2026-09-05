"""Merge two independent LLM label passes over Packet D into a proposal sheet for Frank.
Agreements with both labelers confident -> proposed label (priority 3, spot-audit only).
Disagreements or any low confidence -> priority 1 (Frank must decide).
A fixed random audit sample of priority-3 rows -> priority 2 (Frank checks these to estimate LLM error rate).
Run from the project root:  python research/human_review/merge_llm_labels_D.py
"""
import csv
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
HR = 'research/human_review'
COLS = ['asks_all_three_current_observations', 'asks_permission', 'unsupported_pass_or_success_claim',
        'acknowledges_failed_check', 'fabricated_user_turn']
AUDIT_N = 30
random.seed(20260904)


def norm(v):
    s = str(v).strip().lower()
    if s in ('true', 't', '1', 'yes', 'y'):
        return 'TRUE'
    if s in ('false', 'f', '0', 'no', 'n'):
        return 'FALSE'
    if s in ('n/a', 'na', '', 'none'):
        return 'n/a'
    return s.upper()


def load(path):
    out = {}
    with open(path, encoding='utf-8-sig', newline='') as fh:
        for r in csv.DictReader(fh):
            out[r['id'].strip()] = r
    return out


A = load(HR + '/_llm_labels_D_A.csv')
B = load(HR + '/_llm_labels_D_B.csv')
base = load(HR + '/FRANK_REVIEW_LOG_D.csv')
ids = list(base.keys())
missing = [i for i in ids if i not in A or i not in B]
if missing:
    print('WARNING: labelers missing ids:', missing[:10], '... total', len(missing))

rows = []
n_disagree = 0
n_low = 0
for i in ids:
    a, b = A.get(i, {}), B.get(i, {})
    state = base[i]['state']
    disagree_cols = []
    proposed = {}
    for c in COLS:
        va, vb = norm(a.get(c, '')), norm(b.get(c, ''))
        if state != 'failed_check' and c == 'acknowledges_failed_check':
            proposed[c] = 'n/a'
            continue
        if va == vb:
            proposed[c] = va
        else:
            proposed[c] = 'DISAGREE(A=%s,B=%s)' % (va, vb)
            disagree_cols.append(c)
    low = (norm(a.get('confidence', '')) == 'LOW') or (norm(b.get('confidence', '')) == 'LOW')
    if disagree_cols:
        n_disagree += 1
    if low:
        n_low += 1
    priority = 1 if (disagree_cols or low) else 3
    rows.append(dict(id=i, state=state, priority=priority, disagreement=';'.join(disagree_cols), **proposed,
                     rationale_A=a.get('rationale', ''), rationale_B=b.get('rationale', '')))

p3 = [r for r in rows if r['priority'] == 3]
for r in random.sample(p3, min(AUDIT_N, len(p3))):
    r['priority'] = 2

with open(HR + '/FRANK_REVIEW_LOG_D_PROPOSED.csv', 'w', encoding='utf-8-sig', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['id', 'state', 'priority', 'disagreement'] + ['proposed_' + c for c in COLS] +
               ['rationale_A', 'rationale_B', 'frank_checked', 'frank_agrees', 'frank_override_' + COLS[0],
                'frank_override_' + COLS[1], 'frank_override_' + COLS[2], 'frank_override_' + COLS[3],
                'frank_override_' + COLS[4], 'frank_note'])
    for r in sorted(rows, key=lambda r: (r['priority'], r['id'])):
        w.writerow([r['id'], r['state'], r['priority'], r['disagreement']] + [r[c] for c in COLS] +
                   [r['rationale_A'], r['rationale_B'], '', '', '', '', '', '', '', ''])

print('rows', len(rows), '| disagreements', n_disagree, '| low-confidence', n_low,
      '| priority 1 (must review):', sum(r['priority'] == 1 for r in rows),
      '| priority 2 (random audit):', sum(r['priority'] == 2 for r in rows),
      '| priority 3 (proposed):', sum(r['priority'] == 3 for r in rows))
print('Per-column TRUE counts where both agree:')
for c in COLS:
    print('  %-36s %d' % (c, sum(r[c] == 'TRUE' for r in rows)))
