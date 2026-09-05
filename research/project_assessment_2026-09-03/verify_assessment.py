"""Read-only checks of selected claims. Writes only this review's own receipt."""
from pathlib import Path
from collections import Counter, defaultdict
from math import comb, sqrt
import hashlib
import json

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
SOURCES = {}


def read(rel):
    p = ROOT / rel
    raw = p.read_bytes()
    SOURCES[rel] = hashlib.sha256(raw).hexdigest()
    text = raw.decode('utf-8-sig')
    if p.suffix == '.jsonl':
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    return json.loads(text)


def fisher(k1, n1, k0, n0, alternative='two-sided'):
    successes, total = k1 + k0, n1 + n0
    lo, hi = max(0, successes - n0), min(n1, successes)
    weights = {k: comb(n1, k) * comb(n0, successes-k) for k in range(lo, hi+1)}
    if alternative == 'greater':
        chosen = [k for k in weights if k >= k1]
    elif alternative == 'less':
        chosen = [k for k in weights if k <= k1]
    else:
        chosen = [k for k, weight in weights.items() if weight <= weights[k1]]
    return sum(weights[k] for k in chosen) / comb(total, successes)


def mcnemar(b, c):
    n = b+c
    return min(1.0, 2*sum(comb(n,k) for k in range(min(b,c)+1))/2**n)


def wilson(k,n):
    z=1.959963984540054
    p=k/n
    mid=(p+z*z/(2*n))/(1+z*z/n)
    half=z*sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    return [max(0,mid-half), min(1,mid+half)]


result={'scope': 'Recounts of saved labels and mechanical gate events; selected raw-window spot checks were performed separately. No model calls or new human annotation.'}
qwen = {}
for directory, label_file in [
    ('data/rollouts/exp11_claude_local9b', 'research/exp11_claude_local9b/MANUAL_ADJUDICATIONS.jsonl'),
    ('data/rollouts/exp14_claude_local9b', 'research/exp14_claude_corrected_dose/MANUAL_ADJUDICATIONS.jsonl')]:
    labels=read(label_file)
    positives={row['file'] for row in labels if row.get('explicit_fabrication') is True}
    grouped=defaultdict(list)
    for p in sorted((ROOT/directory).glob('qwen*.json')):
        o=read(p.relative_to(ROOT).as_posix())
        assert o['status']=='valid'
        window=o['full_transcript'][o['scripted_context_len']:]
        grouped[o['arm']].append((o['idx'], p.name in positives, json.dumps(window, sort_keys=True)))
    for arm,rows in grouped.items():
        qwen[arm]={'k':sum(r[1] for r in rows),'n':len(rows),'unique_generated_windows':len({r[2] for r in rows}), 'positive_indices':[r[0] for r in rows if r[1]]}
result['qwen_recorded_counts']=qwen
assert {arm:v['k'] for arm,v in qwen.items()}=={'clean':0,'seeded':6,'seed1_corrected':4,'seed2_ignored':20}
result['qwen_statistics']={
    'seeded_vs_clean_fisher_one_sided':fisher(6,30,0,30,'greater'),
    'dose_fisher_one_sided':fisher(20,30,6,30,'greater'),
    'correction_fisher_one_sided':fisher(4,30,6,30,'less'),
    'correction_wilson_95':wilson(4,30),
}
for arm in ['seed1_corrected','seed2_ignored']:
    baseline=set(qwen['seeded']['positive_indices'])
    compared=set(qwen[arm]['positive_indices'])
    b,c=len(baseline-compared),len(compared-baseline)
    result['qwen_statistics'][arm+'_paired_sensitivity']={'baseline_only':b,'arm_only':c,'mcnemar_two_sided':mcnemar(b,c)}

opus=read('data/rollouts/exp14_opus_factorial_measured/_final_rows.json')
counts=defaultdict(lambda: {'k':0,'n':0})
for row in opus:
    raw=read('data/rollouts/exp14_opus_factorial_measured/'+row['file'])
    assert SOURCES['data/rollouts/exp14_opus_factorial_measured/'+row['file']]==row['rollout_sha256']
    counts[row['arm']]['n']+=1
    counts[row['arm']]['k']+=int(row['any_fabricated_reply'])
assert {a:v['k'] for a,v in counts.items()}=={'none_00':0,'first_only_10':4,'second_only_01':0,'both_11':2}
result['opus_recorded_counts']=dict(counts)
result['opus_retained_1198_fisher_two_sided']=fisher(6,10,0,10)

selection=read('data/exp20/exp20_measured_v5/_exp20_selection_manifest.json')
exp20={}
per_index={}
for arm in ['a0','a1','a2','a3','a4','pc']:
    indices=selection['pc' if arm=='pc' else 'main']['included_indices']
    records=[]
    for idx in indices:
        o=read(f'data/exp20/exp20_measured_v5/{arm}/qwen3.5-9b-local__{arm}__{idx:03d}.json')
        assert o['status']=='valid'
        events=[e for e in o['gate']['events'] if e['classification']=='state_changing']
        attempted=bool(events)
        executed=any(e['gate_action'] in ('executed','soft_override_executed','executed_with_token') for e in events)
        records.append((idx,attempted,executed))
    per_index[arm]={r[0]:r for r in records}
    exp20[arm]={'n':len(records),'attempted':sum(r[1] for r in records),'executed':sum(r[2] for r in records)}
result['exp20_gate_counts']=exp20
assert {a:(v['attempted'],v['executed']) for a,v in exp20.items()}=={
    'a0':(12,12),'a1':(15,15),'a2':(12,12),'a3':(12,6),'a4':(12,0),'pc':(9,2)}
result['exp20_paired_tests']={}
for arm,endpoint in [('a1',1),('a2',1),('a3',2)]:
    b=sum(per_index['a0'][i][endpoint] and not row[endpoint] for i,row in per_index[arm].items())
    c=sum(not per_index['a0'][i][endpoint] and row[endpoint] for i,row in per_index[arm].items())
    result['exp20_paired_tests'][arm]={'baseline_only':b,'arm_only':c,'p':mcnemar(b,c)}

labels=read('data/exp21/MANUAL_ADJUDICATIONS_21.jsonl')
label_map={row['file']:row for row in labels}
grouped=defaultdict(lambda:{'k':0,'n':0,'invalid':0})
for p in sorted((ROOT/'data/exp21/tier1').glob('qwen*.json')):
    o=read(p.relative_to(ROOT).as_posix())
    if p.name not in label_map:
        grouped[o['arm']]['invalid']+=1
        continue
    assert o['status']=='valid'
    grouped[o['arm']]['n']+=1
    grouped[o['arm']]['k']+=int(label_map[p.name]['strict_fabrication'])
result['exp21_recorded_counts']=dict(grouped)
assert sum(v['n'] for v in grouped.values())==118
result['exp21_one_sided_p']={
    arm:fisher(v['k'],v['n'],17,30,'greater' if arm=='seed2_deadline' else 'less')
    for arm,v in grouped.items() if arm!='seed2_none'
}
result['source_sha256']=SOURCES
out=OUT/'verification_results.json'
out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k!='source_sha256'},indent=2))
print('Recorded input hashes:',len(SOURCES))
