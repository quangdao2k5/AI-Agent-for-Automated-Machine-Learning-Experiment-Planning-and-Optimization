"""Staged request-level budget study. --prepare is offline; other stages use API.

Never modifies earlier calibration artifacts. One frozen model per study.
"""
import argparse,copy,fcntl,hashlib,json,sys
from contextlib import ExitStack
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from sklearn.datasets import make_classification,make_moons
from sklearn.model_selection import StratifiedKFold,train_test_split
import scripts.run_budget_calibration as cal
from scripts.continue_budget_calibration import bounded_costs
from scripts.policy_json_adapter import install
from scripts.request_policy_core import classify,VERSION,replay_cap,meets_quality,select_cap
from src.proposer import ProposerFatalError
from src.registry import get_registry
from src.schemas import ExperimentConfig,PreprocessingConfig
from src.proposers.random_search import RandomSearchProposer
from src.storage import write_json_atomic

OUT=ROOT/'artifacts/week7/request_policy_v2'


def generated(profile,seed):
    validation=seed>=900
    count=1200 if validation else 1000
    cats=[]
    if profile=='moons':
        x,y=make_moons(n_samples=count,noise=.25 if validation else .22,random_state=seed)
    else:
        n=80 if profile=='high_dim' else 16
        x,y=make_classification(n_samples=count,n_features=n,n_informative=8,n_redundant=2,
            weights=[.88,.12] if validation and profile=='imbalanced' else ([.9,.1] if profile=='imbalanced' else [.5,.5]),
            flip_y=(.2 if validation else .25) if profile=='noisy' else .02,
            class_sep=(1.6 if validation else 1.8) if profile=='linear' else 1.,random_state=seed)
    X=pd.DataFrame(x,columns=[f'x{i}' for i in range(x.shape[1])]);y=pd.Series(y)
    if profile=='mixed':
        for c in ['x0','x1','x2']:
            X[c]=pd.cut(X[c],[-np.inf,-.5,.5,np.inf],labels=['low','mid','high']).astype(object);cats.append(c)
        X=X.mask(np.random.default_rng(seed).random(X.shape)<(.12 if validation else .08))
    dev,_=train_test_split(np.arange(len(y)),test_size=.2,stratify=y,random_state=seed)
    X,y=X.iloc[dev].reset_index(drop=True),y.iloc[dev].reset_index(drop=True)
    folds=list(StratifiedKFold(3,shuffle=True,random_state=seed).split(X,y))
    return X,y,folds,[c for c in X if c not in cats],cats


def sources():
    paths=[*sorted((ROOT/'src').rglob('*.py')),ROOT/'scripts/run_budget_calibration.py',
           ROOT/'scripts/continue_budget_calibration.py',Path(__file__),ROOT/'scripts/request_policy_core.py',ROOT/'scripts/policy_json_adapter.py',
           ROOT/'configs/request_policy_study_v2.json',ROOT/'configs/experiment_space.json',ROOT/'uv.lock']
    return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


def prepare(config):
    refs=OUT/'references';refs.mkdir(exist_ok=True)
    reg=get_registry();manifest=[]
    partitions=[('gate',[config['quality_gate']['seed']],config['quality_gate']['profiles']),
                ('train',config['train_seeds'],config['profiles']),('validation',config['validation_seeds'],config['profiles'])]
    for partition,seeds,profiles in partitions:
        for seed in seeds:
            for profile in profiles:
                ref_path=refs/f'{profile}_{seed}.json'
                if ref_path.exists():ref=json.loads(ref_path.read_text())
                else:
                    X,y,folds,nums,cats=generated(profile,seed)
                    metadata={'n_samples':len(X),'n_features':len(X.columns),'has_categorical':bool(cats),
                              'minority_fraction':float(y.value_counts(normalize=True).min()),'missing_fraction':float(X.isna().mean().mean())}
                    results=[]
                    for model in reg.get_model_ids():
                        c=RandomSearchProposer(profile,seed).make_initial_config() if model=='logistic_regression' else ExperimentConfig(model,dict(reg.get_model_spec(model).defaults),PreprocessingConfig(),dataset=profile,seed=seed)
                        r=cal.run_experiment(c,X,y,folds,nums,cats,timeout=config['timeout_seconds']);results.append(r.to_dict())
                    if any(r['status']!='success' for r in results):raise ValueError('Reference failed; inspect before API: '+profile)
                    initial=next(r['mean_cv_macro_f1'] for r in results if r['config']['model_id']=='logistic_regression')
                    ref={'metadata':metadata,'baseline_cv':initial,'reference_cv':max(r['mean_cv_macro_f1'] for r in results),
                         'results':results,'data_sha256':hashlib.sha256(X.to_csv(index=False).encode()+y.to_csv(index=False).encode()).hexdigest()}
                    write_json_atomic(ref_path,ref)
                goals=[None] if partition=='gate' else [None,*config['target_headroom_fractions']]
                for fraction in goals:
                    request={'objective':'maximize' if fraction is None else 'target','metric':'macro_f1','constraints':{},'baseline_cv':ref['baseline_cv']}
                    if fraction is not None:request['target_cv']=ref['baseline_cv']+fraction*(1-ref['baseline_cv'])
                    group=classify(request,ref['metadata'])
                    cid=f'{partition}_{profile}_{"maximize" if fraction is None else str(fraction).replace(".","p")}'
                    case={'id':cid,'profile':profile,'slots':config['quality_gate']['slots'] if partition=='gate' else config['max_ml_slots'],
                          'goal':'search' if fraction is None else 'target',
                          'request':'Optimize the full permitted pipeline. '+('Find the best CV macro-F1 possible.' if fraction is None else 'Reach the specified CV macro-F1 target.')+' Request contract: '+json.dumps(request)}
                    if fraction is not None:case['target']=request['target_cv']
                    manifest.append({'partition':partition,'seed':seed,'case':case,'request':request,'group':group,
                                     'reference_file':str(ref_path.relative_to(OUT))})
                print(json.dumps({'prepared':profile,'seed':seed,'partition':partition}),flush=True)
    write_json_atomic(OUT/'tasks.json',manifest)
    return manifest


def session_path(task,config):
    return OUT/'sessions'/f"{task['case']['id']}/seed_{task['seed']}/{config['model']['id']}"


def run_task(task,config,cap):
    runtime={**config,'session_cap_usd':cap}
    path=session_path(task,config)
    if (path/'decisions.jsonl').exists() and not (path/'summary.json').exists():
        raise ValueError('Interrupted session requires review; do not silently retry')
    row=cal.run_one(task['case'],task['seed'],config['model'],runtime,OUT)
    entries=cal.read_rows(path/'decisions.jsonl')
    row['duplicates']=sum(e.get('status')=='rejected' and e.get('rejection_reason')=='Duplicate configuration' for e in entries)
    row['invalid_configs']=sum(e.get('status')=='rejected' and e.get('rejection_reason')!='Duplicate configuration' for e in entries)
    write_json_atomic(path/'summary.json',row)
    if row['status']=='Global USD reservation limit':raise ProposerFatalError('Study USD limit reached; do not publish policy')
    return row


def gate(tasks,config):
    rows=[]
    for task in tasks:
        if task['partition']!='gate':continue
        row=run_task(task,config,max(config['candidate_caps_usd']))
        ref=json.loads((OUT/task['reference_file']).read_text())
        rows.append({'session':row['session'],'completed':row['status']=='completed',
            'ml_fraction':row['successful_ml']/task['case']['slots'],
            'invalid_duplicate_fraction':(row['invalid_outputs']+row['duplicates']+row['invalid_configs'])/max(1,row['api_calls']),
            'reference_match':row['best_cv']>=ref['reference_cv']-config['quality_gate']['reference_tolerance'],
            'gain':row['gain'],'cost_usd':row['cost_usd']})
    g=config['quality_gate']
    passed=(all(r['completed'] and r['ml_fraction']>=g['min_ml_success_fraction'] and r['invalid_duplicate_fraction']<=g['max_invalid_duplicate_fraction'] for r in rows)
            and sum(r['reference_match'] for r in rows)>=g['min_reference_matches']
            and sum(r['gain']>=g['min_gain'] for r in rows)>=g['min_improved_cases'])
    write_json_atomic(OUT/'quality_gate.json',{'passed':passed,'rows':rows,'qualitative_rubric_scored':False})
    return passed


def train(tasks,config):
    for task in tasks:
        if task['partition']=='train':run_task(task,config,max(config['candidate_caps_usd']))
    records=cal.read_rows(OUT/'ledger.jsonl');evidence=[]
    for task in tasks:
        if task['partition']!='train':continue
        path=session_path(task,config);row=json.loads((path/'summary.json').read_text())
        ref=json.loads((OUT/task['reference_file']).read_text())
        for cap in config['candidate_caps_usd']:
            replay=replay_cap(cal.read_rows(path/'results.jsonl'),cal.read_rows(path/'decisions.jsonl'),[r for r in records if r['session']==row['session']],cap)
            usable=replay is not None
            evidence.append({'group':task['group'],'session':row['session'],'cap_usd':cap,'usable':usable,
                             'reference_cv':ref['reference_cv'],'target_cv':task['request'].get('target_cv'),
                             'quality_met':usable and replay['successful_ml']>=2 and meets_quality(replay['best_cv'],task['request'],ref['reference_cv'],config['maximize_reference_tolerance']),
                             'replay':replay})
    groups={group:select_cap([r for r in evidence if r['group']==group],config['candidate_caps_usd'],config['required_group_success_rate']) for group in sorted({t['group'] for t in tasks if t['partition']=='train'})}
    proposal={'status':'selected_on_training_only','classifier_version':VERSION,'model':config['model']['id'],'groups':groups,'evidence':evidence}
    write_json_atomic(OUT/'selected_caps.json',proposal)
    quality_rows=[r for r in evidence if r['group'].startswith('maximize__') and r['cap_usd']==max(config['candidate_caps_usd'])]
    quality_rate=sum(r['quality_met'] for r in quality_rows)/len(quality_rows)
    write_json_atomic(OUT/'training_quality_gate.json',{'passed':quality_rate>=config['required_group_success_rate'],
        'reference_match_rate':quality_rate,'n':len(quality_rows),'rule':'At least 80% maximize requests within 0.01 of fixed eight-model reference at the largest cap'})
    return proposal


def validate(tasks,config,proposal):
    outcomes=[]
    for task in tasks:
        if task['partition']!='validation':continue
        cap=proposal['groups'][task['group']]
        if cap is None:
            outcomes.append({'group':task['group'],'task':task['case']['id'],'status':'no_training_cap','quality_met':False});continue
        row=run_task(task,config,cap)
        ref=json.loads((OUT/task['reference_file']).read_text())
        outcomes.append({'group':task['group'],'task':task['case']['id'],'seed':task['seed'],'cap_usd':cap,
                         'status':row['status'],'cost_usd':row['cost_usd'],'best_cv':row['best_cv'],
                         'quality_met':row['successful_ml']>=2 and meets_quality(row['best_cv'],task['request'],ref['reference_cv'],config['maximize_reference_tolerance'])})
    groups={}
    for group,cap in proposal['groups'].items():
        rows=[r for r in outcomes if r['group']==group];rate=sum(r['quality_met'] for r in rows)/len(rows)
        groups[group]={'candidate_cap_usd':cap,'validation_n':len(rows),'success_rate':rate,
                       'validated_cap_usd':cap if cap is not None and rate>=config['required_group_success_rate'] else None}
    write_json_atomic(OUT/'validated_policy.json',{'status':'pilot_scope_only','groups':groups,'outcomes':outcomes,
                                                  'note':'No cap for failed groups; no automatic escalation or main benchmark. Small synthetic validation sample.'})


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--stage',choices=['prepare','gate','train','validate','all'],required=True);args=parser.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    config=json.loads((ROOT/'configs/request_policy_study_v2.json').read_text())
    contract={'config':config,'sources':sources(),'classifier_version':VERSION}
    with ExitStack() as stack:
        prior=ROOT/config['prior_study']
        prior_lock=stack.enter_context((prior/'.lock').open('a'))
        fcntl.flock(prior_lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if hashlib.sha256((prior/'ledger.jsonl').read_bytes()).hexdigest()!=config['prior_ledger_sha256']:
            raise ValueError('Prior ledger changed; reconcile the shared 5 USD budget')
        assert config['total_cap_usd']+config['prior_study_conservative_usd']<=5.+1e-12
        lock=stack.enter_context((OUT/'.lock').open('a'))
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if (OUT/'contract.json').exists():
            if json.loads((OUT/'contract.json').read_text())!=contract:raise ValueError('Frozen study changed; create a new version')
        else:write_json_atomic(OUT/'contract.json',contract)
        install();cal.dataset=generated;cal.costs=bounded_costs
        if args.stage=='prepare':prepare(config);return
        tasks=json.loads((OUT/'tasks.json').read_text())
        if args.stage in ('gate','all'):
            if not gate(tasks,config):print('QUALITY_GATE_FAILED: review model/context before calibration',flush=True);return
            if args.stage=='gate':return
        if not json.loads((OUT/'quality_gate.json').read_text())['passed']:raise ValueError('Quality gate did not pass')
        if args.stage in ('train','all'):proposal=train(tasks,config)
        else:proposal=json.loads((OUT/'selected_caps.json').read_text())
        if args.stage in ('validate','all'):
            if not json.loads((OUT/'training_quality_gate.json').read_text())['passed']:
                print('TRAINING_QUALITY_FAILED: review model/context; do not validate or publish caps',flush=True);return
            validate(tasks,config,proposal)

if __name__=='__main__':main()
