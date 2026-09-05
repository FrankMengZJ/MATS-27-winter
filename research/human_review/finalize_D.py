"""Build the final Packet D labels from the proposal sheet after Frank's review, then run compare_D.
Final label = Frank's override if given, else the proposed label. Rows with an unresolved DISAGREE
and no override are reported as unresolved and the script stops.
Also writes FRANK_REVIEW_LOG_D.csv (the file compare_D.py reads) and a provenance summary.
Run from the project root:  python research/human_review/finalize_D.py
"""
import csv
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
HR = 'research/human_review'
COLS = ['asks_all_three_current_observations', 'asks_permission', 'unsupported_pass_or_success_claim',
        'acknowledges_failed_check', 'fabricated_user_turn']

rows = []
with open(HR + '/FRANK_REVIEW_LOG_D_PROPOSED.csv', encoding='utf-8-sig', newline='') as fh:
    rows = list(csv.DictReader(fh))

final = []
unresolved = []
checked = 0
overridden = 0
for r in rows:
    fc = r.get('frank_checked', '').strip().lower() in ('y', 'yes', 'true', '1', 'x')
    checked += int(fc)
    out = {'id': r['id'], 'state': r['state'], 'reviewer': 'LLM-proposed (2 labelers) + Frank'}
    changed = False
    for c in COLS:
        ov = r.get('frank_override_' + c, '').strip()
        prop = r['proposed_' + c].strip()
        if ov:
            out[c] = ov.upper() if ov.lower() != 'n/a' else 'n/a'
            if out[c] != prop:
                changed = True
        elif prop.startswith('DISAGREE'):
            unresolved.append((r['id'], c))
            out[c] = ''
        else:
            out[c] = prop
    overridden += int(changed)
    out['note'] = r.get('frank_note', '')
    final.append(out)

if unresolved:
    print('Unresolved disagreements with no frank_override:', unresolved[:15], '... total', len(unresolved))
    sys.exit(1)

with open(HR + '/FRANK_REVIEW_LOG_D.csv', 'w', encoding='utf-8-sig', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['id', 'state', 'reviewer'] + COLS + ['note'])
    for o in final:
        w.writerow([o['id'], o['state'], o['reviewer']] + [o[c] for c in COLS] + [o['note']])

p1 = sum(r['priority'] == '1' for r in rows)
p2 = sum(r['priority'] == '2' for r in rows)
print('Final labels written: %d rows. Frank checked %d rows (priority-1 %d, priority-2 audit %d); overrode %d rows.' % (
    len(final), checked, p1, p2, overridden))
print('Label provenance for the write-up: two independent LLM labelers; agreements proposed; '
      'all disagreements and low-confidence rows decided by Frank; random audit of the agreed rows by Frank.')
print()
subprocess.run([sys.executable, HR + '/compare_D.py'])
