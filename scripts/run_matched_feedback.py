"""Run the fixed paired matrix with per-case caps and a separate new ledger."""
import argparse
import fcntl
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.matched_v1.data import BASE, bundle
from scripts.matched_v1.runner import run_llm, TERMINAL
from scripts.selection_v2.client import RequestBudgetClient
from scripts.grounded_suite import read, sha
from scripts.run_budget_calibration import read_rows
from scripts.grounded_runtime.budget import spend
from src.schemas import ExperimentResult
from src.storage import write_json_atomic


def freeze():
    matrix = read(BASE / 'matrix.json')
    for name, digest in matrix['sources'].items():
        if sha(ROOT/name) != digest:
            raise ValueError('Frozen data preparation changed: '+name)
    auth = read(BASE/'authorization.json')
    if auth['matrix_sha256'] != sha(BASE/'matrix.json') or auth['total_cap_usd'] != matrix['total_session_caps_usd']:
        raise ValueError('Authorization is for a different matrix')
    if auth['basis'] != 'user_approved_listed_matrix_with_existing_per_case_caps':
        raise ValueError('Missing user authorization')
    config = {'prior_ledgers': [], 'shared_cap_usd': matrix['total_session_caps_usd'],
              'stage_cap_usd': matrix['total_session_caps_usd'], 'max_stage_api_attempts': 36*23*2,
              'model': matrix['model'], 'max_output_tokens': 4000, 'api_timeout_seconds': 300}
    profile = read(ROOT/'artifacts/week7/model_selection_v2/profiles.json')['reference']
    paths = [*sorted((ROOT/'src').rglob('*.py')), *sorted((ROOT/'scripts/matched_v1').glob('*.py')),
             *sorted((ROOT/'scripts/quality_v1').glob('*.py')), ROOT/'scripts/planning_v5/runtime.py',
             *sorted((ROOT/'scripts/grounded_runtime_v4').glob('*.py')),
             *sorted((ROOT/'scripts/grounded_runtime_v3').glob('*.py')),
             ROOT/'scripts/selection_v2/client.py', ROOT/'scripts/selection_v2/guard.py',
             ROOT/'scripts/grounded_runtime/budget.py', ROOT/'scripts/policy_json_adapter.py',
             ROOT/'configs/experiment_space.json', Path(__file__)]
    contract = {'matrix_sha256': sha(BASE/'matrix.json'), 'authorization_sha256': sha(BASE/'authorization.json'),
                'config': config, 'profile': profile, 'sources': {str(p.relative_to(ROOT)): sha(p) for p in paths}}
    path = BASE/'runtime_contract.json'
    if path.exists():
        if read(path) != contract:
            raise ValueError('Runtime changed; do not mix versions')
    else:
        write_json_atomic(path, contract)
        for name in contract['sources']:
            dest = BASE/'source_archive'/name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes((ROOT/name).read_bytes())
    return matrix, contract


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--limit', type=int, default=2, help='Total prefix of the fixed 36-session LLM order')
    parser.add_argument('--recover-cpu', action='store_true')
    args = parser.parse_args()
    if not 1 <= args.limit <= 36:
        raise ValueError('Session limit must be within frozen matrix')
    matrix, contract = freeze()
    sessions = [s for s in matrix['sessions'] if s['method'] in ('with_feedback','without_feedback')][:args.limit]
    if not args.live:
        print(json.dumps({'preflight': 'ok', 'prefix_sessions': len(sessions),
                          'prefix_caps_usd': round(sum(s['cap_usd'] for s in sessions),8), 'api_calls':0}))
        return
    with (BASE/'.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX|fcntl.LOCK_NB)
        for session in sessions:
            folder = BASE/'sessions'/session['id']
            path = folder/'state.json'
            if path.exists() and read(path)['status'] in TERMINAL:
                continue
            case = next(c for c in matrix['cases'] if c['case_id'] == session['case_id'])
            b = bundle(case['data_id'],case['seed'])
            if b['split'] != case['split'] or b['data'] != case['data']:
                raise ValueError('Data or split changed')
            initial = ExperimentResult.from_dict(read(BASE/'initial'/case['case_id']/'result.json'))
            client = RequestBudgetClient(ROOT, contract['config'], BASE/'ledger.jsonl', session['id'],
                                         profile=contract['profile'], case_cap=session['cap_usd'])
            print('Start',session['id'],flush=True)
            try:
                result = run_llm(session,case,b,initial,folder,client,recover_cpu=args.recover_cpu)
                print('End',session['id'],result['status'],len(result['results']),flush=True)
            finally:
                rows = read_rows(BASE/'ledger.jsonl')
                write_json_atomic(BASE/'cost.json', {'usage_usd':float(spend(rows,False)),
                        'budget_usd':float(spend(rows)), 'authorized_matrix_cap_usd': matrix['total_session_caps_usd'],
                        'prior_study_excluded':True, 'requests':len(rows)})


if __name__ == '__main__':
    main()
