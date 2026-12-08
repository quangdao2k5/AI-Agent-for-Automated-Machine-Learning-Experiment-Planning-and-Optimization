"""Additional public witnesses on the frozen suite's data/folds; no LLM calls."""
import argparse
import inspect
import sklearn
import sklearn.svm._base as svm_base
import json
import math
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import grounded_suite as base
from scripts.grounded_suite import read, sha, require, pipeline_leaves
from scripts.attainable_target_gate import verify_hashes, verified_score
from scripts.verify_published_targets import compare_model_parameters, split_fingerprint
from src.registry import get_registry
from src.pipeline_builder import build_pipeline
from src.schemas import ExperimentConfig, PreprocessingConfig
from src.validator import validate_config
from src.runner import run_experiment
from src.data_manager import create_splits
from src.storage import write_json_atomic

OUT = ROOT/'artifacts/week7/grounded_extension_v1'
SOURCES = OUT/'sources'
PLAN = ROOT/'configs/grounded_extension_v1.json'
MODELS = {'sklearn.svm._classes.SVC': 'svc',
          'sklearn.neighbors._classification.KNeighborsClassifier': 'knn',
          'sklearn.ensemble._forest.ExtraTreesClassifier': 'extra_trees'}


def compile_reference(rid, did, columns, seed):
    run = read(SOURCES/f'run_{rid}.json')['run']
    flow = read(SOURCES/f"flow_{run['flow_id']}.json")['flow']
    require(int(run['input_data']['dataset']['did']) == did, 'Run/dataset mismatch')
    params = {}
    for p in run['parameter_setting']:
        params.setdefault(p['component'], {})[p['name']] = json.loads(p['value'])
    leaves = pipeline_leaves(flow, params)
    names = [v[1] for v in leaves]
    require(len(names) in (2, 3) and names[0] == 'sklearn.impute._base.SimpleImputer'
            and names[-1] in MODELS, 'Unsupported source pipeline')
    if len(names) == 3:
        require(names[1] == 'sklearn.preprocessing._data.StandardScaler'
                and leaves[1][2] == {'copy': True, 'with_mean': True, 'with_std': True}, 'Unsupported scaler')
    imp = leaves[0][2]
    require(set(imp) <= {'strategy','add_indicator','copy','fill_value','keep_empty_features','missing_values','verbose'},
            'Unknown imputer parameter')
    require(imp['strategy'] in ('mean', 'median') and imp['add_indicator'] is False
            and imp['copy'] is True and imp['fill_value'] is None and math.isnan(imp['missing_values']),
            'Unsupported imputer configuration')
    model = MODELS[names[-1]]
    published = leaves[-1][2]
    reg = get_registry()
    config = ExperimentConfig(model, {k: published[k] for k in reg.get_model_spec(model).parameters},
          PreprocessingConfig(imp['strategy'], 'standard' if len(names) == 3 else 'none'),
          class_weight=published.get('class_weight'), dataset=f'openml_{did}', seed=seed,
          experiment_id=f'extension_{did}_{seed}_{rid}')
    verdict = validate_config(config, reg)
    require(verdict.is_valid, 'Outside registry: '+str(verdict.errors))
    actual = build_pipeline(config, columns, [], random_state=seed).named_steps['model'].get_params()
    if model == 'svc' and actual.get('probability') == 'deprecated':
        require(sklearn.__version__ == '1.9.1' and published.get('probability') is False,
                'Unverified probability alias')
        actual['probability'] = False  # 1.9.1 BaseLibSVM.fit sets _effective_probability=False.
    compare_model_parameters(published, actual)
    require(set(actual)-set(published) <= {'monotonic_cst', 'n_jobs'}, 'Unknown runtime default')
    evaluations = [e for e in run['output_data']['evaluation'] if e['name']=='predictive_accuracy' and 'fold' not in e]
    require(len(evaluations)==1, 'Missing published result')
    return config, {'run_id': rid, 'task_id': int(run['task_id']), 'flow_id': int(run['flow_id']),
        'url': f'https://www.openml.org/search?type=run&id={rid}', 'published_metric': 'predictive_accuracy',
        'published_value': float(evaluations[0]['value']), 'source_kind': 'community_published_run',
        'dependencies': flow['dependencies'], 'adaptations': ['System-owned seed/n_jobs',
        'Project development split/metric and current sklearn',
        'SVC probability=deprecated means False in pinned sklearn 1.9.1',
        'keep_empty_features difference allowed only without all-missing training columns']}


def execute(stage):
    plan = read(PLAN)
    verify_hashes(ROOT, read(base.OUT/'contract.json')['files'])
    old = read(base.OUT/'evidence.json')
    verify_hashes(ROOT, old['result_sha256'])
    paths = [PLAN, Path(__file__), base.OUT/'contract.json',
             base.OUT/'evidence.json', *SOURCES.glob('run_*.json'), *SOURCES.glob('flow_*.json')]
    contract = {'base_contract_sha256': sha(base.OUT/'contract.json'),
                'runtime_versions': base.contract()['versions'],
                'svm_runtime_sha256': sha(Path(inspect.getfile(svm_base))),
                'files': {str(p.relative_to(ROOT)): sha(p) for p in paths}}
    lock = OUT/'contract.json'
    if lock.exists():
        require(read(lock)==contract, 'Extension contract changed')
    else:
        require(stage=='run', 'No frozen extension to verify')
        write_json_atomic(lock, contract)
    rows, hashes = [], {}
    roles = {t['data_id']:t['role'] for t in read(base.PLAN)['datasets']}
    for task in plan['datasets']:
        did = task['data_id']
        require(task['role']==roles[did], 'Cannot change original role')
        X,y,groups,meta = base.load_numeric_data(did)
        for seed in plan['seeds']:
            original = base.OUT/f'cases/{did}/seed_{seed}'
            split = create_splits(X,y,groups,seed)
            require(split_fingerprint(split)==split_fingerprint(read(original/'split.json')), 'Split mismatch')
            dx,dy = X.iloc[split['dev_indices']].reset_index(drop=True), y.iloc[split['dev_indices']].reset_index(drop=True)
            require(all(not dx.iloc[tr].isna().all().any() for tr,_ in split['cv_folds']), 'All-missing train column')
            baseline = verified_score(read(original/'baseline.json'))
            for rid in task['run_ids']:
                config,source = compile_reference(rid,did,list(X.columns),seed)
                path = OUT/f'cases/{did}/seed_{seed}/run_{rid}.json'
                stamp = path.with_suffix('.sha.json')
                if not path.exists():
                    require(stage=='run', 'Incomplete extension')
                    result = run_experiment(config,dx,dy,split['cv_folds'],list(X.columns),[],timeout=120)
                    write_json_atomic(path,result.to_dict())
                    write_json_atomic(stamp,{'sha256':sha(path)})
                result = read(path)
                require(read(stamp)['sha256']==sha(path) and result['config']==config.to_dict(), 'Result changed')
                base.validate_result_context(result,did,seed,split)
                score = verified_score(result) if result['status']=='success' else None
                row = {**meta,'role':task['role'],'seed':seed,'baseline_cv':baseline,'witness_cv':score,
                    'eligible_improvement':score is not None and score>baseline,'baseline_status':'success',
                    'witness_status':result['status'],'source':source,'result_file':str(path.relative_to(ROOT)),
                    'split_sha256':split_fingerprint(split),'metadata':read(original/'metadata.json')['development'],
                    'test_evaluated':False}
                rows.append(row);hashes[str(path.relative_to(ROOT))]=sha(path)
                print(json.dumps({'data':did,'seed':seed,'run':rid,'baseline':baseline,'witness':score}),flush=True)
    write_json_atomic(OUT/'evidence.json',{'version':plan['version'],'rows':rows,'api_calls':0,
        'test_evaluated':False,'contract_sha256':sha(lock),'result_sha256':hashes})


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['run','verify']);execute(p.parse_args().stage)
