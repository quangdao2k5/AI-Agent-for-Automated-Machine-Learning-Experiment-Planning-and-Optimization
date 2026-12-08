"""Prospective verification of a paired, two-repeat racing protocol."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
import fcntl
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from random import Random
from statistics import mean
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np
import pandas as pd
from scipy.io import arff
from sklearn.metrics import f1_score

from scripts import feedback_allocation_study as base
from scripts import feedback_racing as old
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
from src.proposer import ProposerFatalError
from src.registry import get_registry
from src.storage import write_json_atomic

ROOT=base.ROOT
BASE=ROOT/'artifacts/feedback_racing_replicated'
DATASETS=('wine','hill','phishing')
PROMPT="""Select one finalist for macro-F1. The screening metric is mean
macro-F1 on two repeated three-fold development splits. Candidates marked
already selected will receive the final repeat. Choose an eligible ID for the
remaining slot. State one reason and one testable macro-F1 expectation. Cite
one or two supplied IDs. If scores are null, outcome is unknown. Do not
claim outcomes, use other metrics, or invent facts."""


def load_data(name):
    with ZipFile(BASE/'sources'/f'{name}.zip') as archive:
        if name=='wine':
            with archive.open('winequality-red.csv') as source:
                frame=pd.read_csv(source,sep=';')
            y=(frame.pop('quality')>=6).astype(int)
        elif name=='hill':
            # Use the noisy source training file only and reserve our own group split.
            with archive.open('Hill_Valley_with_noise_Training.data') as source:
                frame=pd.read_csv(source)
            y=frame.pop(frame.columns[-1]).astype(int)
        elif name=='phishing':
            rows,_=arff.loadarff(StringIO(archive.read('Training Dataset.arff').decode('utf-8-sig')))
            frame=pd.DataFrame(rows)
            y=frame.pop(frame.columns[-1]).map({b'-1':0,b'1':1})
        else:
            raise ValueError('Undeclared dataset')
    X=frame.astype(float)
    require(not y.isna().any() and set(y)=={0,1} and np.isfinite(X.to_numpy()).all(),'Unexpected source format')
    ids=np.sort(np.random.default_rng(741).choice(len(X),min(len(X),2500),replace=False))
    X=X.iloc[ids].reset_index(drop=True)
    y=y.iloc[ids].astype(int).reset_index(drop=True)
    groups=X.groupby(list(X.columns),sort=False,dropna=False).ngroup().to_numpy()
    return X,y,groups,ids


@contextmanager
def runtime():
    with patch.multiple(base,BASE=BASE,DATASETS=DATASETS,load_data=load_data):
        yield


def prepare():
    p=BASE/'contract.json'
    require(not p.exists(),'Already frozen')
    with runtime():
        base.prepare()
        c=base.contract()
    for case in c['cases']:
        case['catalogue']=case['catalogue'][:24]
        require(len(case['catalogue'])==24,'Incomplete catalogue')
    c.update(scope='prospective replication after two exploratory trials, outcome-blind input held separately',
             screening=['primary','731'],confirmation='991',finalists=5,output_tokens=1000,
             test_gate='mean paired macro-F1 delta >= 0.002 with positive means on >=2 datasets',
             trace_gate='the score-dependent automatic finalists differ in >=4 of six pairs; all choices valid')
    for path in (Path(__file__),ROOT/'scripts/feedback_racing.py',BASE/'study_contract.json'):
        c['files'][str(path.relative_to(ROOT))]=sha(path)
    write_json_atomic(p,c)
    print('Frozen',len(c['cases']),'pairs, one request per arm, 159 CV fits per arm',flush=True)


def contract():
    c=read(BASE/'contract.json')
    verify_hashes(ROOT,c['files'])
    with runtime():
        require(base.contract()['versions']==c['versions'],'Environment changed')
    return c


def shortlist(case,screen,arm):
    pool=case['catalogue']
    fixed=[pool[0],next(a for a in pool if a['id']=='random_forest_0')]
    order=[a for a in pool if a not in fixed]
    Random(217+case['seed']).shuffle(order)
    if arm=='feedback':
        order.sort(key=lambda a:mean(screen[a['id']]) if None not in screen[a['id']] else -1,reverse=True)
    # Spend two slots in distinct families, so an entire budget is not spent
    # confirming two almost identical variations.
    top=[order[0],next(a for a in order if a['family']!=order[0]['family'])]
    automatic=[*fixed,*top]
    return automatic,[a for a in pool if a not in automatic]


def request(case,screen,automatic,eligible,arm):
    props={'action_id':{'type':'string','enum':[a['id'] for a in eligible]},
           'reason':{'type':'string'},'expectation':{'type':'string'},
           'basis_ids':{'type':'array','items':{'type':'string','enum':[a['id'] for a in case['catalogue']]},
                        'minItems':1,'maxItems':2},
           'observed_vs_lr':{'type':'string','enum':['higher','lower','tied','unknown']}}
    schema={'type':'object','properties':props,'required':list(props),'additionalProperties':False}
    payload={'metric':'macro_f1','split_repetitions':2,'dataset':case['metadata'],
             'auto_promoted':automatic,'eligible_candidates':eligible,
             'screening_macro_f1':{k:[round(v,6) if v is not None else None for v in s] for k,s in screen.items()}
                                  if arm=='feedback' else None}
    return [{'role':'system','content':PROMPT+' observed_vs_lr compares the mean of the two displayed scores for the chosen config against initial_lr.'},
            {'role':'user','content':json.dumps(payload,separators=(',',':'))}],schema


def checked_plan(text,schema,screen,arm):
    answer=json.loads(text)
    validate_shape(answer,schema)
    lhs=screen[answer['action_id']]
    rhs=screen['initial_lr']
    expected='unknown'
    if arm=='feedback' and None not in lhs and None not in rhs:
        delta=mean(round(v,6) for v in lhs)-mean(round(v,6) for v in rhs)
        expected='higher' if delta>1e-12 else 'lower' if delta< -1e-12 else 'tied'
    require(answer['observed_vs_lr']==expected,'Incorrect measured comparison with LR')
    require(answer['reason'].strip() and answer['expectation'].strip(),'Empty rationale')
    return answer


def run(case):
    c=contract()
    with runtime():
        X,y,foldsets,split,ids=base.bundle(case['dataset'],case['seed'])
        require(split_fingerprint(split)==case['split_sha256'] and split_fingerprint(foldsets)==case['folds_sha256']
                and sha256(ids.tobytes()).hexdigest()==case['sample_sha256'],'Data or split changed')
        measurements={a['id']:[old.measure(case,a,tag,foldsets[tag],X,y) for tag in c['screening']]
                      for a in case['catalogue']}
        scores={aid:[r['score'] for r in rows] for aid,rows in measurements.items()}
        write_json_atomic(BASE/'screen'/f"{case['id']}.json",measurements)
        for arm in c['arms']:
            folder=BASE/'sessions'/case['id']/arm
            folder.mkdir(parents=True,exist_ok=True)
            with (folder/'.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                if (folder/'complete.json').exists():
                    continue
                automatic,eligible=shortlist(case,scores,arm)
                msg,schema=request(case,scores,automatic,eligible,arm)
                ledger=folder/'ledger.jsonl'
                ledger.touch(exist_ok=True)
                path=folder/'plan.json'
                cap=case['cap_usd']
                cfg={'model':c['model'],'max_output_tokens':c['output_tokens'],'stage_cap_usd':cap,
                     'shared_cap_usd':cap,'max_stage_api_attempts':1,'prior_ledgers':[],'api_timeout_seconds':90}
                q=quote(msg,schema,cfg,c['profile'])
                require(q['reserved_usd']<cap,'Request exceeds cap')
                if path.exists():
                    state=read(path)
                    require(state['status']=='committed' and (msg,schema)==(state['messages'],state['schema']),
                            'Inspect unresolved request before resume')
                else:
                    state={'status':'requesting','messages':msg,'schema':schema}
                    write_json_atomic(path,state)
                    client=RequestBudgetClient(ROOT,cfg,ledger,case['id'],profile=c['profile'],case_cap=cap)
                    try:
                        response=client.chat(msg,response_schema=schema)
                        state.update(raw_response=response.text,response_id=response.response_id)
                        state['plan']=checked_plan(response.text,schema,scores,arm)
                        choice=state['plan']['action_id']
                    except (LLMOutputError,ProposerFatalError,ValueError) as exc:
                        choice=eligible[0]['id']
                        state['fallback']=type(exc).__name__
                    state.update(status='committed',choice=choice)
                    write_json_atomic(path,state)
                finalist_actions=[*automatic,next(a for a in eligible if a['id']==state['choice'])]
                finalists=[]
                for action in finalist_actions:
                    tag=c['confirmation']
                    extra=old.measure(case,action,tag,foldsets[tag],X,y)
                    values=[*scores[action['id']],extra['score']]
                    finalists.append({'action':action,'cv':mean(values) if None not in values else None,
                                      'scores':values,'confirmation_receipt':extra})
                winner=max((r for r in finalists if r['cv'] is not None),key=lambda r:r['cv'])
                write_json_atomic(folder/'complete.json',{'winner':winner,'finalists':finalists,
                    'plan_sha256':sha(path),'ledger_sha256':sha(ledger)})
                print(case['id'],arm,winner['action']['id'],round(winner['cv'],6),flush=True)


def evaluate():
    c=contract()
    selections=[];seen=set()
    for case in c['cases']:
        evidence=read(BASE/'screen'/f"{case['id']}.json")
        require(len(evidence)==24,'Incomplete screening')
        scores={aid:[r['score'] for r in rows] for aid,rows in evidence.items()}
        for rows in evidence.values():
            for receipt in rows:
                verify_measurement(receipt)
        for arm in c['arms']:
            folder=BASE/'sessions'/case['id']/arm
            result=read(folder/'complete.json')
            state=read(folder/'plan.json')
            row,=read_rows(folder/'ledger.jsonl')
            require(result['plan_sha256']==sha(folder/'plan.json') and result['ledger_sha256']==sha(folder/'ledger.jsonl'),'Receipt changed')
            automatic,eligible=shortlist(case,scores,arm)
            msg,schema=request(case,scores,automatic,eligible,arm)
            require((msg,schema)==(state['messages'],state['schema']),'Request differs')
            q=quote(msg,schema,{'model':c['model'],'max_output_tokens':c['output_tokens']},c['profile'])
            require(row['request_quote']==q and row['reserved_usd']==q['reserved_usd'] and
                    spend([row])<=amount(case['cap_usd']),'Budget verification failed')
            ok='plan' in state
            if row['status']=='response':
                require(row['response_id'] not in seen and not row.get('budget_anomaly'),'Response anomaly')
                seen.add(row['response_id'])
            if ok:
                require(checked_plan(state['raw_response'],schema,scores,arm)==state['plan'] and
                        state['choice']==state['plan']['action_id'] and state['response_id']==row['response_id'],'LLM decision differs')
            else:
                require(state['choice']==eligible[0]['id'],'Fallback differs')
            require([f['action']['id'] for f in result['finalists']]==[*(a['id'] for a in automatic),state['choice']],
                    'Finalist list differs')
            for f in result['finalists']:
                r=f['confirmation_receipt']
                verify_measurement(r)
                values=[*scores[f['action']['id']],r['score']]
                require(f['scores']==values and f['cv']==(mean(values) if None not in values else None),'Final CV differs')
            winner=max((f for f in result['finalists'] if f['cv'] is not None),key=lambda f:f['cv'])
            require(winner==result['winner'],'Winner differs from policy')
            selections.append({'case':case['id'],'arm':arm,'cv':winner['cv'],'config':winner['action']['config'],
                               'plan_valid':ok,'auto_ids':[a['id'] for a in automatic],
                               'usage_usd':float(spend([row],False)) if row['status']=='response' else 0,
                               'budget_usd':float(spend([row])),'response_status':row['status'],
                               'complete_sha256':sha(folder/'complete.json')})
    lock=BASE/'test_lock.json'
    record={'contract_sha256':sha(BASE/'contract.json'),'selections':selections}
    if lock.exists():
        require(read(lock)==record,'Frozen evaluation changed')
    else:
        write_json_atomic(lock,record)
    pairs=[]
    for case in c['cases']:
        X,y,groups,_=load_data(case['dataset'])
        split=create_splits(X,y,groups,case['seed'])
        require(split_fingerprint(split)==case['split_sha256'],'Test split changed')
        pair={'case':case['id'],'dataset':case['dataset'],'seed':case['seed']}
        for arm in c['arms']:
            row=next(r for r in selections if r['case']==case['id'] and r['arm']==arm)
            folder=BASE/'sessions'/case['id']/arm
            file,model=folder/'test.json',folder/'final.joblib'
            if not file.exists():
                cfg=decode_config(row['config'],get_registry())
                test=_fit_test(cfg,X,y,split,{'numeric_columns':list(X.columns),'categorical_columns':[]},model)
                write_json_atomic(file,{**test,'lock_sha256':sha(lock),'model_sha256':sha(model)})
            result=read(file)
            require(result['lock_sha256']==sha(lock) and result['model_sha256']==sha(model),'Test receipt differs')
            cm=np.asarray(result['test_confusion_matrix'])
            require(cm.sum()==len(split['test_indices']),'Wrong test count')
            yy=[i for i in range(2) for j in range(2) for _ in range(cm[i,j])]
            pred=[j for i in range(2) for j in range(2) for _ in range(cm[i,j])]
            require(abs(f1_score(yy,pred,average='macro')-result['test_macro_f1'])<1e-12,'Test F1 differs')
            pair[arm]=result['test_macro_f1']
        pairs.append({**pair,'delta':pair['feedback']-pair['blind']})
    means={name:mean(r['delta'] for r in pairs if r['dataset']==name) for name in DATASETS}
    compare=sum(selections[i]['auto_ids']!=selections[i+1]['auto_ids'] for i in range(0,len(selections),2))
    result={'pairs':pairs,'by_dataset':means,'mean_delta':mean(means.values()),
            'score_gate':mean(means.values())>=.002 and sum(v>1e-12 for v in means.values())>=2,
            'trace_gate':compare>=4 and all(r['plan_valid'] for r in selections),'screening_changes':compare,
            'valid_plans':sum(r['plan_valid'] for r in selections),'responses':len(seen),
            'usage_usd':sum(r['usage_usd'] for r in selections),'budget_usd':sum(r['budget_usd'] for r in selections),
            'locked_selections_sha256':sha(lock)}
    write_json_atomic(BASE/'results.json',result)
    print(json.dumps(result,indent=2))


def verify_measurement(receipt):
    path=ROOT/receipt['path']
    require(sha(path)==receipt['sha256'],'Measurement changed')
    raw=read(path)
    if raw['status']=='success':
        require(abs(verified_score(raw)-receipt['score'])<1e-12,'Measurement score mismatch')
    else:
        require(receipt['score'] is None,'Failed result cannot have a score')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('stage',choices=['prepare','run','evaluate'])
    p.add_argument('--live',action='store_true')
    args=p.parse_args()
    if args.stage=='prepare':
        prepare()
    elif args.stage=='evaluate':
        evaluate()
    else:
        require(args.live,'Explicit live flag required')
        c=contract()
        with (BASE/'.batch.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            with ProcessPoolExecutor(max_workers=3) as pool:
                list(pool.map(run,c['cases']))
