"""Public Sonar references, checked end to end before local nine-fold measurement.

The missing imputer in these public flows is equivalent ONLY for fully observed
numeric data. Never add this equivalence to the old frozen reference compiler.
"""
import json
from importlib.metadata import version
from pathlib import Path
import sys
from dataclasses import replace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from sklearn.model_selection import StratifiedGroupKFold
from scripts import grounded_suite as source
from scripts.grounded_suite import read, sha, require, pipeline_leaves
from scripts.verify_published_targets import compare_model_parameters, split_fingerprint
from scripts.attainable_target_gate import verify_hashes
from scripts.quality_study_v1.repeated import aggregate
from src.data_manager import create_splits, validate_cv_folds
from src.pipeline_builder import build_pipeline
from src.registry import get_registry
from src.runner import run_experiment
from src.schemas import ExperimentConfig, ExperimentResult, PreprocessingConfig
from src.storage import write_json_atomic
from src.validator import validate_config

BASE = ROOT/'artifacts/budget_repair_v4'
SOURCES = BASE/'sources'
RUNS = (10560793, 10595782)
SEEDS = (42,137,2026)


def compile_reference(rid, X, seed):
    require(not X.isna().any().any() and np.isfinite(X.to_numpy()).all(),
            'No-imputer equivalence requires completely observed numeric data')
    run = read(SOURCES/f'run_{rid}.json')['run']
    require(int(run['input_data']['dataset']['did']) == 40, 'Wrong dataset')
    flow = read(SOURCES/f"flow_{run['flow_id']}.json")['flow']
    params = {}
    for item in run['parameter_setting']:
        params.setdefault(item['component'], {})[item['name']] = json.loads(item['value'])
    leaves = pipeline_leaves(flow, params)
    names = [x[1] for x in leaves]
    if names == ['sklearn.preprocessing._data.StandardScaler','sklearn.svm._classes.SVC']:
        require(leaves[0][2] == {'copy':True,'with_mean':True,'with_std':True}, 'Nonstandard scaler')
        model, scaling = 'svc', 'standard'
    elif names == ['sklearn.ensemble._forest.RandomForestClassifier']:
        model, scaling = 'random_forest', 'none'
    else:
        raise ValueError('Unverified public pipeline')
    published = leaves[-1][2]
    reg = get_registry()
    cfg = ExperimentConfig(model, {k:published[k] for k in reg.get_model_spec(model).parameters},
                           PreprocessingConfig('median',scaling), published.get('class_weight'),
                           'openml_40',seed,f'source_{rid}')
    verdict = validate_config(cfg, reg)
    require(verdict.is_valid, str(verdict.errors))
    actual = build_pipeline(cfg,list(X.columns),[],random_state=seed).named_steps['model'].get_params()
    if model == 'svc' and actual.get('probability') == 'deprecated':
        require(version('scikit-learn') == '1.9.1' and published['probability'] is False,
                'Unverified probability alias')
        actual['probability'] = False
    compare_model_parameters(published, actual)
    require(set(actual)-set(published) <= {'monotonic_cst','n_jobs'}, 'New unknown default')
    ev = [e for e in run['output_data']['evaluation'] if e['name']=='predictive_accuracy' and 'fold' not in e]
    require(len(ev)==1, 'Missing public evaluation')
    return cfg, {'run_id':rid, 'url':f'https://www.openml.org/search?type=run&id={rid}',
                 'published_accuracy':float(ev[0]['value']), 'dependencies':flow['dependencies'],
                 'adaptations':['Project seed/n_jobs/library/dev folds/macro-F1',
                                'Median imputer is identity on this fully observed numeric dataset',
                                'Pinned sklearn 1.9.1 SVC deprecated probability default is False']}


def load():
    previous = source.SOURCES
    try:
        source.SOURCES = SOURCES
        return source.load_numeric_data(40)
    finally:
        source.SOURCES = previous


def main():
    X,y,groups,meta = load()
    compiled = [compile_reference(r,X,42) for r in RUNS]
    folds_by_seed = {}
    for seed in SEEDS:
        split = create_splits(X,y,groups,seed)
        idx = split['dev_indices']; dx=X.iloc[idx];dy=y.iloc[idx];dg=groups[idx]
        folds = {'primary':split['cv_folds']}
        for repeat in (731,991):
            folds[str(repeat)]=list(StratifiedGroupKFold(3,shuffle=True,random_state=repeat).split(dx,dy,dg))
        for ff in folds.values():validate_cv_folds(ff,len(dx),dy.to_numpy(),dg)
        folds_by_seed[str(seed)]={'split':split,'foldsets':folds}
    paths = [Path(__file__), ROOT/'configs/experiment_space.json',ROOT/'uv.lock',
             ROOT/'scripts/grounded_suite.py',ROOT/'scripts/verify_published_targets.py',
             ROOT/'scripts/quality_study_v1/repeated.py', *sorted((ROOT/'src').rglob('*.py')),
             *[SOURCES/f'run_{r}.json' for r in RUNS],
             SOURCES/'flow_19007.json',SOURCES/'flow_24169.json',SOURCES/'data_40.json',SOURCES/'data_40.arff']
    frozen={'date':'2026-11-26','phase':'public_witness_only_no_llm','dataset':meta,
            'references':[{'config':c.to_dict(),'source':s} for c,s in compiled],
            'seeds':list(SEEDS),'folds':json.loads(json.dumps(folds_by_seed,default=lambda a:a.tolist())),
            'files':{str(p.relative_to(ROOT)):sha(p) for p in paths},
            'versions':{p:version(p) for p in ('numpy','pandas','scipy','scikit-learn')},
            'test_evaluated':False,'api_calls':0}
    lock=BASE/'sonar_contract.json'
    if lock.exists():require(read(lock)==frozen,'Frozen Sonar measurement changed')
    else:write_json_atomic(lock,frozen)
    rows=[];hashes={}
    for seed in SEEDS:
        bundle=folds_by_seed[str(seed)];idx=bundle['split']['dev_indices']
        dx=X.iloc[idx].reset_index(drop=True);dy=y.iloc[idx].reset_index(drop=True)
        configs=[ExperimentConfig('logistic_regression',{'C':1.},PreprocessingConfig(),
                                  dataset='openml_40',seed=seed,experiment_id='baseline')]
        configs += [compile_reference(r,X,seed)[0] for r in RUNS]
        for cfg in configs:
            parts=[]
            for tag,ff in bundle['foldsets'].items():
                path=BASE/'sonar'/f'seed_{seed}'/f'{cfg.experiment_id}_{tag}.json'
                receipt=path.with_suffix('.sha.json')
                if not path.exists():
                    result=run_experiment(cfg,dx,dy,ff,list(dx.columns),[],timeout=120).to_dict()
                    write_json_atomic(path,result);write_json_atomic(receipt,{'sha256':sha(path),'folds':split_fingerprint(ff)})
                raw=read(path);require(read(receipt)=={'sha256':sha(path),'folds':split_fingerprint(ff)},'Changed result/folds')
                require(raw['config']==cfg.to_dict(),'Changed config')
                source.validate_result_context(raw,40,seed,{'cv_folds':ff})
                parts.append(ExperimentResult.from_dict(raw));hashes[str(path.relative_to(ROOT))]=sha(path)
            total=aggregate(cfg,parts,sum(p.elapsed_seconds for p in parts)).to_dict()
            path=BASE/'sonar'/f'seed_{seed}'/f'{cfg.experiment_id}.json'
            if path.exists():require(all(read(path)[k]==v for k,v in total.items() if k!='timestamp'),'Changed aggregate')
            else:write_json_atomic(path,total)
            hashes[str(path.relative_to(ROOT))]=sha(path)
            rows.append({'seed':seed,'config':cfg.to_dict(),'status':total['status'],'score':total['mean_cv_macro_f1'],
                         'path':str(path.relative_to(ROOT))})
            print(json.dumps({'seed':seed,'reference':cfg.experiment_id,'status':total['status'],'f1':total['mean_cv_macro_f1']}),flush=True)
    verify_hashes(ROOT,frozen['files'])
    write_json_atomic(BASE/'sonar_evidence.json',{'rows':rows,'result_sha256':hashes,
                      'contract_sha256':sha(lock),'api_calls':0,'test_evaluated':False})


if __name__=='__main__':main()
