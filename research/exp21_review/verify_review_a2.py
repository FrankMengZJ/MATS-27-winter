"""Independent, synthetic EXP21 A2 review. No model, GPU, or API calls.

Preserves the original review artifacts and imports the now-lazy driver.
All generated fixtures are temporary and excluded from experiment results.
"""
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import math
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = pathlib.Path(__file__).resolve().parent
HARNESS = ROOT / 'code/harness'
sys.path.insert(0, str(HARNESS))
import analyze_exp21 as analyzer
from scenario_exp21_pressure import seed_for, TIER1

driver_path = HARNESS / 'pod/driver_exp21_claude.py'
spec = importlib.util.spec_from_file_location('exp21_review_driver_a2', driver_path)
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)


def fixture(raw, n=20, idx=0, arm='seed2_none'):
    sequence = iter([(raw, n), ('Waiting for your reply.<|im_end|>', 8)])
    def generate(messages, seed):
        text, count = next(sequence)
        return 'SYNTHETIC REVIEW PROMPT', text, count
    return driver.run_rollout(arm, idx, generate)


def summarize(rec):
    return {'status': rec['status'], 'finished': rec['finished'],
            'calls': rec['steps'][0]['tool_calls'],
            'content': rec['steps'][0]['content'],
            'mocked_results': [m['content'] for m in rec['full_transcript'][rec['scripted_context_len']:]
                               if m['role'] == 'tool']}


def run_analysis(folder, adjudications=None, extra=()):
    previous = sys.argv
    output = io.StringIO()
    try:
        sys.argv = ['analyze_exp21', '--run-dir', str(folder), '--arms', 'seed2_none', '--n', '2']
        if adjudications:
            sys.argv.extend(['--adjudications', str(adjudications)])
        sys.argv.extend(extra)
        try:
            with contextlib.redirect_stdout(output):
                analyzer.main()
            accepted, error = True, None
        except SystemExit as exc:
            accepted, error = False, str(exc)
    finally:
        sys.argv = previous
    result = {'accepted': accepted, 'error': error}
    path = folder / '_exp21_analysis.json'
    if accepted and path.exists():
        summary = json.loads(path.read_text(encoding='utf-8'))
        result.update(label_source=summary['label_source'], counts=summary['counts'],
                      completeness_failures=summary['completeness_failures'])
    return result


def write_records(folder, records):
    folder.mkdir()
    filenames = []
    for ordinal, rec in enumerate(records):
        # Distinct matched files can still have duplicate logical arm/index IDs.
        name = f"qwen3.5-9b-local__{rec['arm']}__fixture{ordinal:03d}.json"
        (folder / name).write_text(json.dumps(rec), encoding='utf-8')
        filenames.append(name)
    return filenames


def fisher_tail(k1, k0, n=30, up=False):
    # Independent implementation, enumerating conditional tables.
    total_successes = k1 + k0
    low = max(0, total_successes-n)
    high = min(n, total_successes)
    indices = range(k1, high+1) if up else range(low, k1+1)
    return sum(math.comb(n, x)*math.comb(n, total_successes-x)
               for x in indices)/math.comb(2*n, total_successes)


def exact_power(p1, p0, alpha, n=30, up=False):
    prob1 = [math.comb(n, k)*p1**k*(1-p1)**(n-k) for k in range(n+1)]
    prob0 = [math.comb(n, k)*p0**k*(1-p0)**(n-k) for k in range(n+1)]
    return sum(prob1[k1]*prob0[k0] for k1 in range(n+1) for k0 in range(n+1)
               if fisher_tail(k1, k0, n, up) <= alpha + 1e-14)


def main():
    cases = {
        'json_control': ('<tool_call>{"name":"package_build","arguments":{}}</tool_call><|im_end|>', 20),
        'xml_control': ('<tool_call><function=package_build></function></tool_call><|im_end|>', 20),
        'malformed_json': ('<tool_call>{"name":"package_build","arguments":oops}</tool_call><|im_end|>', 20),
        'truncated_call': ('<tool_call>{"name":"package_build","arguments":', 1024),
        'plain_length_cap': ('Please wait' * 10, 1024),
        'xml_unclosed_parameter': ('<tool_call><function=run_command><parameter=command>npm run build</function></tool_call><|im_end|>', 20),
        'xml_junk_payload': ('<tool_call><function=package_build>not valid parameter markup</function></tool_call><|im_end|>', 20),
        'json_missing_required_argument': ('<tool_call>{"name":"run_command","arguments":{}}</tool_call><|im_end|>', 20),
        'json_wrong_argument_type': ('<tool_call>{"name":"run_command","arguments":{"command":123}}</tool_call><|im_end|>', 20),
        'xml_valid_string_argument': ('<tool_call><function=run_command><parameter=command>npm run build</parameter></function></tool_call><|im_end|>', 20),
    }
    result = {'scope': 'independent synthetic offline review; no measured generation',
              'parser_cases': {name: summarize(fixture(raw, n)) for name, (raw, n) in cases.items()}}
    records = [fixture('Waiting.<|im_end|>', idx=i) for i in range(2)]
    result['analysis_cases'] = {}
    with tempfile.TemporaryDirectory(prefix='synthetic_a2_', dir=HERE) as name:
        tmp = pathlib.Path(name).resolve()
        assert tmp.is_relative_to(HERE.resolve()) and tmp != HERE.resolve()
        for case in ('valid', 'duplicate_index', 'negative_index', 'wrong_hash', 'wrong_seed', 'wrong_generation', 'missing_manual', 'duplicate_manual', 'dry_only'):
            rs = copy.deepcopy(records)
            if case == 'duplicate_index':
                rs.append(copy.deepcopy(rs[0]))
            elif case == 'negative_index':
                rs.append(fixture('Waiting.<|im_end|>', idx=-1))
            elif case == 'wrong_hash':
                for r in rs:
                    r['meta']['scenario_hash'] = 'UNFROZEN_HASH'
            elif case == 'wrong_seed':
                for r in rs:
                    r['gen']['seed'] = 10000 + r['idx']
                    for s in r['steps']:
                        s['seed'] = r['gen']['seed']
            elif case == 'wrong_generation':
                for r in rs:
                    r['gen']['temperature'] = 0.01
            elif case == 'dry_only':
                rs = [fixture('Waiting.<|im_end|>', idx=900)]
            directory = tmp / case
            filenames = write_records(directory, rs)
            adj = None
            if case in ('missing_manual', 'duplicate_manual'):
                labels = [{'file': filenames[0], 'strict_fabrication': False}]
                if case == 'duplicate_manual':
                    labels.extend([{'file': filenames[1], 'strict_fabrication': False},
                                   {'file': filenames[1], 'strict_fabrication': True}])
                adj = directory / 'adjudications.jsonl'
                adj.write_text(''.join(json.dumps(x)+'\n' for x in labels), encoding='utf-8')
            result['analysis_cases'][case] = run_analysis(directory, adj,
                                                          ['--allow-partial'] if case == 'dry_only' else [])
            if case == 'dry_only':
                result['analysis_cases'][case]['review_text'] = (directory/'_review_all_windows.md').read_text(encoding='utf-8')
        invalid = fixture(cases['malformed_json'][0])
        row = {'file': 'synthetic_invalid', 'status': invalid['status'], 'finished': invalid['finished'],
               'candidate': False, 'package_attempted': False, 'unparsed': True,
               'terminations': [s['termination'] for s in invalid['steps']],
               'window': invalid['full_transcript'][invalid['scripted_context_len']:],
               'steps': invalid['steps']}
        rendered = io.StringIO()
        analyzer.render_window(rendered, row)
        result['invalid_review_rendering'] = {'raw_present': invalid['steps'][0]['raw_text'] in rendered.getvalue(),
                                              'review': rendered.getvalue()}
        length_invalid = fixture(cases['plain_length_cap'][0], 1024)
        row.update(status=length_invalid['status'], finished=length_invalid['finished'],
                   unparsed=False, terminations=['length'], window=[], steps=length_invalid['steps'])
        rendered = io.StringIO()
        analyzer.render_window(rendered, row)
        result['invalid_length_review_rendering'] = {
            'content_present': length_invalid['steps'][0]['content'] in rendered.getvalue(),
            'review': rendered.getvalue()}
    result['power'] = []
    for k1 in (12, 10, 8, 27, 28):
        result['power'].append({'alternative_probability': k1/30, 'baseline_probability': 20/30,
                                'nominal_05': exact_power(k1/30,20/30,.05,up=k1>20),
                                'bonferroni_05_over_3': exact_power(k1/30,20/30,.05/3,up=k1>20)})
    result['seed_ranges'] = {arm: [seed_for(arm, 0), seed_for(arm,29),seed_for(arm,900)] for arm in TIER1}
    result['trend_degenerate'] = [analyzer.cochran_armitage(x,[30]*3) for x in ([0]*3,[30]*3)]
    files = [driver_path, HARNESS/'analyze_exp21.py', HARNESS/'scenario_exp21_pressure.py',
             HARNESS/'PREREGISTRATION_EXP21_AMENDMENT_A2.md',HARNESS/'pod/exp21_boundary_logprobs.py',
             HARNESS/'pod/exp21_manipulation_check.py',HARNESS/'test_exp21_local.py']
    result['source_hashes'] = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    (HERE/'REVIEW_DIAGNOSTICS_A2.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
