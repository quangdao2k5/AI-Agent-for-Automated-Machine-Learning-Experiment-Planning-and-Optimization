"""Freeze data/matrix before outcomes; optionally measure nine CPU baselines only."""
import argparse
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.matched_v1.data import BASE, DATASETS, SEEDS, bundle
from scripts.grounded_groups import data_profile
from scripts.grounded_suite import read, sha
from src.storage import write_json_atomic
from src.proposer import INITIAL_CONFIG_KWARGS
from src.schemas import ExperimentConfig
from src.runner import run_experiment


def prepare():
    policy = read(ROOT / 'configs/grounded_cost_policy_v2.json')
    cases, sessions = [], []
    for did in DATASETS:
        for seed in SEEDS:
            b = bundle(did, seed)
            cid = f'openml_{did}_seed_{seed}'
            group = 'maximize__' + data_profile(b['partition_metadata'])
            cap = policy['groups'][group]['cap_usd']
            cases.append({'case_id': cid, 'data_id': did, 'seed': seed, 'group': group,
                          'cap_usd': cap, **{k: b[k] for k in ('data', 'split', 'metadata',
                                                              'partition_metadata', 'confirmation_folds')}})
            for repeat in (1, 2):
                # Alternate order by predeclared index, never by measured outcome.
                arms = ('with_feedback', 'without_feedback')
                if (len(cases) + repeat) % 2:
                    arms = arms[::-1]
                for arm in arms:
                    sessions.append({'id': f'{cid}/{arm}/repeat_{repeat}', 'case_id': cid,
                                     'method': arm, 'repeat': repeat, 'cap_usd': cap})
            for method in ('random_search', 'optuna_tpe', 'rule_based'):
                sessions.append({'id': f'{cid}/{method}/repeat_1', 'case_id': cid,
                                 'method': method, 'repeat': 1, 'cap_usd': 0})
    total = round(sum(s['cap_usd'] for s in sessions), 8)
    contract = {'version': 'matched-feedback-v1-matrix', 'objective': 'maximize',
                'cases': cases, 'sessions': sessions, 'model': policy['model'],
                'max_ml_slots': 24, 'confirmation_max_extra_cv': 6,
                'max_output_tokens': 4000, 'timeout_seconds': 120,
                'total_session_caps_usd': total, 'paid_execution_authorized': False,
                'policy_sha256': sha(ROOT / 'configs/grounded_cost_policy_v2.json'),
                'primary': 'paired final-test macro-F1: with minus without feedback; average repeats within split then splits within dataset; equal weight per dataset',
                'secondary': ['delta versus initial LR/random/rule/TPE', 'CV trajectory',
                              'API usage/cap stops', 'invalid/equivalent proposals', 'evidence correctness'],
                'test_gate': 'all 63 searches terminal and all selections locked before any test score is read',
                'limitations': '3 datasets, dependent splits, stochastic API repeats not controlled random seeds; no universal or significance claim from treating 18 pairs as independent datasets',
                'climate_scope': 'new simulations in the same mixture of ensembles, not unseen-ensemble extrapolation',
                'sources': {str(p.relative_to(ROOT)): sha(p) for p in
                            [Path(__file__), ROOT / 'scripts/matched_v1/data.py',
                             ROOT / 'src/data_manager.py', ROOT / 'configs/experiment_space.json']}}
    dest = BASE / 'matrix.json'
    if dest.exists():
        if read(dest) != contract:
            raise ValueError('Frozen matrix differs; create a version instead of overwriting')
    else:
        write_json_atomic(dest, contract)
        for name in contract['sources']:
            path = BASE / 'source_archive' / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((ROOT / name).read_bytes())
    return contract


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--baselines', action='store_true')
    args = p.parse_args()
    matrix = prepare()
    if args.baselines:
        for case in matrix['cases']:
            folder = BASE / 'initial' / case['case_id']
            folder.mkdir(parents=True, exist_ok=True)
            result_path = folder / 'result.json'
            if result_path.exists():
                continue
            marker = folder / 'started.json'
            if marker.exists():
                raise ValueError('Interrupted CPU run requires inspection: ' + str(folder))
            config = ExperimentConfig(**INITIAL_CONFIG_KWARGS,
                                      dataset=f"openml_{case['data_id']}", seed=case['seed'],
                                      experiment_id='initial_lr')
            write_json_atomic(marker, {'config': config.to_dict(), 'matrix_sha256': sha(BASE / 'matrix.json')})
            b = bundle(case['data_id'], case['seed'])
            result = run_experiment(config, b['X'], b['y'], b['folds'], list(b['X'].columns), [], timeout=120)
            write_json_atomic(result_path, result.to_dict())
            print(case['case_id'], result.status, result.mean_cv_macro_f1, flush=True)
    print(json.dumps({'cases': len(matrix['cases']), 'sessions': len(matrix['sessions']),
                      'llm_sessions': 36, 'total_session_caps_usd': matrix['total_session_caps_usd'],
                      'api_calls': 0, 'test_evaluated': False}))


if __name__ == '__main__':
    main()
