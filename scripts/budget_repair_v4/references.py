"""Additional public references; evaluator-only, no API and no test scoring."""
import ast
import json
from importlib.metadata import version
from pathlib import Path
from dataclasses import replace
import numpy as np
from sklearn.model_selection import StratifiedGroupKFold
from scripts import grounded_suite as old
from scripts.grounded_suite import read,sha,require
from scripts.verify_published_targets import compare_model_parameters,split_fingerprint,source_config
from scripts.attainable_target_gate import verify_hashes
from scripts.quality_study_v1.repeated import aggregate
from src.data_manager import create_splits,validate_cv_folds
from src.pipeline_builder import build_pipeline
from src.registry import get_registry
from src.schemas import ExperimentConfig,ExperimentResult,PreprocessingConfig
from src.runner import run_experiment
from src.storage import write_json_atomic
from src.validator import validate_config

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'artifacts/budget_repair_v4'
SOURCES=BASE/'sources'
SEEDS=(42,137,2026)
PLAN={44: {'role':'calibration','runs':[10592022,10592043,'schmitz_rf_no_smote']},
      59: {'role':'confirmation','runs':[1836071]},
      1460: {'role':'confirmation','runs':[1836604]},
      1524: {'role':'confirmation','runs':[1836560]},
      1570: {'role':'confirmation','runs':[10591991]}}


def load(did):
    previous=old.SOURCES
    try:
        old.SOURCES=SOURCES
        return old.load_numeric_data(did)
    finally:old.SOURCES=previous


def legacy_tree_parameters(parameters,n_rows):
    """Prove the removed impurity stop is inactive for every non-pure node.

    Unweighted binary Gini's smallest positive value with <=N rows is
    2*(N-1)/N**2. With threshold below it, old code stops only on pure nodes,
    as current code does. Reject weights, larger thresholds and unknown params.
    """
    p=dict(parameters)
    require(type(n_rows) is int and n_rows>=2,'Invalid sample count')
    require(p.get('criterion')=='gini' and p.get('class_weight') is None,'Gini proof requires equal weights')
    require(p.pop('presort',None) is False,'Unverified presort setting')
    threshold=p.pop('min_impurity_split',None)
    require(type(threshold) in (int,float) and 0<=threshold<2*(n_rows-1)/(n_rows*n_rows),
            'Legacy impurity threshold can change this dataset')
    return p,{'removed_min_impurity_split':threshold,'minimum_positive_binary_gini':2*(n_rows-1)/(n_rows*n_rows),
              'max_rows':n_rows,'sample_weights':False,'presort':False}


def compile_reference(did,rid,X,seed):
    if did==44:
        cfg,ref=source_config(rid,seed,list(X.columns))
        return replace(cfg,dataset='openml_44',experiment_id=f'ref_{rid}'),ref
    if did==1570:
        previous=old.SOURCES
        try:
            old.SOURCES=SOURCES
            return old.compile_reference(rid,did,list(X.columns),seed)
        finally:old.SOURCES=previous
    require(did in (59,1460,1524),'Undeclared dataset')
    require(not X.isna().any().any(),'Source has no imputer; missing data not equivalent')
    r=read(SOURCES/f'run_{rid}.json')['run'];f=read(SOURCES/f"flow_{r['flow_id']}.json")['flow']
    require(int(r['input_data']['dataset']['did'])==did and
            f['name']=='sklearn.tree.tree.DecisionTreeClassifier' and not f.get('component'),
            'Unexpected legacy pipeline')
    require(f.get('external_version')=='sklearn_0.18','Unverified legacy library version')
    params={}
    for item in r['parameter_setting']:
        require(item['component']==r['flow_id'] and item['name'] not in params,'Unexpected parameter binding')
        try:value=ast.literal_eval(item['value'])
        except (ValueError,SyntaxError):value=item['value']
        params[item['name']]=value
    mapped,proof=legacy_tree_parameters(params,len(X))
    cfg=ExperimentConfig('decision_tree',{k:mapped[k] for k in ('max_depth','min_samples_leaf')},
                         PreprocessingConfig('median','none'),mapped['class_weight'],f'openml_{did}',seed,f'ref_{rid}')
    verdict=validate_config(cfg,get_registry());require(verdict.is_valid,str(verdict.errors))
    actual=build_pipeline(cfg,list(X.columns),[],random_state=seed).named_steps['model'].get_params()
    compare_model_parameters(mapped,actual)
    extras=set(actual)-set(mapped)
    allowed={'ccp_alpha':0.,'min_impurity_decrease':0.,'monotonic_cst':None}
    require(extras<=set(allowed) and all(actual[k]==allowed[k] for k in extras),'Unknown runtime defaults')
    ev=[e for e in r['output_data']['evaluation'] if e['name']=='predictive_accuracy' and 'fold' not in e]
    require(len(ev)==1,'Missing public result')
    return cfg,{'run_id':rid,'url':f'https://www.openml.org/search?type=run&id={rid}',
                'published_accuracy':float(ev[0]['value']),'external_version':f['external_version'],
                'legacy_tree_stop_proof':proof,
                'adaptations':['Project seed/library/dev folds/macro-F1',
                               'No-op median imputer on completely observed numeric data',
                               'Legacy impurity split threshold is below every nonzero binary Gini on this data',
                               'presort=False selects old implementation strategy; current splitter=best, no presort parameter']}


def bundle(did,seed):
    X,y,g,meta=load(did);split=create_splits(X,y,g,seed);idx=split['dev_indices']
    dx=X.iloc[idx].reset_index(drop=True);dy=y.iloc[idx].reset_index(drop=True)
    folds={'primary':split['cv_folds']}
    for rep in (731,991):
        folds[str(rep)]=list(StratifiedGroupKFold(3,shuffle=True,random_state=rep).split(dx,dy,g[idx]))
    for ff in folds.values():validate_cv_folds(ff,len(dx),dy.to_numpy(),g[idx])
    return dx,dy,split,folds,meta


def prepare():
    path=BASE/'additional_reference_contract.json'
    require(not path.exists(),'Reference plan already frozen')
    rows=[];paths=[Path(__file__),ROOT/'configs/experiment_space.json',ROOT/'uv.lock',
                 ROOT/'scripts/grounded_suite.py',ROOT/'scripts/verify_published_targets.py',
                 ROOT/'scripts/quality_study_v1/repeated.py',*sorted((ROOT/'src').rglob('*.py'))]
    for did,spec in PLAN.items():
        X,_,_,_=load(did)
        refs=[{'config':cfg.to_dict(),'source':ref} for cfg,ref in
              [compile_reference(did,rid,X,42) for rid in spec['runs']]]
        for seed in SEEDS:
            _,_,split,folds,meta=bundle(did,seed)
            rows.append({'data_id':did,'seed':seed,**spec,'references':refs,'data':meta,
                         'split':json.loads(json.dumps(split,default=lambda a:a.tolist())),
                         'folds':json.loads(json.dumps(folds,default=lambda a:a.tolist()))})
        paths.extend([SOURCES/f'data_{did}.json',SOURCES/f'data_{did}.arff'])
    paths.extend(sorted(SOURCES.glob('run_*.json')));paths.extend(sorted(SOURCES.glob('flow_*.json')))
    paths.extend(sorted((ROOT/'artifacts/week7/attainable_targets/sources').glob('*')))
    write_json_atomic(path,{'date':'2026-11-26','cases':rows,'files':{str(p.relative_to(ROOT)):sha(p) for p in paths if p.is_file()},
                           'seeds':list(SEEDS),'versions':{p:version(p) for p in ('numpy','pandas','scipy','scikit-learn')},
                           'test_evaluated':False,'api_calls':0,
                           'confirmation_use':'Witness construction only before cap fitting; never use confirmation agent outcomes to tune caps'})


def measure(did):
    lock=BASE/'additional_reference_contract.json';c=read(lock);verify_hashes(ROOT,c['files'])
    require(c['versions']=={p:version(p) for p in c['versions']},'Library changed')
    require(did in PLAN,'Undeclared dataset')
    rows=[];hashes={}
    for case in [x for x in c['cases'] if x['data_id']==did]:
        seed=case['seed'];X,y,split,folds,meta=bundle(did,seed)
        require(meta==case['data'] and split_fingerprint(split)==split_fingerprint(case['split']) and
                split_fingerprint(folds)==split_fingerprint(case['folds']),'Data/fold mismatch')
        full_X,_,_,_=load(did)
        configs=[ExperimentConfig('logistic_regression',{'C':1.},PreprocessingConfig(),dataset=f'openml_{did}',seed=seed,experiment_id='baseline')]
        configs.extend(compile_reference(did,rid,full_X,seed)[0] for rid in PLAN[did]['runs'])
        for cfg in configs:
            parts=[];folder=BASE/'additional_references'/str(did)/str(seed)
            for tag,ff in folds.items():
                path=folder/f'{cfg.experiment_id}_{tag}.json';receipt=path.with_suffix('.receipt.json')
                if not path.exists():
                    raw=run_experiment(cfg,X,y,ff,list(X.columns),[],timeout=120).to_dict()
                    write_json_atomic(path,raw);write_json_atomic(receipt,{'sha256':sha(path),'folds_sha256':split_fingerprint(ff)})
                require(read(receipt)=={'sha256':sha(path),'folds_sha256':split_fingerprint(ff)},'Result changed')
                raw=read(path);require(raw['config']==cfg.to_dict(),'Config mismatch')
                old.validate_result_context(raw,did,seed,{'cv_folds':ff})
                parts.append(ExperimentResult.from_dict(raw));hashes[str(path.relative_to(ROOT))]=sha(path)
            result=aggregate(cfg,parts,sum(p.elapsed_seconds for p in parts)).to_dict()
            dest=folder/f'{cfg.experiment_id}.json'
            if dest.exists():require(all(read(dest)[k]==v for k,v in result.items() if k!='timestamp'),'Aggregate changed')
            else:write_json_atomic(dest,result)
            hashes[str(dest.relative_to(ROOT))]=sha(dest)
            rows.append({'data_id':did,'seed':seed,'config':cfg.to_dict(),'status':result['status'],
                         'score':result['mean_cv_macro_f1'],'file':str(dest.relative_to(ROOT))})
            print(json.dumps({'dataset':did,'seed':seed,'ref':cfg.experiment_id,'status':result['status'],'score':result['mean_cv_macro_f1']}),flush=True)
    write_json_atomic(BASE/f'reference_evidence_{did}.json',{'rows':rows,'files':hashes,'contract_sha256':sha(lock),'api_calls':0,'test_evaluated':False})


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['prepare','measure']);p.add_argument('--dataset',type=int)
    a=p.parse_args()
    if a.stage=='prepare':prepare()
    else:measure(a.dataset)
