"""Verify public configurations, then measure witnesses on project dev folds.

No LLM, no network, no test-set scoring. Published accuracy is never used as macro-F1.
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
import sklearn
from scipy.io import arff
from src.data_manager import load_dataset, get_or_create_splits
from src.pipeline_builder import build_pipeline
from src.registry import get_registry
from src.runner import run_experiment
from src.schemas import ExperimentConfig, PreprocessingConfig
from src.storage import write_json_atomic
from src.validator import validate_config

OUT = ROOT / 'artifacts/week7/attainable_targets'
SOURCES = OUT / 'sources'
SPECS = {
    10592022: ('decision_tree', '19355', {'max_depth': None, 'min_samples_leaf': 1}),
    10592043: ('knn', '19363', {'n_neighbors': 5, 'weights': 'uniform', 'p': 2}),
    'schmitz_rf_no_smote': ('random_forest', None,
                          {'n_estimators': 100, 'max_depth': None,
                           'min_samples_leaf': 1, 'max_features': 'sqrt'}),
}


def split_fingerprint(split):
    """Hash persisted indices consistently whether loaded as lists or numpy arrays."""
    return hashlib.sha256(json.dumps(split, sort_keys=True,
                                     default=lambda value: value.tolist()).encode()).hexdigest()


def compare_model_parameters(published, actual):
    """All source estimator params must match, except explicitly system-owned ones."""
    differences = {}
    for key, value in published.items():
        if key in ('random_state', 'n_jobs'):
            continue
        if key not in actual or value != actual[key]:
            differences[key] = {'published': value, 'runtime': actual.get(key)}
    if differences:
        raise ValueError('Published estimator outside runtime configuration: '+str(differences))


def source_config(run_id, seed, columns):
    model, component, hp = SPECS[run_id]
    if run_id == 'schmitz_rf_no_smote':
        # Manually reviewed source section 3.1, NOT section 2's SMOTE experiments.
        source_path = SOURCES / 'schmitz_spambase.html'
        assert source_path.exists()
        config = ExperimentConfig(model, hp, PreprocessingConfig('mean', 'standard'), dataset='spambase', seed=seed)
        assert validate_config(config, get_registry()).is_valid
        actual = build_pipeline(config, columns, [], random_state=seed).named_steps['model'].get_params()
        compare_model_parameters({'n_estimators': 100, 'criterion': 'gini', 'max_depth': None,
            'min_samples_split': round(2.2), 'min_samples_leaf': round(1.0),
            'max_features': 'sqrt', 'max_leaf_nodes': None, 'min_weight_fraction_leaf': 0.0,
            'min_impurity_decrease': 0.0, 'bootstrap': True, 'oob_score': False,
            'warm_start': False, 'class_weight': None, 'ccp_alpha': 0.0, 'max_samples': None}, actual)
        return config, {'source_id': run_id, 'uploader': 'Matheus Schmitz',
            'run_url': 'https://matheus-schmitz.github.io/Algorithm_Optimization_Spam/',
            'source_kind': 'Public author notebook; not a peer-reviewed paper',
            'section': '3.1 K-Fold Cross-Validation for the Best Model, no SMOTE',
            'published_metric': 'mean validation classification error', 'published_score': 0.048098,
            'published_protocol': '5 shuffled folds on 80% training data; random split indices unavailable',
            'published_dependencies': 'sklearn 0.24.1',
            'adaptations': {'max_features': 'auto -> sqrt, equivalent for classifier in sklearn 0.24',
                            'parameter_derivation': 'round(2.2)=2 for min_samples_split; round(1.0)=1 for min_samples_leaf',
                            'random_state': {'published': None, 'project': seed},
                            'n_jobs': {'published': -1, 'project': 1},
                            'imputer': 'Added mean imputer; verified no missing cells so identity',
                            'evaluation': 'project 3 grouped development folds; not original 5-fold accuracy'}}
    run = json.loads((SOURCES / f'run_{run_id}.json').read_text())['run']
    flow = json.loads((SOURCES / f"flow_{run['flow_id']}.json").read_text())['flow']
    assert run['task_id'] == '43' and run['input_data']['dataset']['did'] == '44'
    components = {c['identifier']: c['flow']['name'] for c in flow['component']}
    assert set(components) == {'imputer', 'estimator'}
    assert components['imputer'] == 'sklearn.impute._base.SimpleImputer'
    expected = {'decision_tree': 'sklearn.tree._classes.DecisionTreeClassifier',
                'knn': 'sklearn.neighbors._classification.KNeighborsClassifier'}[model]
    assert components['estimator'] == expected
    pp = {r['name']: json.loads(r['value']) for r in run['parameter_setting'] if r['component'] == '19354'}
    assert pp['strategy'] == 'mean' and not pp['add_indicator'] and not pp['keep_empty_features']
    assert np.isnan(pp['missing_values']) and pp['fill_value'] is None and pp['copy'] is True
    # keep_empty_features differs, but cannot affect this dataset: no missing cells at all.
    config = ExperimentConfig(model, hp, PreprocessingConfig('mean', 'none'), dataset='spambase', seed=seed)
    assert validate_config(config, get_registry()).is_valid
    runtime = build_pipeline(config, columns, [], random_state=seed).named_steps['model'].get_params()
    published = {r['name']: json.loads(r['value']) for r in run['parameter_setting'] if r['component'] == component}
    compare_model_parameters(published, runtime)
    accuracy = next(float(e['value']) for e in run['output_data']['evaluation']
                    if e['name'] == 'predictive_accuracy' and 'fold' not in e)
    return config, {'run_id': run_id, 'run_url': f'https://www.openml.org/search?type=run&id={run_id}',
                    'flow_id': run['flow_id'], 'uploader': run['uploader_name'],
                    'published_metric': 'predictive_accuracy', 'published_score': accuracy,
                    'published_protocol': 'OpenML task 43, 10-fold CV',
                    'published_dependencies': flow['dependencies'],
                    'adaptations': {'random_state': {'published': published.get('random_state'), 'project': seed},
                                    'n_jobs': {'published': published.get('n_jobs'), 'project': runtime.get('n_jobs')},
                                    'imputer_keep_empty_features': 'false -> true; no missing data, verified no effect',
                                    'evaluation': 'project development only, 3 grouped folds; different from publication'}}


def main():
    loaded = load_dataset('spambase')
    X, y, groups, meta = loaded
    public, _ = arff.loadarff(SOURCES / 'spambase_openml.arff')
    names = public.dtype.names
    public_X = np.column_stack([public[c] for c in names[:-1]])
    public_y = np.array([int(v) for v in public[names[-1]]])
    assert np.array_equal(public_X, X.to_numpy()) and np.array_equal(public_y, y.to_numpy())
    assert not X.isna().any().any() and not meta['categorical_columns']
    source_hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in SOURCES.iterdir()
                     if p.name in ['run_10592022.json', 'run_10592043.json', 'flow_19353.json',
                                   'flow_19362.json', 'task_43.json', 'spambase_openml.arff', 'schmitz_spambase.html']}
    rows = []
    for seed in [42, 137, 2026]:
        split = get_or_create_splits('spambase', seed, loaded_data=loaded)
        ids = split['dev_indices']
        assert set(ids).isdisjoint(split['test_indices'])
        dev_X, dev_y = X.iloc[ids].reset_index(drop=True), y.iloc[ids].reset_index(drop=True)
        folds = split['cv_folds']
        base = ExperimentConfig('logistic_regression', {'C': 1.0}, PreprocessingConfig(), dataset='spambase', seed=seed)
        baseline = run_experiment(base, dev_X, dev_y, folds, list(X.columns), [], timeout=120)
        assert baseline.status == 'success'
        write_json_atomic(OUT / f'baseline_seed_{seed}.json', baseline.to_dict())
        for run_id in SPECS:
            config, source = source_config(run_id, seed, list(X.columns))
            measured = run_experiment(config, dev_X, dev_y, folds, list(X.columns), [], timeout=120)
            assert measured.status == 'success'
            result_path = OUT / f'witness_{run_id}_seed_{seed}.json'
            write_json_atomic(result_path, measured.to_dict())
            target = measured.mean_cv_macro_f1
            rows.append({'dataset': 'spambase', 'seed': seed, 'source': source,
                         'witness_config': config.to_dict(), 'target_cv': target,
                         'baseline_cv': baseline.mean_cv_macro_f1,
                         'above_initial_baseline': target > baseline.mean_cv_macro_f1,
                         'target_basis': 'exact measured witness macro-F1, not an invented improvement',
                         'fold_scores': measured.cv_scores['macro_f1'],
                         'result_file': str(result_path.relative_to(ROOT)),
                         'result_sha256': hashlib.sha256(result_path.read_bytes()).hexdigest(),
                         'data_sha256': meta['prepared_sha256'],
                         'split_sha256': split_fingerprint(split),
                         'test_evaluated': False})
            print(json.dumps({'run_id': run_id, 'seed': seed, 'target_cv': target,
                              'baseline_cv': baseline.mean_cv_macro_f1}), flush=True)
    sources = [*sorted((ROOT / 'src').rglob('*.py')), ROOT / 'configs/experiment_space.json',
               ROOT / 'uv.lock', Path(__file__)]
    certificate = {'status': 'verified_local_witnesses_not_a_budget_policy', 'date': '2026-11-03',
                   'api_calls': 0, 'test_evaluated': False, 'data_equal_to_openml': True,
                   'successful_ml_experiments': 3*(1+len(SPECS)), 'sklearn_version': sklearn.__version__,
                   'external_source_sha256': source_hashes,
                   'local_result_sha256': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                                           for p in sorted(OUT.glob('*_seed_*.json'))},
                   'runtime_source_sha256': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
                   'rows': rows,
                   'limitations': ['One dataset, three source configurations; not a full benchmark.',
                                   'Local scores are not reproductions of the published scores/protocols.',
                                   'Witnesses prove attainability on fixed CV, not an optimum or test generalization.',
                                   'Spambase now has reference CV observed; do not use it for prompt tuning.',
                                   'No new group caps have been calibrated.']}
    write_json_atomic(OUT / 'witnesses.json', certificate)


if __name__ == '__main__':
    main()
