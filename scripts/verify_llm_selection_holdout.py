"""Fixed two-model validation on the UCI Raisin dataset."""
import argparse
from contextlib import contextmanager
from dataclasses import replace
import fcntl
from importlib import import_module
from importlib.metadata import version
from io import BytesIO, StringIO
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np
import pandas as pd
from scipy.io import arff
from sklearn.model_selection import StratifiedGroupKFold

from scripts.attainable_target_gate import verified_score, verify_hashes
from scripts.grounded_groups import data_profile
from scripts.grounded_runtime.budget import amount, spend
from scripts.grounded_suite import read, require, sha
from scripts.run_budget_calibration import read_rows
from scripts.selection_v4 import audit_checked, study
from scripts.verify_published_targets import split_fingerprint
from src.data_manager import create_splits, validate_cv_folds
from src.final_evaluation import _fit_test
from src.llm.integrity import decode_config
from src.proposers.llm_agent import make_dataset_summary
from src.registry import get_registry
from src.schemas import ExperimentConfig, ExperimentResult, PreprocessingConfig
from src.storage import get_best_so_far, write_json_atomic

ROOT = study.ROOT
BASE = ROOT/'artifacts/model_selection_holdout'
ARCHIVE = BASE/'sources/raisin.zip'
DATASET = 'uci_raisin_850'
SEEDS = (42, 137)
MODELS = ('nano', 'mini')


def load():
    with ZipFile(ARCHIVE) as outer:
        with ZipFile(BytesIO(outer.read('Raisin_Dataset.zip'))) as inner:
            content = inner.read('Raisin_Dataset/Raisin_Dataset.arff')
    rows, metadata = arff.loadarff(StringIO(content.decode('utf-8')))
    frame = pd.DataFrame(rows)
    labels = frame.pop('Class').str.decode('utf-8')
    mapping = {'Besni': 0, 'Kecimen': 1}
    require(labels.value_counts().to_dict()=={'Besni':450, 'Kecimen':450}, 'Unexpected class counts')
    require(frame.shape==(900,7) and all(metadata[col][0]=='numeric' for col in frame), 'Unexpected Raisin format')
    X = frame.astype(float)
    require(np.isfinite(X.to_numpy()).all(), 'Unexpected missing or infinite value')
    y = labels.map(mapping).astype(int)
    groups = X.groupby(list(X.columns), sort=False, dropna=False).ngroup().to_numpy()
    return X,y,groups


def bundle(data_id, seed):
    require(data_id==850 and seed in SEEDS, 'Undeclared case')
    X,y,groups = load()
    split = create_splits(X,y,groups,seed)
    dev = split['dev_indices']
    X,y = X.iloc[dev].reset_index(drop=True),y.iloc[dev].reset_index(drop=True)
    foldsets = {'primary':split['cv_folds']}
    for repeat in (731,991):
        foldsets[str(repeat)] = list(StratifiedGroupKFold(3,shuffle=True,random_state=repeat).split(X,y,groups[dev]))
    for folds in foldsets.values():
        validate_cv_folds(folds,len(y),y.to_numpy(),groups[dev])
    metadata = make_dataset_summary(DATASET,X,y,list(X.columns),[])
    return {'X':X,'y':y,'split':split,'foldsets':foldsets,'folds':split['cv_folds'],'metadata':metadata}


def validate_result(result,data_id,seed,split):
    require(data_id==850 and result['config']['dataset']==DATASET and result['config']['seed']==seed,
            'Result dataset/seed mismatch')
    if result['status']=='success':
        verified_score(result)
        require([int(np.asarray(cm).sum()) for cm in result['confusion_matrices']]==
                [len(va) for _,va in split['cv_folds']], 'Confusion matrix sizes differ')


def folder_for(model, case):
    return BASE/'sessions'/model/case['id']


def bind_validator(validator):
    # Only replace the OpenML-specific identifier in the stored configuration.
    def validate(*args, **kwargs):
        return validator(*args, **{**kwargs,'dataset':DATASET})
    return validate


@contextmanager
def runtime():
    from contextlib import ExitStack
    normal = import_module(study.prior.normal_run.__module__)
    repair = import_module(study.prior.repair_run.__module__)
    with ExitStack() as stack:
        stack.enter_context(patch.multiple(study,BASE=BASE,folder_for=folder_for,validate_result_context=validate_result))
        stack.enter_context(patch.object(study.prior,'bundle',bundle))
        for module in (normal,repair,audit_checked.normal,audit_checked.repair):
            stack.enter_context(patch.object(module,'validate_response',bind_validator(module.validate_response)))
        stack.enter_context(patch.object(audit_checked,'validate_result_context',validate_result))
        yield


def prepare():
    require(not (BASE/'contract.json').exists(), 'Matrix already frozen')
    previous = read(ROOT/'artifacts/model_selection_v4/contract.json')
    policy_path = ROOT/'configs/grounded_cost_policy_v4.json'
    policy = read(policy_path)
    group = 'maximize__numeric'
    cap = policy['groups'][group]['cap_usd']
    cases=[]
    with runtime():
        for seed in SEEDS:
            b = bundle(850, seed)
            meta = {'n_features':b['X'].shape[1], 'minority_fraction':float(b['y'].value_counts(normalize=True).min()),
                    'missing_fraction':0., 'has_categorical':False}
            require(data_profile(meta)=='numeric','Dataset falls outside profile A')
            case_id = f'raisin_{seed}'
            case = {'id':case_id,'data_id':850,'seed':seed,'profile':'numeric','collection_cap_usd':cap,
                    'split_sha256':split_fingerprint(b['split']),'foldsets_sha256':split_fingerprint(b['foldsets']),
                    'objectives':[{'group':group,'cap_usd':cap,'target':None}]}
            config=ExperimentConfig('logistic_regression',{'C':1.},PreprocessingConfig(),
                                    dataset=DATASET,seed=seed,experiment_id='baseline')
            initial=study.Executor(case,b)(config)
            require(initial.status=='success','LR failed')
            path=BASE/'baselines'/f'{case_id}.json'
            write_json_atomic(path, initial.to_dict())
            case.update(baseline_file=str(path.relative_to(ROOT)),baseline_score=initial.mean_cv_macro_f1,
                        dev_rows=len(b['X']),test_rows=len(b['split']['test_indices']))
            cases.append(case)
    sources=[ARCHIVE,Path(__file__),policy_path,ROOT/'configs/experiment_space.json',ROOT/'uv.lock',
             ROOT/'artifacts/model_selection_v4/contract.json',ROOT/'artifacts/model_selection_v4/analysis.json',
             *[ROOT/c['baseline_file'] for c in cases]]
    for parent in ('src','scripts'):
        sources.extend((ROOT/parent).rglob('*.py'))
    contract={'date':'2026-11-29','dataset':DATASET,'uci_id':850,'source':'https://archive.ics.uci.edu/dataset/850/raisin+dataset',
              'label_mapping':{'Besni':0,'Kecimen':1},'cases':cases,
              'models':{'nano':previous['models']['nano'],'mini':previous['models']['reference']},
              'profiles':{'nano':previous['profiles']['nano'],'mini':previous['profiles']['reference']},
              'max_slots':24,'max_requests':46,'normal_output_tokens':4000,'repair_output_tokens':2000,
              'api_timeout_seconds':300,'total_cap_usd':round(len(MODELS)*len(SEEDS)*cap,9),
              'versions':{p:version(p) for p in ('numpy','scipy','pandas','scikit-learn','tiktoken','openai')},
              'config_selection':'earliest best successful development mean macro-F1 across 9 folds',
              'llm_selection':'mean paired held-out macro-F1 across the two fixed seeds, then mean CV macro-F1, then v4 development winner',
              'test_policy':'one refit per frozen configuration after all sessions complete and pass audit',
              'files':{str(p.resolve().relative_to(ROOT)):sha(p) for p in sources}}
    write_json_atomic(BASE/'contract.json',contract)
    print(f'Frozen {len(SEEDS)*len(MODELS)} sessions at total cap {contract["total_cap_usd"]:.3f} USD',flush=True)


def run(model,seed,live):
    require(live,'Explicit live flag required')
    with runtime():
        contract=study.contract()
        case=next(c for c in contract['cases'] if c['seed']==seed)
        folder=folder_for(model,case)
        folder.mkdir(parents=True,exist_ok=True)
        with (folder/'.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            if (folder/'complete.json').exists():
                return
            ledger=folder/'ledger.jsonl'
            ledger.touch(exist_ok=True)
            require(not (folder/'last_api_error.json').exists() and
                    all(r['status']=='response' and not r.get('budget_anomaly') for r in read_rows(ledger)), 'Unresolved transport failure')
            b=bundle(case['data_id'],seed)
            require(split_fingerprint(b['split'])==case['split_sha256'] and
                    split_fingerprint(b['foldsets'])==case['foldsets_sha256'],'Split changed')
            prior=ExperimentResult.from_dict(read(ROOT/case['baseline_file']))
            session={'id':case['id'],'method':'with_feedback'}
            cap=case['collection_cap_usd']
            cfg={'prior_ledgers':[],'stage_cap_usd':cap,'shared_cap_usd':cap,
                 'max_stage_api_attempts':contract['max_requests'],'model':contract['models'][model],
                 'max_output_tokens':contract['normal_output_tokens'],'api_timeout_seconds':contract['api_timeout_seconds']}
            def client(config):
                return study.GoalClient(ROOT,config,ledger,case['id'],profile=contract['profiles'][model],case_cap=cap,case=case)
            path=folder/'state.json'
            state=read(path) if path.exists() else None
            executor=study.Executor(case,b)
            if not state or state.get('phase','normal')=='normal':
                state=study.prior.normal_run(session,case,b,prior,folder,client(cfg),executor=executor)
                if state['status']=='invalid_output_stop':
                    state.update(status='running',phase='repair',event_prefix_count=len(state['events']))
                    write_json_atomic(path,state)
            if state.get('phase')=='repair' and state['status']=='running':
                repair_cfg={**cfg,'max_output_tokens':contract['repair_output_tokens']}
                state=study.prior.repair_run(session,case,b,prior,folder,client(repair_cfg),executor=executor)
            rows=read_rows(ledger)
            require(spend(rows)<=amount(cap) and len(rows)<=contract['max_requests'],'Per-session limit exceeded')
            write_json_atomic(folder/'complete.json',{'contract_sha256':sha(BASE/'contract.json'),
                'state_sha256':sha(path),'ledger_sha256':sha(ledger),'model':model,
                'case_id':case['id'],'status':state['status'],'slots':len(state['results'])})
            print(f'{model} seed {seed}: {state["status"]}, {len(state["results"])} ML slots',flush=True)


def finish():
    with runtime():
        contract=study.contract()
        audit_checked.main('all')  # verifies all receipts before test access
        winners=[]
        for seed in SEEDS:
            case=next(c for c in contract['cases'] if c['seed']==seed)
            for model in MODELS:
                folder=folder_for(model,case)
                state=read(folder/'state.json')
                rows=read_rows(folder/'ledger.jsonl')
                known=[r for r in rows if r['status']=='response']
                best=get_best_so_far([ExperimentResult.from_dict(r) for r in state['results']])
                require(best is not None,'No successful configuration')
                winners.append({'model':model,'seed':seed,'selected_config':best.config.to_dict(),
                                'cv_macro_f1':best.mean_cv_macro_f1,'baseline_cv':case['baseline_score'],
                                'slots':len(state['results']),'attempts':len(rows),
                                'unknown_requests':len(rows)-len(known),
                                'status':state['status'],'usage_usd':float(spend(known,False)),
                                'budget_usd':float(spend(rows)),'state_sha256':sha(folder/'state.json')})
        spent=sum(amount(r['budget_usd']) for r in winners)
        require(spent<=amount(contract['total_cap_usd']),'Total cap exceeded')
        selection=BASE/'locked_configs.json'
        if selection.exists():
            require(read(selection)['rows']==winners,'Configuration lock changed')
        else:
            write_json_atomic(selection,{'rows':winners,'audit_sha256':sha(BASE/'all_audit.json')})
        X,y,groups=load()
        test_meta={'numeric_columns':list(X.columns),'categorical_columns':[]}
        scores=[]
        for row in winners:
            case=next(c for c in contract['cases'] if c['seed']==row['seed'])
            folder=folder_for(row['model'],case)
            test_path=folder/'test.json'
            identity={'locked_configs_sha256':sha(selection),'state_sha256':row['state_sha256']}
            if not test_path.exists():
                split=create_splits(X,y,groups,row['seed'])
                require(split_fingerprint(split)==case['split_sha256'],'Holdout split changed')
                config=decode_config(row['selected_config'],get_registry())
                evaluation=_fit_test(config,X,y,split,test_meta,folder/'model.joblib')
                write_json_atomic(test_path,{**evaluation,**identity,'model_sha256':sha(folder/'model.joblib')})
            result=read(test_path)
            require(all(result[k]==v for k,v in identity.items()) and
                    result['model_sha256']==sha(folder/'model.joblib'),'Test receipt mismatch')
            scores.append({**row,**result})
        summaries={}
        for model in MODELS:
            rr=[r for r in scores if r['model']==model]
            summaries[model]={key:float(np.mean([r[key] for r in rr])) for key in ('test_macro_f1','cv_macro_f1')}
        selected=max(MODELS,key=lambda m:(summaries[m]['test_macro_f1'],summaries[m]['cv_macro_f1'],m=='nano'))
        test_indices=[set(create_splits(X,y,groups,seed)['test_indices']) for seed in SEEDS]
        payload={'selected':selected,'models':summaries,'results':scores,'test_overlap_rows':len(test_indices[0]&test_indices[1]),
                 'new_usage_usd':sum(r['usage_usd'] for r in winners),'new_budget_usd':float(spent),
                 'contract_sha256':sha(BASE/'contract.json'),'locked_configs_sha256':sha(selection)}
        write_json_atomic(BASE/'analysis.json',payload)
        print(payload['models'],selected,payload['new_usage_usd'],payload['new_budget_usd'],flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['prepare','run','finish'])
    parser.add_argument('--model',choices=MODELS)
    parser.add_argument('--seed',type=int,choices=SEEDS)
    parser.add_argument('--live',action='store_true')
    args=parser.parse_args()
    if args.action=='prepare':
        prepare()
    elif args.action=='run':
        run(args.model,args.seed,args.live)
    else:
        finish()
