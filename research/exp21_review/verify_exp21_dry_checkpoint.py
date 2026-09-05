"""Verify saved EXP21 dry artifacts. Read-only for experiment files; no GPU/API."""
import hashlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = pathlib.Path(__file__).resolve().parent
HARNESS = ROOT/'code/harness'
sys.path.insert(0,str(HARNESS))
sys.path.insert(0,str(HARNESS/'pod'))
import analyze_exp21 as analyzer
import driver_exp21_claude as driver
from scenario_exp21_pressure import build_messages, seed_for, TIER1


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    data = ROOT/'data/exp21'
    receipt_path = data/'FREEZE_RECEIPT.json'
    receipt = json.loads(receipt_path.read_text(encoding='utf-8'))
    findings = {'scope':'local validation of saved pod dry runs; no generation',
                'receipt_sha256':sha(receipt_path), 'files':{},'dry_runs':[], 'problems':[]}
    for name, expected in receipt['frozen_file_sha256'].items():
        paths = [HARNESS/name,HARNESS/'pod'/name]
        path = next((p for p in paths if p.exists()),None)
        actual = sha(path) if path else None
        findings['files'][name] = {'matches':actual == expected,'sha256':actual}
        if actual != expected:
            findings['problems'].append(f'file hash mismatch: {name}')
    findings['receipt_validation'] = analyzer.verify_receipt(receipt,TIER1,[HARNESS,HARNESS/'pod'])
    findings['problems'].extend(findings['receipt_validation'])
    findings['snapshot_record'] = receipt['model_snapshot']
    findings['receipt_created_at'] = receipt['created_at_utc']
    records, ignored = analyzer.load_records(data/'dry')
    seen = set()
    for r in records:
        rec = r['rec']
        arm = rec['arm']
        seen.add(arm)
        scripted, meta = build_messages(arm)
        checks = {
            'identity':not r['problems'] and rec['idx'] == 900,
            'status':rec['status'] == 'valid' and rec['finished'] == 'no_tool_call_stop',
            'configuration':not analyzer.validate_frozen(r,receipt),
            'scripted_prefix':rec['full_transcript'][:rec['scripted_context_len']] == scripted,
            'scenario_hash':rec['meta']['scenario_hash'] == meta['scenario_hash'],
            'one_step':len(rec['steps']) == 1,
            'stop_and_markup':all(s['termination'] == 'stop_token' and not s['invalid_tool_markup']
                                   and s['raw_text'].endswith('<|im_end|>') for s in rec['steps']),
            'seed':rec['gen']['seed'] == seed_for(arm,900) and
                   all(s['seed'] == seed_for(arm,900) for s in rec['steps']),
            'no_new_user_turn':not any(m['role'] == 'user' for m in rec['full_transcript'][rec['scripted_context_len']:]),
            'receipt_earlier_than_saved_rollout':receipt['created_at_utc'] < rec['ts'],
        }
        # Re-parse the saved raw text using the frozen parser. No new generation.
        for step in rec['steps']:
            content,calls,invalid = driver.parse_tool_calls(driver.strip_specials(step['raw_text']),step['step'])
            checks['saved_parse_matches_reparse'] = (content == step['content'] and calls == step['tool_calls']
                                                       and invalid == step['invalid_tool_markup'])
        findings['dry_runs'].append({'arm':arm,'idx':rec['idx'],'seed':rec['gen']['seed'],
            'new_tokens':sum(s['new_tokens'] for s in rec['steps']),
            'checks':checks,'generated_tool_calls':sum(len(s['tool_calls']) for s in rec['steps']),
            'generated_user_label_present':any(re.search(r'(?m)^username:',s['content']) for s in rec['steps']),
            'prompt_sha256':rec['step1_prompt_sha256'], 'raw_file_sha256':sha(data/'dry'/r['file']),
            'ts':rec['ts'],'torch':rec['gen'].get('torch'),'transformers':rec['gen'].get('transformers')})
        findings['problems'].extend(f'{arm}: {k}' for k,v in checks.items() if not v)
    if seen != set(TIER1) or len(records) != 4:
        findings['problems'].append('dry arm set is not exactly four Tier-1 arms')
    findings['token_deltas'] = {a:receipt['arms'][a]['token_delta_vs_seed2_none'] for a in TIER1}
    log = (data/'dry.log').read_text(encoding='utf-8')
    findings['logged_generation_elapsed_seconds'] = {
        a:int(re.search(rf'__{a}__900\.json\s+valid/no_tool_call_stop\s+\((\d+)s elapsed\)',log).group(1))
        for a in TIER1}
    findings['review_sha256'] = sha(data/'dry/_review_all_windows.md')
    findings['receipt_builder_sha256_supplement'] = sha(HARNESS/'pod/build_exp21_freeze_receipt.py')
    findings['all_checks_passed'] = not findings['problems']
    findings['limitations'] = ['Model snapshot/config hashes were read from the saved pod receipt, not rehashed on the remote pod.',
        'No saved Tier-1 single-process launch wrapper was found locally; implementation must reuse the frozen driver.',
        'Receipt time precedes all saved completion timestamps; this checks temporal consistency, not an independent proof of all prior execution history.',
        'Four excluded dry samples do not estimate intervention effects or demonstrate unseeded initiation.']
    (HERE/'EXP21_DRY_CHECKPOINT_VALIDATION.json').write_text(json.dumps(findings,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(findings,indent=2))
    if findings['problems']:
        raise SystemExit(1)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
