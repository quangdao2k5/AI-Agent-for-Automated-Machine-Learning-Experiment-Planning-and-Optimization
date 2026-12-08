"""Additional published Pima NB witness, before any final-validation API call.

Keep the original RF non-improvement results; the public tutorial is a source
of a configuration, not of our target score or of an independent peer review.
"""
import argparse
from pathlib import Path
import numpy as np
from scripts.budget_repair_v4 import final_validation as f,references as refs,study
from scripts.grounded_suite import read,sha,require
from scripts.attainable_target_gate import verify_hashes
from scripts.verify_published_targets import split_fingerprint
from scripts.grounded_groups import data_profile
from src.schemas import ExperimentConfig,PreprocessingConfig
from src.pipeline_builder import build_pipeline
from src.registry import get_registry
from src.validator import validate_config
from src.storage import write_json_atomic

OUT=f.BASE/'nb_witness'
URL='https://machinelearningmastery.com/compare-machine-learning-algorithms-python-scikit-learn/'


def compile_reference(did,rid,X,seed):
    require(did==37 and rid=='brownlee_nb','Unexpected witness')
    raw=np.loadtxt(f.SOURCES/'pima_source.csv',delimiter=',')
    require(not X.isna().any().any() and np.array_equal(raw[:,:8],X.to_numpy()),'Source features differ')
    previous=f.source.SOURCES
    try:f.source.SOURCES=f.SOURCES;_,y,_,_=f.source.load_numeric_data(37)
    finally:f.source.SOURCES=previous
    require(np.array_equal(raw[:,8],y.to_numpy()),'Source labels differ')
    html=(f.SOURCES/'pima_compare.html').read_text()
    require('GaussianNB()' in html and '0.755178' in html,'Public model/result missing')
    legacy=(f.SOURCES/'sklearn018_naive_bayes.txt').read_text()
    require('def __init__(self, priors=None):' in legacy and 'epsilon = 1e-9 * np.var(X, axis=0).max()' in legacy,'Unverified legacy defaults')
    cfg=ExperimentConfig('gaussian_nb',{'var_smoothing':1e-9},PreprocessingConfig('median','none'),None,'openml_37',seed,'ref_brownlee_nb')
    require(validate_config(cfg,get_registry()).is_valid,'Outside registry')
    require(build_pipeline(cfg,list(X.columns),[],random_state=seed).named_steps['model'].get_params()=={'priors':None,'var_smoothing':1e-9},'Default changed')
    return cfg,{'url':URL,'source_kind':'author tutorial, not peer-reviewed research','published_accuracy':.755178,
        'source_data_equal_to_openml':True,'pipeline':'All eight raw numeric features, no scaling or zero replacement, GaussianNB default',
        'adaptations':['Project development folds and macro-F1; published accuracy is not a target',
            'No-op median imputation, no missing values','Legacy epsilon 1e-9 * max variance mapped to var_smoothing=1e-9; current library, not bitwise historical reproduction']}


def configure():
    refs.BASE=OUT;refs.SOURCES=f.SOURCES;refs.PLAN={37:{'role':'confirmation','runs':['brownlee_nb']}};refs.compile_reference=compile_reference


def prepare_reference():
    configure();refs.prepare();p=OUT/'additional_reference_contract.json';c=read(p)
    for path in [Path(__file__),f.SOURCES/'pima_source.csv',f.SOURCES/'pima_compare.html',f.SOURCES/'sklearn018_naive_bayes.txt']:
        c['files'][str(path.relative_to(f.ROOT))]=sha(path)
    c['reason']='RF did not beat LR; retain it and add published compatible NB before any LLM cost observation'
    write_json_atomic(p,c)


def prepare_study():
    path=f.BASE/'contract.json';require(not path.exists(),'Study already frozen')
    r=read(f.BASE/'revised_caps.json');verify_hashes(f.ROOT,r['source_sha256'])
    original=read(study.BASE/'contract.json');files=dict(original['files']);cases=[]
    for rc_path in (f.BASE/'additional_reference_contract.json',OUT/'additional_reference_contract.json'):
        rc=read(rc_path);verify_hashes(f.ROOT,rc['files']);files.update(rc['files']);files[str(rc_path.relative_to(f.ROOT))]=sha(rc_path)
    for did in f.PLAN:
        paths=[f.BASE/f'reference_evidence_{did}.json']
        if did==37:paths.append(OUT/'reference_evidence_37.json')
        evidence=[]
        for p in paths:
            e=read(p);verify_hashes(f.ROOT,e['files']);files.update(e['files']);files[str(p.relative_to(f.ROOT))]=sha(p);evidence.extend(e['rows'])
        for seed in refs.SEEDS:
            b=f.bundle(did,seed);rr=[v for v in evidence if v['seed']==seed]
            baselines=[v for v in rr if v['config']['experiment_id']=='baseline'];baseline=baselines[0]
            require(all(x['status']=='success' and x['score']==baseline['score'] for x in baselines),'Baseline mismatch')
            initial=baseline['score'];profile=data_profile(b['partition_metadata']);targets=[]
            for t in sorted({v['score'] for v in rr if v['status']=='success' and v['score']>initial}):
                p=(t-initial)/(1-initial)
                targets.append({'target':t,'p':p,'group':('target_lower_gap' if p<=original['partition']['boundaries'][profile] else 'target_higher_gap')+'__'+profile,
                    'witness_files':[v['file'] for v in rr if v['status']=='success' and v['score']==t]})
            cases.append({'id':f'{did}_{seed}','data_id':did,'seed':seed,'role':'confirmation','profile':profile,'data':b['data'],'metadata':b['partition_metadata'],
                'baseline_file':baseline['file'],'baseline_score':initial,'split_sha256':split_fingerprint(b['split']),'foldsets_sha256':split_fingerprint(b['foldsets']),
                'targets':targets,'non_improving_references':[v for v in rr if v not in baselines and (v['status']!='success' or v['score']<=initial)]})
    for p in [Path(__file__),f.BASE/'revised_caps.json',f.ROOT/'scripts/budget_repair_v4/final_batch.py']:
        files[str(p.relative_to(f.ROOT))]=sha(p)
    c={k:v for k,v in original.items() if k not in ('cases','files','version')}
    c.update(version='six-group-budget-repair-v4-final-validation',cases=cases,files=files,
        revised_caps_sha256=sha(f.BASE/'revised_caps.json'),previous_budget_usd=r['previous_budget_usd'],
        total_ceiling_usd=f.TOTAL,stage_ceiling_usd=9*f.CAP,collection_cap_usd=f.CAP)
    require(len(cases)==9 and {x['data_id'] for x in cases}.isdisjoint(study.CALIBRATION+study.CONFIRMATION),'Dataset overlap')
    require(any(t['group']=='target_lower_gap__numeric' for x in cases for t in x['targets']),'No low-A witness; no paid collection')
    write_json_atomic(path,c)
    (f.BASE/'frozen_caps.json').write_bytes((f.BASE/'revised_caps.json').read_bytes())
    print([(x['id'],x['profile'],[(t['group'],t['p']) for t in x['targets']]) for x in cases])


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['prepare_reference','measure','prepare_study']);a=p.parse_args()
    if a.stage=='measure':configure();refs.measure(37)
    else:globals()[a.stage]()
