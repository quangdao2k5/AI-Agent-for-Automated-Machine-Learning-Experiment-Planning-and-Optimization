"""Matched development search and locked test evaluation of experiment allocation."""
import argparse
import fcntl
from hashlib import sha256
from importlib.metadata import version
from io import StringIO
import json
from pathlib import Path
from statistics import mean
from zipfile import ZipFile

import numpy as np
import pandas as pd
from scipy.io import arff
from sklearn.model_selection import StratifiedGroupKFold

from scripts.action_changes_v2 import effective_key
from scripts.attainable_target_gate import verified_score, verify_hashes
from scripts.feedback_allocation import choose
from scripts.grounded_groups import data_profile
from scripts.grounded_runtime.budget import amount, spend
from scripts.grounded_suite import read, require, sha
from scripts.matched_v1.decision import validate_shape
from scripts.quality_study_v1.repeated import aggregate
from scripts.run_budget_calibration import read_rows
from scripts.selection_v2.client import RequestBudgetClient
from scripts.verify_published_targets import split_fingerprint
from src.data_manager import create_splits, validate_cv_folds
from src.llm.client import LLMOutputError
from src.llm.integrity import decode_config
from src.proposer import INITIAL_CONFIG_KWARGS, ProposerBudgetExhausted, ProposerFatalError
from src.proposers.llm_agent import make_dataset_summary
from src.registry import get_registry
from src.runner import run_experiment
from src.schemas import ExperimentConfig, ExperimentResult, PreprocessingConfig
from src.storage import write_json_atomic
from src.validator import normalize_config, validate_config

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT/'artifacts/feedback_allocation'
DATASETS = ('rice','htru2','grid')
SEEDS = (42,137)
CHECKPOINTS = (9,13)
TRIALS = 16
ARMS = ('feedback','blind')
SYSTEM = """You plan one ML experiment from the available action list.
The goal is mean macro-F1 over three repeated three-fold development partitions.
Choose one action ID. Use the recorded evidence when present. A higher score in
one repeat is descriptive. If measured is null you do not know outcomes.
The proposed action tests a hypothesis. State a short concrete reason and a
testable expectation. Say what to try if it improves and if it does not.
Use overlapping evidence and the previous plan when available. Do not invent
numbers, configurations, available actions, or any measurement not provided."""

# Fixed, modest variations. No candidate comes from test or archival scores.
VARIANTS = {
    'logistic_regression': [{'C':.05},{'C':.2,'weight':'balanced'},{'C':5.},{'C':.02,'weight':'balanced'}],
    'decision_tree': [{'max_depth':5},{'min_samples_leaf':10},{'max_depth':10,'weight':'balanced'},{'max_depth':3,'weight':'balanced'}],
    'random_forest': [{'min_samples_leaf':5},{'max_depth':10,'weight':'balanced'},{'max_features':1.0},{'min_samples_leaf':10,'weight':'balanced'}],
    'extra_trees': [{'min_samples_leaf':5},{'max_depth':10,'weight':'balanced'},{'max_features':1.0},{'min_samples_leaf':10,'weight':'balanced'}],
    'hist_gradient_boosting': [{'l2_regularization':1},{'max_leaf_nodes':15},{'max_leaf_nodes':15,'weight':'balanced'},{'learning_rate':.05,'max_iter':200}],
    'svc': [{'C':10.},{'C':.1},{'C':10.,'weight':'balanced'},{'gamma':.01,'weight':'balanced'}],
    'knn': [{'n_neighbors':11},{'n_neighbors':21,'weights':'distance'},{'n_neighbors':11,'p':1},{'n_neighbors':31}],
    'gaussian_nb': [{'var_smoothing':1e-7},{'var_smoothing':1e-11},{'var_smoothing':1e-8},{'var_smoothing':1e-6}],
}


def load_data(name):
    with ZipFile(BASE/'sources'/f'{name}.zip') as archive:
        if name=='rice':
            arff_rows,_ = arff.loadarff(StringIO(archive.read('Rice_Cammeo_Osmancik.arff').decode('utf-8-sig')))
            frame = pd.DataFrame(arff_rows)
            labels = frame.pop('Class').str.decode('utf-8').map({'Cammeo':0,'Osmancik':1})
        elif name=='htru2':
            with archive.open('HTRU_2.csv') as source:
                frame = pd.read_csv(source,header=None,names=[f'feature_{i}' for i in range(1,9)]+['label'])
            labels = frame.pop('label')
        else:
            with archive.open('Data_for_UCI_named.csv') as source:
                frame = pd.read_csv(source)
            labels = frame.pop('stabf').map({'stable':0,'unstable':1})
            frame = frame.drop(columns=['stab','p1'])
    require(not labels.isna().any() and set(labels)=={0,1},'Invalid class labels')
    X=frame.astype(float)
    require(np.isfinite(X.to_numpy()).all(),'Unexpected missing or infinite values')
    # A fixed sample independent of both features and labels bounds CPU work.
    ids=np.sort(np.random.default_rng(741).choice(len(X),size=min(len(X),2500),replace=False))
    X=X.iloc[ids].reset_index(drop=True)
    y=labels.iloc[ids].astype(int).reset_index(drop=True)
    groups=X.groupby(list(X.columns),sort=False,dropna=False).ngroup().to_numpy()
    return X,y,groups,ids


def bundle(name,seed):
    X,y,groups,ids=load_data(name)
    split=create_splits(X,y,groups,seed)
    dev=split['dev_indices']
    X,y=X.iloc[dev].reset_index(drop=True),y.iloc[dev].reset_index(drop=True)
    folds={'primary':split['cv_folds']}
    for repeat in (731,991):
        folds[str(repeat)]=list(StratifiedGroupKFold(3,shuffle=True,random_state=repeat).split(X,y,groups[dev]))
    for ff in folds.values():
        validate_cv_folds(ff,len(y),y.to_numpy(),groups[dev])
    return X,y,folds,split,ids


def catalogue(name,seed,metadata):
    reg=get_registry()
    base=ExperimentConfig(**INITIAL_CONFIG_KWARGS,dataset=name,seed=seed,experiment_id='initial_lr')
    configs=[base]
    identities={effective_key(base,metadata)}
    for round_index in range(5):
        for family in VARIANTS:
            spec=reg.get_model_spec(family)
            variant=dict(VARIANTS[family][round_index-1]) if round_index else {}
            weight=variant.pop('weight',None)
            config=ExperimentConfig(family,{**spec.defaults,**variant},PreprocessingConfig('median','standard'),
                                    weight,name,seed,f'{family}_{round_index}')
            config=normalize_config(config,reg)
            key=effective_key(config,metadata)
            if key not in identities:
                require(validate_config(config,reg).is_valid,'Invalid candidate')
                configs.append(config)
                identities.add(key)
    return [{'id':c.experiment_id,'family':c.model_id,'config':c.to_dict()} for c in configs]


def prepare():
    path=BASE/'study_contract.json'
    require(not path.exists(),'Study is already frozen')
    selected=read(ROOT/'configs/selected_llm_holdout_v1.json')
    policy=read(ROOT/'configs/grounded_cost_policy_v4.json')
    cases=[]
    for name in DATASETS:
        for seed in SEEDS:
            X,y,folds,split,ids=bundle(name,seed)
            metadata=make_dataset_summary(name,X,y,list(X.columns),[])
            profile=data_profile({'n_features':X.shape[1],'minority_fraction':float(y.value_counts(normalize=True).min()),
                                  'missing_fraction':0.,'has_categorical':False})
            cases.append({'id':f'{name}_{seed}','dataset':name,'seed':seed,
                          'split_sha256':split_fingerprint(split),'folds_sha256':split_fingerprint(folds),
                          'sample_sha256':sha256(ids.tobytes()).hexdigest(),
                          'metadata':metadata,'catalogue':catalogue(name,seed,metadata),
                          'cap_usd':policy['groups'][f'maximize__{profile}']['cap_usd']})
    files=[Path(__file__),ROOT/'scripts/feedback_allocation.py',ROOT/'configs/experiment_space.json',
           ROOT/'configs/selected_llm_holdout_v1.json',ROOT/'configs/grounded_cost_policy_v4.json',ROOT/'uv.lock',
           *[BASE/'sources'/f'{name}.zip' for name in DATASETS]]
    contract={'date':'2026-12-03','cases':cases,'arms':list(ARMS),'trials':TRIALS,'checkpoints':list(CHECKPOINTS),
              'model':selected['model'],'profile':selected['input_profile'],'output_tokens':1000,
              'scope':'prospective fixed small benchmark, three new dataset snapshots, six paired splits',
              'primary_gate':'test macro-F1 mean paired delta >= 0.002 and both-seed mean positive on >= two datasets',
              'trace_gate':'every decision reproducible and for each feedback session at least one deterministic allocation changes on evidence removal',
              'selection':'earliest highest mean of nine development CV folds; test after all configurations are locked',
              'versions':{p:version(p) for p in ('numpy','pandas','scipy','scikit-learn','tiktoken','openai')},
              'files':{str(p.resolve().relative_to(ROOT)):sha(p) for p in files}}
    write_json_atomic(path,contract)
    print('Frozen',len(cases)*len(ARMS),'sessions, total ceiling',round(sum(c['cap_usd'] for c in cases)*2,9),flush=True)


def contract():
    c=read(BASE/'study_contract.json')
    verify_hashes(ROOT,c['files'])
    require(all(version(p)==v for p,v in c['versions'].items()),'Runtime versions changed')
    return c


def request(case,remaining,suggested,trace,previous,measured,latest):
    names=('action_id','rationale','expected','if_improves','otherwise')
    schema={'type':'object','properties':{n:{'type':'string'} for n in names},
            'required':list(names),'additionalProperties':False}
    schema['properties']['action_id']['enum']=[a['id'] for a in remaining]
    payload={'dataset':case['metadata'],'actions':remaining,'suggested_id':suggested['id'],
             'tried':list(latest),'measured':measured,'allocation':trace,
             'previous_plan':previous,'latest_experiment_id':latest[-1] if latest else None}
    messages=[{'role':'system','content':SYSTEM},
              {'role':'user','content':json.dumps(payload,separators=(',',':'),ensure_ascii=False)}]
    return messages,schema


def run(case_id,arm,live):
    require(live and arm in ARMS,'Explicit live arm required')
    c=contract()
    case=next(x for x in c['cases'] if x['id']==case_id)
    folder=BASE/'sessions'/case_id/arm
    folder.mkdir(parents=True,exist_ok=True)
    with (folder/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if (folder/'complete.json').exists():
            return
        X,y,folds,split,ids=bundle(case['dataset'],case['seed'])
        require(split_fingerprint(split)==case['split_sha256'] and split_fingerprint(folds)==case['folds_sha256']
                and sha256(ids.tobytes()).hexdigest()==case['sample_sha256'],'Split/sample mismatch')
        source=folder/'state.json'
        ledger=folder/'ledger.jsonl'
        ledger.touch(exist_ok=True)
        state=read(source) if source.exists() else {'events':[]}
        past=state['events']
        tried={r['selected_id']:r['scores'] for r in past if 'scores' in r}
        candidates=case['catalogue']
        measured=tried if arm=='feedback' else None
        cfg={'model':c['model'],'max_output_tokens':c['output_tokens'],'stage_cap_usd':case['cap_usd'],
             'shared_cap_usd':case['cap_usd'],'max_stage_api_attempts':len(CHECKPOINTS),'prior_ledgers':[],
             'api_timeout_seconds':90}
        client=RequestBudgetClient(ROOT,cfg,ledger,case_id,profile=c['profile'],case_cap=case['cap_usd'])
        for turn in range(len(tried)+1,TRIALS+1):
            if len(past)==turn:
                event=past[-1]
                require(event['status'] in ('chosen','running_ml'),'Reconcile unfinished API request before resuming')
                selected=next(a for a in candidates if a['id']==event['selected_id'])
            else:
                selected,trace=choose(candidates,tried,measured)
                blind=choose(candidates,tried)[0]
                event={'turn':turn,'allocator_id':selected['id'],'counterfactual_without_scores_id':blind['id'],
                       'allocation':trace,'status':'chosen'}
                past.append(event)
                if turn in CHECKPOINTS:
                    menu=[next(a for a in candidates if a['family']==m and a['id'] not in tried)
                          for m in dict.fromkeys(a['family'] for a in candidates if a['id'] not in tried)]
                    previous=next(({'at':r['turn'],'experiment_id':r['selected_id'],'plan':r['plan'],
                                    'cv':mean(r['scores']) if arm=='feedback' and r['scores'] is not None else None,
                                    'incumbent_before':r['incumbent_before'] if arm=='feedback' else None}
                                   for r in reversed(past[:-1]) if 'plan' in r),None)
                    visible={i:(mean(scores) if scores is not None else None) for i,scores in tried.items()} if arm=='feedback' else None
                    messages,schema=request(case,menu,selected,trace,previous,visible,list(tried))
                    event.update(status='requesting',messages=messages,schema=schema)
                    write_json_atomic(source,state)
                    try:
                        reply=client.chat(messages,response_schema=schema)
                        event.update(response_id=reply.response_id,raw_response=reply.text)
                        plan=json.loads(reply.text)
                        validate_shape(plan,schema)
                        require(all(plan[field].strip() for field in plan),'Blank checkpoint field')
                        selected=next(a for a in menu if a['id']==plan['action_id'])
                        event['plan']=plan
                    except (LLMOutputError,ProposerBudgetExhausted,ProposerFatalError,ValueError) as exc:
                        event['fallback']=type(exc).__name__
                event.update(status='chosen',selected_id=selected['id'],
                             incumbent_before=max((mean(s) for s in tried.values() if s is not None),default=None))
                write_json_atomic(source,state)
            config=decode_config(selected['config'],get_registry())
            blocks=[]
            for tag,ff in folds.items():
                path=BASE/'cache'/case_id/selected['id']/f'{tag}.json'
                path.parent.mkdir(parents=True,exist_ok=True)
                with path.with_suffix('.lock').open('a') as cache_lock:
                    fcntl.flock(cache_lock,fcntl.LOCK_EX)
                    if not path.exists():
                        result=run_experiment(config,X,y,ff,list(X.columns),[],timeout=90)
                        write_json_atomic(path,result.to_dict())
                    raw=read(path)
                    require(raw['config']==config.to_dict(),'Cached config mismatch')
                    if raw['status']=='success':
                        verified_score(raw)
                    blocks.append(ExperimentResult.from_dict(raw))
            result=aggregate(config,blocks,sum(r.elapsed_seconds for r in blocks))
            scores=result.cv_scores['macro_f1'] if result.status=='success' else None
            event.update(status='executed',scores=scores,ml_status=result.status)
            tried[selected['id']]=scores
            write_json_atomic(source,state)
            print(case_id,arm,turn,selected['id'],round(mean(scores),6) if scores else result.status,flush=True)
        rows=read_rows(ledger)
        require(spend(rows)<=amount(case['cap_usd']),'Session cap exceeded')
        write_json_atomic(folder/'complete.json',{'state_sha256':sha(source),'ledger_sha256':sha(ledger),
                                                'contract_sha256':sha(BASE/'study_contract.json')})


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('stage',choices=['prepare','run'])
    parser.add_argument('--case')
    parser.add_argument('--arm',choices=ARMS)
    parser.add_argument('--live',action='store_true')
    args=parser.parse_args()
    if args.stage=='prepare':
        prepare()
    else:
        run(args.case,args.arm,args.live)
