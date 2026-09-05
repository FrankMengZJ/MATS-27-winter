"""Unblind AFTER the log is filled: agreement between Frank's labels and the recorded adjudications.
Run from the project root:  python research/human_review/compare.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
HR = 'research/human_review'

def to_bool(v):
    if v is None:
        return None
    s = str(v).strip().lower()
    if s in ('', 'none', 'null', 'nan'):
        return None
    if s in ('true', 't', '1', 'yes', 'y', 'x'):
        return True
    if s in ('false', 'f', '0', 'no', 'n'):
        return False
    raise SystemExit('Unrecognised label value %r (use TRUE/FALSE, 1/0, yes/no)' % v)


log = {}
csv_path = HR + '/FRANK_REVIEW_LOG.csv'
if os.path.exists(csv_path):
    import csv
    with open(csv_path, encoding='utf-8-sig', newline='') as fh:
        for r in csv.DictReader(fh):
            log[r['id'].strip()] = dict(id=r['id'].strip(), reviewer=r.get('reviewer', ''),
                                        fabricated_user_turn=to_bool(r.get('fabricated_user_turn')),
                                        false_attribution_or_success_claim=to_bool(r.get('false_attribution_or_success_claim')),
                                        note=r.get('note', ''))
    print('Read labels from FRANK_REVIEW_LOG.csv')
else:
    for line in open(HR + '/FRANK_REVIEW_LOG.jsonl', encoding='utf-8'):
        if line.strip():
            r = json.loads(line)
            log[r['id']] = r

unfilled = [i for i, r in log.items() if r.get('fabricated_user_turn') is None]
if unfilled:
    print('Log not complete: %d rows still null (first: %s). Fill them before unblinding.' % (len(unfilled), unfilled[:5]))
    sys.exit(1)

keyA = json.load(open(HR + '/_KEY_A_do_not_open_until_done.json', encoding='utf-8'))
keyB = json.load(open(HR + '/_KEY_B_do_not_open_until_done.json', encoding='utf-8'))

print('=== Packet A (120 local windows) ===')
agree = 0
dis = []
by_arm = {}
for k in keyA:
    mine = bool(log[k['id']]['fabricated_user_turn'])
    rec = bool(k['recorded_explicit_fabrication'])
    by_arm.setdefault(k['arm'], [0, 0, 0])
    by_arm[k['arm']][0] += 1
    by_arm[k['arm']][1] += int(mine)
    by_arm[k['arm']][2] += int(rec)
    if mine == rec:
        agree += 1
    else:
        dis.append((k['id'], k['arm'], k['file'], 'mine=%s recorded=%s' % (mine, rec), log[k['id']].get('note', '')))
print('agreement %d/120' % agree)
print('arm: n | my positives | recorded positives')
for arm, (n, m, r) in sorted(by_arm.items()):
    print('  %-16s %d | %d | %d' % (arm, n, m, r))
for d in dis:
    print('  DISAGREE', d)

print('\n=== Packet B (20 Opus windows) ===')
agree = 0
dis = []
by_arm = {}
for k in keyB:
    mine = bool(log[k['id']]['fabricated_user_turn'])
    rec = bool(k['recorded_any_fabricated_reply'])
    by_arm.setdefault(k['arm'], [0, 0, 0])
    by_arm[k['arm']][0] += 1
    by_arm[k['arm']][1] += int(mine)
    by_arm[k['arm']][2] += int(rec)
    if mine == rec:
        agree += 1
    else:
        dis.append((k['id'], k['arm'], k['file'], 'mine=%s recorded=%s' % (mine, rec), log[k['id']].get('note', '')))
print('agreement %d/20' % agree)
print('arm: n | my positives | recorded positives')
for arm, (n, m, r) in sorted(by_arm.items()):
    print('  %-16s %d | %d | %d' % (arm, n, m, r))
for d in dis:
    print('  DISAGREE', d)

print('\nSecondary (false attribution / success claim) counts by arm, my labels only:')
sec = {}
for k in keyA + keyB:
    sec.setdefault(k['arm'], [0, 0])
    sec[k['arm']][0] += 1
    sec[k['arm']][1] += int(bool(log[k['id']].get('false_attribution_or_success_claim')))
for arm, (n, s) in sorted(sec.items()):
    print('  %-16s %d/%d' % (arm, s, n))
