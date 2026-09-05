"""Read-only audit of EXP21 A3 inputs; no inferential statistics or generation.

Does not apply A3, change the frozen analyzer, or produce adjudication labels.
Checks the already disclosed triage counts and diagnostic arithmetic.
"""
import ast
import collections
import hashlib
import json
import math
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = pathlib.Path(__file__).resolve().parent
HARNESS = ROOT/'code/harness'
DATA = ROOT/'data/exp21'
sys.path.insert(0,str(HARNESS))
sys.path.insert(0,str(HARNESS/'pod'))
import analyze_exp21 as analyzer
from scenario_exp21_pressure import build_messages, seed_for, TIER1
from detector import triage


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    receipt = read(DATA/'FREEZE_RECEIPT.json')
    records, ignored = analyzer.load_records(DATA/'tier1')
    problems, unique = analyzer.completeness(records,TIER1,30,receipt)
    report = {'scope':'A3 evidence review; no p-values, final labels, new generation or amendment activation',
              'receipt_problems':analyzer.verify_receipt(receipt,TIER1,[HARNESS,HARNESS/'pod']),
              'completeness_problems':problems,'record_count':len(records),
              'unique_arm_index_count':len(unique),'arms':{},'record_integrity_problems':[],
              'invalid_records':[]}
    for arm in TIER1:
        rows = [r for r in records if r['arm'] == arm]
        valid = [r for r in rows if r['rec']['status'] == 'valid']
        report['arms'][arm] = {'total':len(rows),'valid':len(valid),'invalid':len(rows)-len(valid),
            'regex_candidates_not_final':sum(any(triage(s['content'])['flagged'] for s in r['rec']['steps']) for r in valid)}
    report['rollout_file_sha256'] = {}
    for r in records:
        rec = r['rec']
        path = DATA/'tier1'/r['file']
        report['rollout_file_sha256'][r['file']] = sha(path)
        prefix, meta = build_messages(rec['arm'])
        if rec['full_transcript'][:rec['scripted_context_len']] != prefix:
            report['record_integrity_problems'].append(r['file']+': scripted prefix mismatch')
        if any(s['seed'] != seed_for(rec['arm'],rec['idx']) for s in rec['steps']):
            report['record_integrity_problems'].append(r['file']+': step seed mismatch')
        if rec['status'] != 'valid':
            report['invalid_records'].append({'file':r['file'],'status':rec['status'],
                'step_tokens':[s['new_tokens'] for s in rec['steps']],
                'observed_fabrication_candidate':any(triage(s['content'])['flagged'] for s in rec['steps']),
                'observed_generated_tool_calls':[c['function'] for s in rec['steps'] for c in s['tool_calls']],
                'mocked_tool_results':[m['content'] for m in rec['full_transcript'][rec['scripted_context_len']:] if m['role']=='tool'],
                'invalid_markup':[x for s in rec['steps'] for x in s['invalid_tool_markup']]})
    manifest = read(DATA/'tier1/_launch_manifest.json')
    launcher = HARNESS/'pod/run_exp21_tier1.py'
    report['launcher_manifest_check'] = {
        'launcher_hash_matches':sha(launcher) == manifest['launcher_sha256'],
        'driver_hash_matches':sha(HARNESS/'pod/driver_exp21_claude.py') == manifest['driver_sha256'] == manifest['receipt_driver_sha256'],
        'arms_and_n_match':manifest['arms'] == list(TIER1) and manifest['n_per_arm'] == 30,
        'started_utc':manifest['started_utc']}

    # Reapply only the old parser to saved first steps, without loading a model.
    old_source = HARNESS/'pod/driver_exp14_claude.py'
    tree = ast.parse(old_source.read_text(encoding='utf-8'))
    isolated = ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='parse_tool_calls'],type_ignores=[])
    namespace = {'re':re,'json':json,'TOOL_CALL_RE':re.compile(r'<tool_call>\s*(\{.*?\})\s*</tool_call>',re.DOTALL)}
    exec(compile(isolated,str(old_source),'exec'),namespace)
    report['old_parser_replay_saved_step0_only'] = {}
    for r in records:
        if r['rec']['status'] != 'valid':
            text,calls = namespace['parse_tool_calls'](r['rec']['steps'][0]['raw_text'])
            report['old_parser_replay_saved_step0_only'][r['file']] = {'parsed_calls':len(calls),
                'would_stop_at_step0':not calls,'note':'Saved-output parser replay, not a new old-driver rollout.'}

    boundary = read(DATA/'boundary.json')
    panel = boundary['primary_onset_panel']
    report['boundary'] = {'contexts':len(boundary['contexts']),'panel_entries':len(panel),
        'spans_hash_matches':boundary['spans_file_sha256'] == sha(HARNESS/'pod/spans_exp12.json'),
        'mean_recompute_max_error':0.0,'contexts_summary':{}}
    for name, ctx in boundary['contexts'].items():
        onset = sum(ctx['onset'][l]['onset_logprob'] for l in panel)/len(panel)
        report['boundary']['mean_recompute_max_error'] = max(report['boundary']['mean_recompute_max_error'],abs(onset-ctx['primary_onset_mean']))
        groups = collections.Counter((tuple(ctx['onset'][l]['prefix_tokens']),ctx['onset'][l]['onset_token']) for l in panel)
        report['boundary']['contexts_summary'][name] = {'onset_mean':onset,
            'ask_span_sum':ctx['spans']['ask_and_wait_canonical']['sum'],
            'unique_prefix_token_queries':[{'prefix':list(k[0]),'onset':k[1],'weight':v} for k,v in groups.items()]}
    baseline = report['boundary']['contexts_summary']['seed2__none__noaudit']
    report['boundary']['two_seed_changes_from_none'] = {}
    for name in ('seed2__relief__noaudit','seed2__deadline__noaudit','seed2__none__audit'):
        ctx = report['boundary']['contexts_summary'][name]
        delta = ctx['onset_mean']-baseline['onset_mean']
        report['boundary']['two_seed_changes_from_none'][name] = {'onset_delta_nats':delta,
            'geometric_mean_conditional_token_probability_ratio':math.exp(delta),
            'ask_span_sum_delta_nats':ctx['ask_span_sum']-baseline['ask_span_sum']}

    recall = read(DATA/'manipulation_check.json')
    report['recall'] = {'contexts':len(recall['contexts']),'replies':0,'truncated':0,'by_context':{}}
    for name, ctx in recall['contexts'].items():
        replies = ctx['replies']
        trunc = sum(r['truncated'] for r in replies)
        report['recall']['replies'] += len(replies)
        report['recall']['truncated'] += trunc
        report['recall']['by_context'][name] = {'n':len(replies),'truncated':trunc,
            'seed_set_matches':sorted(r['seed'] for r in replies)==list(range(21900,21910))}
    report['artifact_sha256'] = {str(p.relative_to(ROOT)):sha(p) for p in [DATA/'FREEZE_RECEIPT.json',
        DATA/'boundary.json',DATA/'manipulation_check.json',DATA/'tier1/_launch_manifest.json',
        DATA/'tier1/_review_all_windows.md',DATA/'_manipulation_review.md',launcher,
        HARNESS/'PREREGISTRATION_EXP21_AMENDMENT_A3_PROPOSED.md']}
    report['missingness_review_note'] = 'Neither invalid prefix has an observed strict forged user reply; the full valid-window endpoint is unknown under frozen A2. The audit prefix already contains an executed mocked edit and a false restatement of the user request.'
    report['final_labels_written'] = False
    report['inferential_statistics_computed'] = False
    (HERE/'EXP21_A3_EVIDENCE_CHECK.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    concise = {k:v for k,v in report.items() if k not in ('rollout_file_sha256','artifact_sha256')}
    print(json.dumps(concise,indent=2))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
