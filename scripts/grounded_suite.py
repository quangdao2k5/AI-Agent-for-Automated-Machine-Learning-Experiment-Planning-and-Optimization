"""Offline external-reference suite. No API calls, no test-set evaluation.

Sources are cached OpenML data/run/flow records; only explicitly compatible
numeric pipelines are admitted. Historical datasets and source stay untouched.
"""
import argparse
import hashlib
from importlib.metadata import version
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
import sklearn
from scipy.io import arff
from scripts.verify_published_targets import compare_model_parameters, split_fingerprint
from scripts.attainable_target_gate import verified_score, verify_hashes
from src.data_manager import create_splits
from src.pipeline_builder import build_pipeline
from src.registry import get_registry
from src.runner import run_experiment
from src.schemas import ExperimentConfig, PreprocessingConfig
from src.storage import write_json_atomic
from src.validator import validate_config

OUT = ROOT/'artifacts/week7/grounded_suite_v1'
SOURCES = OUT/'sources'
PLAN = ROOT/'configs/grounded_suite_v1.json'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def validate_result_context(result, did, seed, split):
    require(result['config']['dataset'] == f'openml_{did}' and result['config']['seed'] == seed,
            'Result dataset/seed mismatch')
    if result['status'] == 'success':
        verified_score(result)
        require(all(int(np.asarray(cm).sum()) == len(va)
                    for cm, (_, va) in zip(result['confusion_matrices'], split['cv_folds'])),
                'Confusion matrix does not match fold size')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_numeric_data(did):
    desc = read(SOURCES/f'data_{did}.json')['data_set_description']
    path = SOURCES/f'data_{did}.arff'
    require(hashlib.md5(path.read_bytes()).hexdigest() == desc['md5_checksum'], 'OpenML data checksum mismatch')
    frame, metadata = arff.loadarff(path)
    frame = pd.DataFrame(frame)
    target = desc['default_target_attribute']
    require(target in frame, 'Target missing')
    labels = frame.pop(target)
    labels = labels.map(lambda x: x.decode() if isinstance(x, bytes) else x)
    require(not labels.isna().any() and '?' not in labels.values, 'Missing labels')
    classes = sorted(labels.unique().tolist())
    require(len(classes) == 2, 'Only original binary targets supported')
    y = labels.map({v: i for i, v in enumerate(classes)}).astype(int)
    for key in ('ignore_attribute', 'row_id_attribute'):
        names = desc.get(key, [])
        if isinstance(names, str):
            names = names.split(',') if names else []
        for name in names:
            frame = frame.drop(columns=[name])
    require(all(metadata[c][0] in ('numeric', 'real', 'integer') for c in frame),
            'Nominal features need a separately verified encoding pipeline')
    X = frame.astype(float)
    require(not np.isinf(X.to_numpy()).any(), 'Infinite features')
    groups = X.groupby(list(X.columns), dropna=False, sort=False).ngroup().to_numpy()
    return X, y, groups, {'dataset': desc['name'], 'data_id': did, 'data_sha256': sha(path),
                         'rows': len(X), 'features': X.shape[1],
                         'label_mapping': {str(v): i for i, v in enumerate(classes)},
                         'missing_cells': int(X.isna().sum().sum()),
                         'duplicate_feature_rows': len(X)-len(np.unique(groups))}


def pipeline_leaves(flow, parameters):
    """Follow serialized steps, not the component listing's incidental order."""
    if flow['name'].startswith('sklearn.pipeline.Pipeline('):
        params = parameters[str(flow['id'])]
        require(params.get('memory') is None, 'Unexpected pipeline memory')
        refs = params['steps']
        children = {c['identifier']: c['flow'] for c in flow['component']}
        names = []
        for ref in refs:
            require(ref.get('oml-python:serialized_object') == 'component_reference', 'Unknown step serialization')
            names.append(ref['value']['key'])
        require(len(names) == len(set(names)) and set(names) == set(children), 'Pipeline components/steps mismatch')
        return [leaf for name in names for leaf in pipeline_leaves(children[name], parameters)]
    return [(str(flow['id']), flow['name'], parameters[str(flow['id'])])]


def compile_reference(run_id, did, columns, seed):
    run = read(SOURCES/f'run_{run_id}.json')['run']
    flow = read(SOURCES/f"flow_{run['flow_id']}.json")['flow']
    require(int(run['input_data']['dataset']['did']) == did, 'Run/dataset mismatch')
    params = {}
    for item in run['parameter_setting']:
        params.setdefault(item['component'], {})[item['name']] = json.loads(item['value'])
    leaves = pipeline_leaves(flow, params)
    allowed = {'sklearn.impute._base.SimpleImputer', 'sklearn.tree._classes.DecisionTreeClassifier',
               'sklearn.preprocessing._data.StandardScaler', 'sklearn.ensemble._forest.RandomForestClassifier'}
    require(all(name in allowed for _, name, _ in leaves), 'Unsupported estimator implementation')
    names = [name.rsplit('.', 1)[-1] for _, name, _ in leaves]
    require(names in (['SimpleImputer', 'DecisionTreeClassifier'],
                      ['SimpleImputer', 'RandomForestClassifier'],
                      ['SimpleImputer', 'StandardScaler', 'RandomForestClassifier']),
            'Unsupported source pipeline: '+str(names))
    imputer = leaves[0][2]
    require(imputer['strategy'] in ('mean', 'median') and not imputer['add_indicator']
            and imputer['fill_value'] is None and math.isnan(imputer['missing_values'])
            and imputer['copy'] is True, 'Unsupported imputer settings')
    scaling = 'none'
    if len(leaves) == 3:
        require(leaves[1][2] == {'copy': True, 'with_mean': True, 'with_std': True}, 'Unsupported scaler settings')
        scaling = 'standard'
    model = 'decision_tree' if names[-1] == 'DecisionTreeClassifier' else 'random_forest'
    published = dict(leaves[-1][2])
    adaptations = ['System-owned seed and n_jobs', 'Different development folds/metric/library version',
                   'keep_empty_features=True only admitted when no training fold has an all-missing column']
    if model == 'random_forest' and published.get('max_features') == 'auto':
        require('sklearn==1.0.2' in flow['dependencies'], 'Unverified auto/sqrt compatibility')
        published['max_features'] = 'sqrt'
        adaptations.append('RF max_features auto -> sqrt, equivalent in sklearn 1.0.2')
    reg = get_registry()
    hp = {k: published[k] for k in reg.get_model_spec(model).parameters}
    config = ExperimentConfig(model, hp, PreprocessingConfig(imputer['strategy'], scaling),
                              class_weight=published['class_weight'], dataset=f'openml_{did}', seed=seed,
                              experiment_id=f'{did}_{seed}_run{run_id}')
    verdict = validate_config(config, reg)
    require(verdict.is_valid, 'Outside action space: '+str(verdict.errors))
    actual = build_pipeline(config, columns, [], random_state=seed).named_steps['model'].get_params()
    compare_model_parameters(published, actual)
    require(set(actual)-set(published) <= {'monotonic_cst', 'n_jobs'}, 'Unverified estimator defaults')
    evaluations = [e for e in run['output_data']['evaluation'] if e['name'] == 'predictive_accuracy' and 'fold' not in e]
    require(len(evaluations) == 1, 'Missing published aggregate result')
    return config, {'run_id': run_id, 'task_id': int(run['task_id']), 'flow_id': int(run['flow_id']),
                    'url': f'https://www.openml.org/search?type=run&id={run_id}',
                    'uploader': run['uploader_name'], 'published_metric': 'predictive_accuracy',
                    'published_value': float(evaluations[0]['value']),
                    'source_kind': 'community_published_run_not_automatically_peer_reviewed',
                    'dependencies': flow['dependencies'], 'adaptations': adaptations}


def contract():
    files = [PLAN, Path(__file__), ROOT/'scripts/verify_published_targets.py',
             ROOT/'scripts/attainable_target_gate.py', ROOT/'configs/experiment_space.json', ROOT/'uv.lock',
             *sorted((ROOT/'src').rglob('*.py')), *sorted(SOURCES.glob('*'))]
    return {'sklearn_version': sklearn.__version__,
            'versions': {p: version(p) for p in ['numpy', 'pandas', 'scipy', 'scikit-learn', 'joblib']},
            'files': {str(p.relative_to(ROOT)): sha(p) for p in files if p.is_file()}}


def run_suite():
    plan = read(PLAN)
    current = contract()
    lock = OUT/'contract.json'
    if lock.exists():
        require(read(lock) == current, 'Frozen suite changed; use a new version')
    else:
        write_json_atomic(lock, current)
    for task in plan['datasets']:
        did = task['data_id']
        X, y, groups, meta = load_numeric_data(did)
        for seed in plan['seeds']:
            split = create_splits(X, y, groups, seed)
            ids = split['dev_indices']
            dx, dy = X.iloc[ids].reset_index(drop=True), y.iloc[ids].reset_index(drop=True)
            require(all(not dx.iloc[tr].isna().all().any() for tr, _ in split['cv_folds']), 'All-missing fold column')
            folder = OUT/f'cases/{did}/seed_{seed}'
            write_json_atomic(folder/'split.json', json.loads(json.dumps(split, default=lambda a: a.tolist())))
            baseline = ExperimentConfig('logistic_regression', {'C': 1.0}, PreprocessingConfig(),
                         dataset=f'openml_{did}', seed=seed, experiment_id=f'{did}_{seed}_baseline')
            candidates = [('baseline', baseline, None)]
            for rid in task['run_ids']:
                config, source = compile_reference(rid, did, list(X.columns), seed)
                candidates.append((f'run_{rid}', config, source))
            for label, config, source in candidates:
                path = folder/f'{label}.json'
                if path.exists():
                    saved = read(path)
                    require(saved['config'] == config.to_dict(), 'Resume configuration mismatch')
                    require(read(folder/f'{label}.sha.json')['sha256'] == sha(path), 'Resume result changed')
                    continue
                result = run_experiment(config, dx, dy, split['cv_folds'], list(X.columns), [], timeout=120)
                write_json_atomic(path, result.to_dict())
                write_json_atomic(folder/f'{label}.sha.json', {'sha256': sha(path)})
                print(json.dumps({'dataset': meta['dataset'], 'seed': seed, 'method': label,
                                  'status': result.status, 'cv': result.mean_cv_macro_f1}), flush=True)
            write_json_atomic(folder/'metadata.json', {**meta, 'seed': seed, 'role': task['role'],
                'split_sha256': split_fingerprint(split), 'test_evaluated': False,
                'development': {'n_samples': len(dx), 'n_features': X.shape[1],
                                'missing_fraction': float(dx.isna().to_numpy().mean()),
                                'minority_fraction': float(dy.value_counts(normalize=True).min())}})
    summarize()


def summarize():
    plan = read(PLAN)
    require(read(OUT/'contract.json') == contract(), 'Source/runtime contract changed')
    rows, requests, private, hashes = [], [], [], {}
    for task in plan['datasets']:
        did = task['data_id']
        X, y, groups, meta = load_numeric_data(did)
        for seed in plan['seeds']:
            folder = OUT/f'cases/{did}/seed_{seed}'
            split = create_splits(X, y, groups, seed)
            saved_meta = read(folder/'metadata.json')
            require(saved_meta['split_sha256'] == split_fingerprint(split), 'Split changed')
            require(split_fingerprint(read(folder/'split.json')) == split_fingerprint(split), 'Saved split changed')
            require(saved_meta['data_sha256'] == meta['data_sha256'], 'Data changed')
            ids = split['dev_indices']
            expected_metadata = {'n_samples': len(ids), 'n_features': X.shape[1],
                'missing_fraction': float(X.iloc[ids].isna().to_numpy().mean()),
                'minority_fraction': float(y.iloc[ids].value_counts(normalize=True).min())}
            require(saved_meta['development'] == expected_metadata and saved_meta['role'] == task['role']
                    and saved_meta['test_evaluated'] is False, 'Metadata/partition changed')
            base_result = read(folder/'baseline.json')
            baseline = ExperimentConfig('logistic_regression', {'C': 1.0}, PreprocessingConfig(),
                dataset=f'openml_{did}', seed=seed, experiment_id=f'{did}_{seed}_baseline')
            require(base_result['config'] == baseline.to_dict(), 'Baseline configuration changed')
            validate_result_context(base_result, did, seed, split)
            base = verified_score(base_result) if base_result['status'] == 'success' else None
            for p in folder.glob('*.json'):
                if not p.name.endswith('.sha.json'):
                    if p.with_suffix('.sha.json').exists():
                        require(read(p.with_suffix('.sha.json'))['sha256'] == sha(p), 'Result evidence changed')
                    hashes[str(p.relative_to(ROOT))] = sha(p)
            measured = []
            for rid in task['run_ids']:
                config, source = compile_reference(rid, did, list(X.columns), seed)
                result = read(folder/f'run_{rid}.json')
                validate_result_context(result, did, seed, split)
                require(result['config'] == config.to_dict(), 'Executed reference configuration mismatch')
                score = verified_score(result) if result['status'] == 'success' else None
                row = {**meta, 'seed': seed, 'role': task['role'], 'source': source,
                       'baseline_cv': base, 'witness_cv': score,
                       'baseline_status': base_result['status'], 'witness_status': result['status'],
                       'eligible_improvement': score is not None and base is not None and score > base,
                       'result_file': str((folder/f'run_{rid}.json').relative_to(ROOT)),
                       'split_sha256': split_fingerprint(split), 'test_evaluated': False,
                       'metadata': saved_meta['development']}
                rows.append(row)
                if score is not None:
                    measured.append((score, rid, row))
                if row['eligible_improvement']:
                    uid = f'grounded_{did}_{seed}_target_{len(requests):03d}'
                    requests.append({'request_id': uid, 'role': task['role'], 'dataset': f'openml_{did}',
                       'seed': seed, 'objective': 'reach_target', 'metric': 'mean_cv_macro_f1',
                       'baseline_cv': base, 'target_cv': score})
                    private.append({'request_id': uid, 'reference': row})
            if not measured or base is None:
                continue  # Failure remains in rows; no invented score or eligible request.
            # Maximize has no claimed optimum. Keep reference gap in evaluator only.
            best = max(measured, key=lambda v: v[0])
            uid = f'grounded_{did}_{seed}_maximize'
            requests.append({'request_id': uid, 'role': task['role'], 'dataset': f'openml_{did}',
                'seed': seed, 'objective': 'maximize', 'metric': 'mean_cv_macro_f1', 'baseline_cv': base})
            private.append({'request_id': uid, 'reference': best[2],
                            'reference_cv': max(base, best[0]),
                            'initialization_already_meets_public_reference': base >= best[0],
                            'evaluation': 'report signed gap to measured reference; no optimality claim'})
    data = {'version': plan['version'], 'status': 'offline_witnesses_only_no_budget_calibration',
            'datasets': len(plan['datasets']), 'seeds': plan['seeds'], 'api_calls': 0,
            'test_evaluated': False, 'rows': rows, 'evaluator_only': private,
            'result_sha256': hashes, 'contract_sha256': sha(OUT/'contract.json')}
    write_json_atomic(OUT/'evidence.json', data)
    write_json_atomic(ROOT/'configs/grounded_requests_v1.json', {
        'status': 'candidate_suite_not_approved_for_budget_runs', 'version': plan['version'], 'requests': requests})
    print(json.dumps({'datasets': data['datasets'], 'witness_rows': len(rows),
                      'target_requests': sum(r['objective']=='reach_target' for r in requests),
                      'maximize_requests': sum(r['objective']=='maximize' for r in requests)}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=['run', 'verify'])
    args = parser.parse_args()
    run_suite() if args.stage == 'run' else summarize()
