"""Frozen six-group calibration. Same optimizer path, evaluator-side targets.

No goal, target, cap amount, dataset identity, or witness configuration is passed
to the proposal policy. Fixed-target execution stops its identical prefix when
the evaluator observes the target. Do not claim target-conditioned LLM planning.
"""
import argparse
from dataclasses import replace
import fcntl
import json
from importlib.metadata import version
from pathlib import Path
import time
import numpy as np
from sklearn.model_selection import StratifiedGroupKFold
from scripts.budget_repair_v4 import references as refs
from scripts import grounded_suite as source
from scripts.grounded_suite import read,sha,require
from scripts.prepare_budget_witness_v3 import verify_measurement_contract, signature
from scripts.attainable_target_gate import verify_hashes
from scripts.verify_published_targets import split_fingerprint
from scripts.quality_study_v1.repeated import aggregate
from scripts.planning_v7.runner import run_llm as normal_run
from scripts.planning_v7_repair.runner import run_llm as repair_run
from scripts.selection_v2.client import RequestBudgetClient
from scripts.grounded_groups import data_profile
from scripts.grounded_runtime.budget import spend
from scripts.run_budget_calibration import read_rows
from src.data_manager import create_splits,validate_cv_folds
from src.proposers.llm_agent import make_dataset_summary
from src.schemas import ExperimentConfig,ExperimentResult,PreprocessingConfig
from src.runner import run_experiment
from src.storage import write_json_atomic

ROOT=refs.ROOT
BASE=refs.BASE/'study'
OLD=ROOT/'artifacts/budget_witness_v3'
CALIBRATION=(15,1485,1494,1120,1489,1464,40,44)
CONFIRMATION=(59,1460,1524,1570,1496,1067,1488)


def bundle(did,seed):
    previous=source.SOURCES
    try:
        if did in (40,44,*CONFIRMATION):source.SOURCES=refs.SOURCES
        X,y,g,meta=source.load_numeric_data(did)
    finally:source.SOURCES=previous
    split=create_splits(X,y,g,seed);ids=split['dev_indices']
    X=X.iloc[ids].reset_index(drop=True);y=y.iloc[ids].reset_index(drop=True)
    folds={'primary':split['cv_folds']}
    for repeat in (731,991):
        folds[str(repeat)]=list(StratifiedGroupKFold(3,shuffle=True,random_state=repeat).split(X,y,g[ids]))
    for ff in folds.values():validate_cv_folds(ff,len(X),y.to_numpy(),g[ids])
    metadata=make_dataset_summary(f'openml_{did}',X,y,list(X.columns),[])
    partition_meta={'n_samples':len(X),'n_features':X.shape[1],'minority_fraction':float(y.value_counts(normalize=True).min()),
                    'missing_fraction':float(X.isna().to_numpy().mean()),'has_categorical':False}
    return {'X':X,'y':y,'folds':split['cv_folds'],'metadata':metadata,'partition_metadata':partition_meta,
            'foldsets':folds,'split':split,'data':meta}


def witness_rows(did,seed):
    if did in CALIBRATION[:6]:
        e=read(OLD/'evidence.json');verify_hashes(ROOT,e['result_sha256'])
        r=next(x for x in e['rows'] if x['data_id']==did and x['seed']==seed)
        baseline=OLD/f'cases/{did}/seed_{seed}/baseline.json'
        refs_out=[{'score':x['score'],'status':x['status'],'file':x['result'],'run_id':x['run_id']} for x in r['references']]
        return baseline,refs_out
    if did==40:
        e=read(refs.BASE/'sonar_evidence.json');verify_hashes(ROOT,e['result_sha256'])
        rows=[r for r in e['rows'] if r['seed']==seed]
        baseline=ROOT/next(r['path'] for r in rows if r['config']['experiment_id']=='baseline')
        return baseline,[{'score':r['score'],'status':r['status'],'file':r['path'],
                          'run_id':r['config']['experiment_id']} for r in rows if r['config']['experiment_id']!='baseline']
    evidence_base=(refs.BASE/'coverage_extension' if did in (1496,1067) else
                   refs.BASE/'parkinsons_reference' if did==1488 else refs.BASE)
    e=read(evidence_base/f'reference_evidence_{did}.json');verify_hashes(ROOT,e['files'])
    rows=[r for r in e['rows'] if r['seed']==seed]
    baseline=ROOT/next(r['file'] for r in rows if r['config']['experiment_id']=='baseline')
    return baseline,[{'score':r['score'],'status':r['status'],'file':r['file'],
                      'run_id':r['config']['experiment_id']} for r in rows if r['config']['experiment_id']!='baseline']


def prepare():
    require(not (BASE/'contract.json').exists(),'Study already frozen')
    verify_measurement_contract(read(OLD/'contract.json'))
    verify_hashes(ROOT,read(refs.BASE/'additional_reference_contract.json')['files'])
    verify_hashes(ROOT,read(refs.BASE/'coverage_extension/additional_reference_contract.json')['files'])
    verify_hashes(ROOT,read(refs.BASE/'parkinsons_reference/additional_reference_contract.json')['files'])
    old=read(ROOT/'configs/grounded_cost_policy_v2.json')
    # Preserve the six input-only definitions. Do not choose cuts after inspecting costs.
    partition=read(ROOT/'configs/grounded_partition_v1.json')
    cases=[];paths=[]
    for did in (*CALIBRATION,*CONFIRMATION):
        for seed in refs.SEEDS:
            b=bundle(did,seed);baseline,references=witness_rows(did,seed)
            initial=read(baseline);require(initial['status']=='success','Missing baseline')
            profile=data_profile(b['partition_metadata'])
            targets=sorted({r['score'] for r in references if r['status']=='success' and r['score']>initial['mean_cv_macro_f1']})
            rows=[{'target':t,'p':(t-initial['mean_cv_macro_f1'])/(1-initial['mean_cv_macro_f1']),
                   'group':('target_lower_gap' if (t-initial['mean_cv_macro_f1'])/(1-initial['mean_cv_macro_f1'])<=partition['boundaries'][profile] else 'target_higher_gap')+'__'+profile,
                   'witness_files':[r['file'] for r in references if r['status']=='success' and r['score']==t]} for t in targets]
            cases.append({'id':f'{did}_{seed}','data_id':did,'seed':seed,'role':'calibration' if did in CALIBRATION else 'confirmation',
                          'profile':profile,'metadata':b['partition_metadata'],'data':b['data'],
                          'split_sha256':split_fingerprint(b['split']),'foldsets_sha256':split_fingerprint(b['foldsets']),
                          'baseline_file':str(baseline.relative_to(ROOT)),'baseline_score':initial['mean_cv_macro_f1'],
                          'targets':rows,'non_improving_references':[r for r in references if r['status']!='success' or r['score']<=initial['mean_cv_macro_f1']],
                          'collection_cap_usd':old['groups']['maximize__'+profile]['cap_usd']})
            paths.append(baseline);paths.extend(ROOT/r['file'] for r in references)
    paths.extend([ROOT/'configs/grounded_partition_v1.json',ROOT/'configs/grounded_cost_policy_v2.json',ROOT/'uv.lock',
                  *sorted((ROOT/'src').rglob('*.py')),*sorted((ROOT/'scripts').rglob('*.py')),
                  refs.BASE/'additional_reference_contract.json',refs.BASE/'coverage_extension/additional_reference_contract.json',
                  refs.BASE/'parkinsons_reference/additional_reference_contract.json',
                  refs.BASE/'sonar_contract.json',OLD/'contract.json',OLD/'evidence.json'])
    for did in (*CALIBRATION,*CONFIRMATION):
        parent=refs.SOURCES if did in (40,44,*CONFIRMATION) else source.SOURCES
        paths.extend([parent/f'data_{did}.arff',parent/f'data_{did}.json'])
    # Witness/source contracts also bind original public records and dependency versions.
    c={'date':'2026-11-27','version':'six-group-budget-repair-v4','cases':cases,'partition':partition,
       'versions':{p:version(p) for p in ('numpy','pandas','scipy','scikit-learn')},
       'model':old['model'],'input_profile':old['input_profile'],'max_slots':24,'max_requests':46,
       'normal_output_tokens':4000,'repair_output_tokens':2000,'price_source':'https://developers.openai.com/api/docs/models/gpt-5-mini',
       'optimizer':'unchanged v7 proposal policy and four-rejection repair, feedback enabled, 9-fold CV',
       'target_semantics':'external fixed-target stopping on a shared anytime optimizer; target is not sent to LLM',
       'budget_semantics':'USD cap only in admission guard, never sent to policy; different caps share the same stochastic prefix distribution',
       'cap_fit':{'coverage':.8,'round_up_usd':.001,'weighting':'equal datasets, then seeds, then eligible witnessed targets',
                  'monotone_constraint':'target_higher cap >= target_lower cap within same profile',
                  'failure':'unreached targets remain failures; no cap is certified when coverage cannot be attained'},
       'max_group_calibration_datasets_required':3,
       'target_group_calibration_datasets_required':2,
       'confirmation':'prospective shared-trajectory collection after caps frozen, followed by exact prefix admission replay; not separate live target-conditioned runs',
       'confirmation_limits':'row-level grouped CV only; Parkinsons speaker identity is not available in this numeric OpenML version, no subject-generalization claim',
       'test_access':False,'collection_total_ceiling_usd':round(sum(x['collection_cap_usd'] for x in cases),6),
       'authorization':'user retained six groups and authorized sufficient staged testing within existing per-case caps',
       'files':{str(p.relative_to(ROOT)):sha(p) for p in paths}}
    write_json_atomic(BASE/'contract.json',c)
    print(json.dumps({'calibration_sessions':sum(x['role']=='calibration' for x in cases),'confirmation_sessions':sum(x['role']=='confirmation' for x in cases),
                      'collection_total_ceiling_usd':c['collection_total_ceiling_usd'],'api_calls':0},indent=2))


class Executor:
    def __init__(self,case,b):self.case,self.b=case,b
    def __call__(self,cfg,*args,**kwargs):
        import hashlib
        key=hashlib.sha256(signature(cfg).encode()).hexdigest();parts=[]
        for tag,ff in self.b['foldsets'].items():
            path=BASE/'cache'/self.case['id']/f'{key}_{tag}.json';receipt=path.with_suffix('.receipt.json')
            if not path.exists():
                result=run_experiment(cfg,self.b['X'],self.b['y'],ff,list(self.b['X'].columns),[],timeout=120).to_dict()
                write_json_atomic(path,result);write_json_atomic(receipt,{'sha256':sha(path),'folds':split_fingerprint(ff)})
            raw=read(path);require(read(receipt)=={'sha256':sha(path),'folds':split_fingerprint(ff)},'ML receipt changed')
            require(signature(raw['config'])==signature(cfg),'ML config differs')
            source.validate_result_context(raw,self.case['data_id'],self.case['seed'],{'cv_folds':ff})
            parts.append(ExperimentResult.from_dict(raw))
        return aggregate(cfg,parts,sum(p.elapsed_seconds for p in parts))


def run(case_id,live):
    require(live,'Explicit --live required')
    c=read(BASE/'contract.json');verify_hashes(ROOT,c['files'])
    require(c['versions']=={p:version(p) for p in c['versions']},'Library versions changed')
    case=next(x for x in c['cases'] if x['id']==case_id)
    if case['role']=='confirmation':require((BASE/'frozen_caps.json').exists(),'Freeze caps before confirmation')
    folder=BASE/'sessions'/case_id;folder.mkdir(parents=True,exist_ok=True)
    with (folder/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if (folder/'complete.json').exists():print('Already finished',case_id);return
        (folder/'ledger.jsonl').touch(exist_ok=True)
        b=bundle(case['data_id'],case['seed'])
        require(b['data']==case['data'] and split_fingerprint(b['split'])==case['split_sha256'] and
                split_fingerprint(b['foldsets'])==case['foldsets_sha256'],'Changed data/folds')
        initial=ExperimentResult.from_dict(read(ROOT/case['baseline_file']))
        initial=replace(initial,experiment_id='baseline',config=replace(initial.config,experiment_id='baseline'))
        session={'id':case_id,'method':'with_feedback'}
        cfg={'prior_ledgers':[],'stage_cap_usd':case['collection_cap_usd'],'shared_cap_usd':case['collection_cap_usd'],
             'max_stage_api_attempts':c['max_requests'],'model':c['model'],'max_output_tokens':4000,'api_timeout_seconds':180}
        path=folder/'state.json'
        try:
            st=read(path) if path.exists() else None
            if not st or st.get('phase','normal')=='normal':
                client=RequestBudgetClient(ROOT,cfg,folder/'ledger.jsonl',case_id,profile=c['input_profile'],case_cap=case['collection_cap_usd'])
                st=normal_run(session,case,b,initial,folder,client,executor=Executor(case,b))
                if st['status']=='invalid_output_stop':
                    st.update(status='running',phase='repair',event_prefix_count=len(st['events']));write_json_atomic(path,st)
            if st.get('phase')=='repair' and st['status']=='running':
                cfg={**cfg,'max_output_tokens':2000}
                client=RequestBudgetClient(ROOT,cfg,folder/'ledger.jsonl',case_id,profile=c['input_profile'],case_cap=case['collection_cap_usd'])
                st=repair_run(session,case,b,initial,folder,client,executor=Executor(case,b))
            write_json_atomic(folder/'complete.json',{'state_sha256':sha(path),'status':st['status'],'ml_slots':len(st['results']),
                                                     'contract_sha256':sha(BASE/'contract.json')})
        finally:
            ledger=read_rows(folder/'ledger.jsonl');amount=float(spend(ledger))
            require(amount<=case['collection_cap_usd']+1e-12,'Spend exceeded session cap')
            write_json_atomic(folder/'cost.json',{'budget_usd':amount,'usage_usd':float(spend(ledger,False)),
                                                'cap_usd':case['collection_cap_usd'],'api_attempts':len(ledger)})


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['prepare','run']);p.add_argument('--case');p.add_argument('--live',action='store_true')
    a=p.parse_args()
    if a.stage=='prepare':prepare()
    else:run(a.case,a.live)
