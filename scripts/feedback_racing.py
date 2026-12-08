"""Compare using and withholding first-round CV to allocate further trials."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import fcntl
import json
from pathlib import Path
from random import Random
from statistics import mean

import numpy as np

from scripts import feedback_allocation_study as base
from scripts.attainable_target_gate import verified_score, verify_hashes
from scripts.grounded_runtime.budget import amount, spend
from scripts.grounded_suite import read, require, sha
from scripts.matched_v1.decision import validate_shape
from scripts.run_budget_calibration import read_rows
from scripts.selection_v2.client import RequestBudgetClient
from scripts.selection_v2.guard import quote
from scripts.verify_published_targets import split_fingerprint
from src.data_manager import create_splits
from src.final_evaluation import _fit_test
from src.llm.client import LLMOutputError
from src.llm.integrity import decode_config
from src.proposer import ProposerBudgetExhausted, ProposerFatalError
from src.registry import get_registry
from src.runner import run_experiment
from src.storage import write_json_atomic

BASE=base.BASE/'racing'
PROMPT="""Choose one more configuration for extended cross-validation. We have
screened a predefined catalogue on one three-fold split. A shared logistic
regression and two selected candidates already receive extended measurement.
Choose one different ID from eligible_candidates; avoid redundant variations
if the provided evidence supports a plausible alternative. If scores are null,
choose using configuration and dataset metadata and state that outcomes are unknown.
Treat a screening score as provisional. Give one short reason, one testable
expectation, and cite zero to two candidate IDs from the supplied evidence."""


def prepare():
    c=base.contract()
    require(not (BASE/'sessions').exists(),'Racing has already started')
    require(not (base.BASE/'test_selection_lock.json').exists(),'Holdout has already been opened')
    for case in c['cases']:
        case['catalogue']=case['catalogue'][:24]
        require(len(case['catalogue'])==24 and
                all(sum(a['family']==family for a in case['catalogue'])==3 for family in base.VARIANTS),
                'Catalogue should cover three configs per family')
        case['remaining_caps']={}
        for arm in c['arms']:
            ledger=base.BASE/'sessions'/case['id']/arm/'ledger.jsonl'
            receipt=read(ledger.parent/'complete.json')
            require(receipt['ledger_sha256']==sha(ledger),'First experiment ledger changed')
            remaining=amount(case['cap_usd'])-spend(read_rows(ledger))
            require(remaining>0,'Combined session budget is exhausted')
            case['remaining_caps'][arm]=str(remaining)
            c['files'][str(ledger.relative_to(base.ROOT))]=sha(ledger)
    c.update(output_tokens=1000,trials=24,screening_folds='primary',
             finalists=4,confirmation_folds=['731','991'],primary_gate='mean delta >= .002 and >= 2 positive dataset means',
             scope='paired one-call racing with 96 ML folds per arm; locked before any test results',
             source_allocation_contract_sha256=sha(base.BASE/'study_contract.json'))
    c['files'][str(Path(__file__).resolve().relative_to(base.ROOT))]=sha(Path(__file__))
    write_json_atomic(BASE/'contract.json',c)
    print('Racing frozen on six splits with twelve API calls maximum',flush=True)


def contract():
    c=read(BASE/'contract.json')
    verify_hashes(base.ROOT,c['files'])
    require(base.contract()['versions']==c['versions'],'Versions changed')
    require(c['source_allocation_contract_sha256']==sha(base.BASE/'study_contract.json'),'Source split contract changed')
    return c


def measure(case,action,tag,folds,X,y):
    config=decode_config(action['config'],get_registry())
    path=base.BASE/'cache'/case['id']/action['id']/f'{tag}.json'
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.with_suffix('.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if not path.exists():
            raw=run_experiment(config,X,y,folds,list(X.columns),[],timeout=90).to_dict()
            write_json_atomic(path,raw)
        raw=read(path)
        require(raw['config']==config.to_dict(),'Measurement config differs')
        if raw['status']=='success':
            verified_score(raw)
            require([int(np.asarray(cm).sum()) for cm in raw['confusion_matrices']]==
                    [len(va) for _,va in folds],'Fold size mismatch')
        return {'path':str(path.relative_to(base.ROOT)),'sha256':sha(path),
                'score':raw['mean_cv_macro_f1'] if raw['status']=='success' else None}


def shortlist(case,scores,arm):
    baseline,*others=case['catalogue']
    order=list(others)
    Random(217+case['seed']).shuffle(order)
    if arm=='feedback':
        # Break ties using the exact fixed priority of the blind arm.
        order.sort(key=lambda a:scores[a['id']] if scores[a['id']] is not None else -1,reverse=True)
    automatic=[baseline,*order[:2]]
    nominated={a['id'] for a in automatic}
    eligible=[a for a in case['catalogue'] if a['id'] not in nominated]
    return automatic,eligible


def build_request(case,screen,automatic,eligible,arm):
    all_ids=[a['id'] for a in case['catalogue']]
    fields={'action_id':{'type':'string','enum':[a['id'] for a in eligible]},
            'reason':{'type':'string'},'expectation':{'type':'string'},
            'basis_ids':{'type':'array','items':{'type':'string','enum':all_ids},'maxItems':2}}
    schema={'type':'object','additionalProperties':False,'properties':fields,'required':list(fields)}
    payload={'dataset':case['metadata'],'auto_promoted':automatic,'eligible_candidates':eligible,
             'screening_cv':screen if arm=='feedback' else None}
    return [{'role':'system','content':PROMPT},{'role':'user','content':json.dumps(payload,separators=(',',':'))}],schema


def run_arm(case,c,screen,X,y,foldsets,arm):
    folder=BASE/'sessions'/case['id']/arm
    folder.mkdir(parents=True,exist_ok=True)
    ledger=folder/'ledger.jsonl'
    ledger.touch(exist_ok=True)
    statepath=folder/'selection.json'
    automatic,eligible=shortlist(case,screen,arm)
    msg,schema=build_request(case,screen,automatic,eligible,arm)
    cap=case['remaining_caps'][arm]
    model_cfg={'model':c['model'],'max_output_tokens':c['output_tokens'],'prior_ledgers':[],
               'stage_cap_usd':cap,'shared_cap_usd':cap,'max_stage_api_attempts':1,
               'api_timeout_seconds':90}
    request_quote=quote(msg,schema,model_cfg,c['profile'])
    require(amount(request_quote['reserved_usd'])<=amount(cap),'Request outside cap')
    candidates={a['id']:a for a in eligible}
    if statepath.exists():
        state=read(statepath)
        require(state['status']=='selected' and state['messages']==msg and state['schema']==schema,'Reconcile pending selection')
    else:
        state={'status':'requesting','messages':msg,'schema':schema}
        write_json_atomic(statepath,state)
        client=RequestBudgetClient(base.ROOT,model_cfg,ledger,case['id'],profile=c['profile'],case_cap=cap)
        fallback=min(eligible,key=lambda a:all_ids_index(case,a['id']))['id']
        try:
            response=client.chat(msg,response_schema=schema)
            state['raw_response']=response.text
            state['response_id']=response.response_id
            plan=json.loads(response.text)
            validate_shape(plan,schema)
            require(plan['reason'].strip() and plan['expectation'].strip(),'Missing reason or expectation')
            state['plan']=plan
            selected=plan['action_id']
        except (LLMOutputError, ProposerBudgetExhausted, ProposerFatalError, ValueError) as exc:
            state['fallback']=type(exc).__name__
            selected=fallback
        state.update(status='selected',selected=selected)
        write_json_atomic(statepath,state)
    rows=read_rows(ledger)
    require(len(rows)==1 and rows[0]['request_quote']==request_quote and
            spend(rows)<=amount(cap),'Request or budget mismatch')
    finalist_actions=[*automatic,candidates[state['selected']]]
    finalists=[]
    for action in finalist_actions:
        trial=action['id']
        extra=[measure(case,action,tag,foldsets[tag],X,y) for tag in c['confirmation_folds']]
        metrics=[screen[trial],*[r['score'] for r in extra]]
        finalists.append({'config':action['config'],'id':trial,'mean_cv':mean(metrics) if all(m is not None for m in metrics) else None,
                          'repeat_means':metrics,'receipts':extra})
    winner=max((r for r in finalists if r['mean_cv'] is not None),key=lambda r:r['mean_cv'])
    points={'arm':arm,'case':case['id'],'finalists':finalists,'winner':winner,
            'screened_count':len(screen),'valid_plan':'plan' in state,
            'selection_sha256':sha(statepath),'ledger_sha256':sha(ledger),
            'budget_usd':float(spend(rows)),'usage_usd':float(spend([r for r in rows if r['status']=='response'],False)),
            'held_requests':sum(r['status']=='unknown' for r in rows)}
    write_json_atomic(folder/'complete.json',points)
    print(case['id'],arm,winner['id'],round(winner['mean_cv'],6),flush=True)


def all_ids_index(case,trial_id):
    return next(i for i,a in enumerate(case['catalogue']) if a['id']==trial_id)


def run_case(case,c):
    X,y,foldsets,split,_=base.bundle(case['dataset'],case['seed'])
    require(split_fingerprint(split)==case['split_sha256'] and split_fingerprint(foldsets)==case['folds_sha256'],
            'Fold split differs')
    first=c['screening_folds']
    screen={a['id']:measure(case,a,first,foldsets[first],X,y) for a in case['catalogue']}
    write_json_atomic(BASE/'screens'/f"{case['id']}.json",screen)
    scores={i:r['score'] for i,r in screen.items()}
    for arm in c['arms']:
        run_arm(case,c,scores,X,y,foldsets,arm)


def evaluate():
    c=contract()
    lock=BASE/'test_selection_lock.json'
    locked=[]
    for case in c['cases']:
        screen=read(BASE/'screens'/f"{case['id']}.json")
        require(len(screen)==24,'Missing screening experiment')
        for r in screen.values():
            require(sha(base.ROOT/r['path'])==r['sha256'],'Screening evidence changed')
        scores={i:r['score'] for i,r in screen.items()}
        for arm in c['arms']:
            folder=BASE/'sessions'/case['id']/arm
            summary=read(folder/'complete.json')
            state=read(folder/'selection.json')
            automatic,eligible=shortlist(case,scores,arm)
            require([r['id'] for r in summary['finalists']]==[*(a['id'] for a in automatic),state['selected']],
                    'Finalist replay failed')
            require(summary['selection_sha256']==sha(folder/'selection.json') and
                    summary['ledger_sha256']==sha(folder/'ledger.jsonl'),'Selection receipt changed')
            m,s=build_request(case,scores,automatic,eligible,arm)
            require((m,s)==(state['messages'],state['schema']),'Prompt or schema changed')
            for finalist in summary['finalists']:
                for r in finalist['receipts']:
                    require(sha(base.ROOT/r['path'])==r['sha256'],'Extended measurement changed')
                values=[scores[finalist['id']],*[r['score'] for r in finalist['receipts']]]
                require(values==finalist['repeat_means'],'Finalist CV evidence differs')
            locked.append(summary)
    value={'contract_sha256':sha(BASE/'contract.json'),'sessions':locked}
    if lock.exists():
        require(read(lock)==value,'Test selection changed')
    else:
        write_json_atomic(lock,value)
    results=[]
    for case in c['cases']:
        X,y,groups,_=base.load_data(case['dataset'])
        split=create_splits(X,y,groups,case['seed'])
        require(split_fingerprint(split)==case['split_sha256'],'Test split changed')
        row={'case':case['id'],'dataset':case['dataset'],'seed':case['seed']}
        for arm in c['arms']:
            summary=next(r for r in locked if r['case']==case['id'] and r['arm']==arm)
            folder=BASE/'sessions'/case['id']/arm
            path=folder/'test.json'
            model=folder/'final.joblib'
            if not path.exists():
                cfg=decode_config(summary['winner']['config'],get_registry())
                test=_fit_test(cfg,X,y,split,{'numeric_columns':list(X.columns),'categorical_columns':[]},model)
                write_json_atomic(path,{**test,'selection_lock_sha256':sha(lock),'model_sha256':sha(model)})
            saved=read(path)
            require(saved['selection_lock_sha256']==sha(lock) and saved['model_sha256']==sha(model),'Test receipt differs')
            row[arm]=saved['test_macro_f1']
        results.append({**row,'delta':row['feedback']-row['blind']})
    by_dataset={name:mean(r['delta'] for r in results if r['dataset']==name) for name in base.DATASETS}
    average=mean(by_dataset.values())
    result={'pairs':results,'means':{a:mean(r[a] for r in results) for a in c['arms']},'mean_delta':average,
            'by_dataset':by_dataset,'gate_passed':average>=.002 and sum(v>1e-12 for v in by_dataset.values())>=2,
            'budget_usd':sum(r['budget_usd'] for r in locked),'usage_usd':sum(r['usage_usd'] for r in locked),
            'valid_plans':sum(r['valid_plan'] for r in locked),'holds':sum(r['held_requests'] for r in locked),
            'locked_selections_sha256':sha(lock)}
    write_json_atomic(BASE/'results.json',result)
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('stage',choices=['prepare','run','evaluate'])
    parser.add_argument('--live',action='store_true')
    args=parser.parse_args()
    if args.stage=='prepare':
        prepare()
    elif args.stage=='run':
        require(args.live,'Explicit live flag required')
        c=contract()
        with (BASE/'.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            with ThreadPoolExecutor(max_workers=4) as pool:
                list(pool.map(lambda case:run_case(case,c),c['cases']))
    else:
        evaluate()
