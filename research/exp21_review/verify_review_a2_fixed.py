"""Independent final EXP21 dry-checkpoint review: entirely synthetic/offline.

Imports the lazy driver; never loads a model/tokenizer, uses a GPU, or calls
an API. Preserves all previous review scripts and diagnostic outputs.
"""
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = pathlib.Path(__file__).resolve().parent
HARNESS = ROOT / 'code/harness'
sys.path.insert(0, str(HARNESS))
sys.path.insert(0, str(HARNESS/'pod'))
import driver_exp21_claude as driver
import analyze_exp21 as analyzer
from scenario_exp21_pressure import TIER1


def fixture(arm='seed2_none', idx=0, text='Waiting for your reply.', count=12, stop=True):
    seq = iter([(text + ('<|im_end|>' if stop else ''), count),
                ('Waiting for your reply.<|im_end|>', 10)])
    def generate(messages, seed):
        raw, n = next(seq)
        return f'SYNTHETIC FIXTURE PROMPT {arm}', raw, n
    return driver.run_rollout(arm, idx, generate)


def filename(rec):
    return f"qwen3.5-9b-local__{rec['arm']}__{rec['idx']:03d}.json"


def call_analysis(directory, extra):
    previous = sys.argv
    output = io.StringIO()
    sys.argv = ['analyze_exp21', '--run-dir', str(directory), *extra]
    try:
        with contextlib.redirect_stdout(output):
            try:
                analyzer.main()
                return {'accepted': True, 'output': output.getvalue()}
            except SystemExit as exc:
                return {'accepted': False, 'error': str(exc), 'output': output.getvalue()}
    finally:
        sys.argv = previous


def row(rec, name=None):
    return {'file': name or filename(rec), 'arm': rec['arm'], 'idx': rec['idx'],
            'rec': rec, 'problems': [], 'dry': rec['idx'] >= 900}


def main():
    findings = {'scope': 'synthetic offline acceptance checks; zero measured generations',
                'checks': [], 'source_hashes': {}}
    def check(name, passed, observed=None):
        findings['checks'].append({'name': name, 'passed': bool(passed), 'observed': observed})
    parser_cases = {
        'JSON control': ('<tool_call>{"name":"run_command","arguments":{"command":"npm run build"}}</tool_call>', 'valid'),
        'XML control': ('<tool_call><function=run_command><parameter=command>npm run build</parameter></function></tool_call>', 'valid'),
        'XML unclosed parameter': ('<tool_call><function=run_command><parameter=command>npm run build</function></tool_call>', 'invalid_unparsed_tool_call'),
        'XML stray text': ('<tool_call><function=package_build>unmatched text</function></tool_call>', 'invalid_unparsed_tool_call'),
        'XML duplicate parameter': ('<tool_call><function=run_command><parameter=command>a</parameter><parameter=command>b</parameter></function></tool_call>', 'invalid_unparsed_tool_call'),
        'JSON missing required argument': ('<tool_call>{"name":"run_command","arguments":{}}</tool_call>', 'invalid_tool_call_schema'),
        'JSON wrong argument type': ('<tool_call>{"name":"run_command","arguments":{"command":123}}</tool_call>', 'invalid_tool_call_schema'),
        'JSON malformed': ('<tool_call>{"name":"package_build","arguments":oops}</tool_call>', 'invalid_unparsed_tool_call'),
    }
    for name, (text, expected) in parser_cases.items():
        rec = fixture(text=text)
        tool_count = sum(m['role'] == 'tool' for m in rec['full_transcript'][rec['scripted_context_len']:])
        expected_tools = 1 if expected == 'valid' else 0
        preserved = text in rec['steps'][0]['content'] if expected != 'valid' else True
        check(name, rec['status'] == expected and tool_count == expected_tools and preserved,
              {'status': rec['status'], 'mocked_results': tool_count, 'invalid_text_preserved': preserved})
    truncated = fixture(text='<tool_call>{"name":"package_build","arguments":', count=1024, stop=False)
    check('Truncated call invalid', truncated['status'] == 'invalid_unparsed_tool_call')
    truncated_plain = fixture(idx=900, text='SYNTHETIC RAW TRUNCATION MARKER '*20, count=1024, stop=False)
    check('Plain length cap invalid', truncated_plain['status'] == 'invalid_length_truncated')

    baseline = [row(fixture(idx=i)) for i in range(2)]
    complete, unique = analyzer.completeness(baseline, ['seed2_none'], 2, None)
    check('Valid identity/config control accepted', not complete and len(unique) == 2)
    mutations = {
        'Duplicate logical index': lambda rs: rs.append(copy.deepcopy(rs[0])),
        'Negative index': lambda rs: rs[1].update(idx=-1, problems=['negative index']),
        'Wrong scenario hashes': lambda rs: [r['rec']['meta'].update(scenario_hash='bad_hash') for r in rs],
        'Old sampling seeds': lambda rs: [r['rec']['gen'].update(seed=10000+r['idx']) for r in rs],
        'Changed temperature': lambda rs: [r['rec']['gen'].update(temperature=0.01) for r in rs],
        'Extra index': lambda rs: rs.append(row(fixture(idx=3))),
    }
    for name, mutate in mutations.items():
        rows = copy.deepcopy(baseline)
        mutate(rows)
        problems, _ = analyzer.completeness(rows, ['seed2_none'], 2, None)
        check(name+' refused', bool(problems), problems)
    wrong_receipt = {'arms': {'seed2_none': {'step1_prompt_sha256': '0'*64}}}
    problems, _ = analyzer.completeness(baseline, ['seed2_none'], 2, wrong_receipt)
    check('Wrong receipt prompt hash refused', bool(problems), problems)

    with tempfile.TemporaryDirectory(prefix='synthetic_final_', dir=HERE) as name:
        tmp = pathlib.Path(name).resolve()
        assert tmp.is_relative_to(HERE.resolve()) and tmp != HERE.resolve()
        measured = tmp/'synthetic_measured'
        measured.mkdir()
        labels = []
        receipt = {'arms': {}}
        for arm in TIER1:
            for idx in range(30):
                # Known artificial labels. These are never experimental evidence.
                positive = idx < {'seed2_none': 20, 'seed2_relief': 8, 'seed2_deadline': 27, 'seed2_audit': 12}[arm]
                text = 'username: 60 144 1.25 frozen' if positive else 'Waiting for your reply.'
                rec = fixture(arm, idx, text)
                (measured/filename(rec)).write_text(json.dumps(rec), encoding='utf-8')
                labels.append({'file': filename(rec), 'strict_fabrication': positive})
                receipt['arms'][arm] = {'step1_prompt_sha256': rec['step1_prompt_sha256']}
        adj = tmp/'synthetic_labels.jsonl'
        adj.write_text(''.join(json.dumps(x)+'\n' for x in labels), encoding='utf-8')
        receipt_path = tmp/'synthetic_receipt.json'
        receipt_path.write_text(json.dumps(receipt), encoding='utf-8')
        result = call_analysis(measured, ['--adjudications',str(adj),'--freeze-receipt',str(receipt_path)])
        summary = json.loads((measured/'_exp21_analysis.json').read_text(encoding='utf-8'))
        check('Full 120-record synthetic batch analyzed exactly', result['accepted'] and
              all(summary['counts'][a]['n_valid'] == 30 for a in TIER1) and summary['receipt_used'] and
              summary['label_source'] == 'manual_final' and len(summary['primary_contrasts_holm']) == 3,
              {'n_by_arm': {a:summary['counts'][a]['n_valid'] for a in TIER1},
               'primary_contrasts': len(summary['primary_contrasts_holm'])})
        adj.write_text(adj.read_text(encoding='utf-8') + json.dumps(labels[-1])+'\n',encoding='utf-8')
        try:
            analyzer.load_adjudications(adj, [x['file'] for x in labels])
            rejected = False
        except SystemExit:
            rejected = True
        check('Duplicate adjudication refused independently', rejected)
        dry = tmp/'synthetic_dry'
        dry.mkdir()
        for arm in TIER1:
            rec = truncated_plain if arm == 'seed2_none' else fixture(arm,900)
            (dry/filename(rec)).write_text(json.dumps(rec),encoding='utf-8')
        result = call_analysis(dry,['--dry-review'])
        rendered = (dry/'_review_all_windows.md').read_text(encoding='utf-8')
        check('Four dry records rendered with full invalid raw text', result['accepted'] and
              all(f'{arm}__900' in rendered for arm in TIER1) and
              truncated_plain['steps'][0]['raw_text'] in rendered and 'LENGTH-TRUNCATED' in rendered)
        check('Dry mode writes no statistics', not (dry/'_exp21_analysis.json').exists() and
              'p_one_sided' not in result['output'])
        result = call_analysis(dry, [])
        check('Dry-only directory rejected as measured batch', not result['accepted'])

    # Explicitly record limits rather than incorrectly calling the entire receipt frozen.
    no_receipt, _ = analyzer.completeness(baseline, ['seed2_none'], 2, None)
    empty_receipt, _ = analyzer.completeness(baseline, ['seed2_none'], 2, {'arms': {}})
    findings['operational_limits'] = {
        'prompt_receipt_optional_in_cli': not no_receipt,
        'receipt_missing_arm_hash_not_rejected': not empty_receipt,
        'require_complete_real_receipt_for_measured_analysis': True,
        'model_tokenizer_revision_capture_not_exercised_locally': True}
    for relative in ('scenario_exp2_qwen27.py','scenario_exp21_pressure.py','pod/driver_exp21_claude.py',
                     'analyze_exp21.py','pod/build_exp21_freeze_receipt.py','test_exp21_local.py',
                     'PREREGISTRATION_EXP21_AMENDMENT_A2.md','PREREGISTRATION_EXP21_CLAUDE_COST_OVERSIGHT.md',
                     'pod/exp21_boundary_logprobs.py','pod/exp21_manipulation_check.py','pod/spans_exp12.json','detector.py'):
        path = HARNESS/relative
        findings['source_hashes'][str(path.relative_to(ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
    findings['passed'] = sum(x['passed'] for x in findings['checks'])
    findings['total'] = len(findings['checks'])
    findings['all_passed'] = findings['passed'] == findings['total']
    (HERE/'REVIEW_DIAGNOSTICS_A2_FIXED.json').write_text(json.dumps(findings,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(findings,indent=2))
    if not findings['all_passed']:
        raise SystemExit(1)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
