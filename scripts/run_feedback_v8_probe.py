"""Frozen fixed-history diagnostic: 6 contexts x 3 treatments, not a full search benchmark."""
import argparse
import fcntl
import json
import sys
import hashlib
import statistics
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.grounded_suite import read,sha,validate_result_context
from scripts.matched_v1.data import bundle
from scripts.planning_v7 import decision as v7
from scripts.planning_v8 import decision as v8
from scripts.planning_v6.decision import key
from scripts.quality_study_v1.repeated import aggregate
from scripts.selection_v2.client import RequestBudgetClient
from scripts.run_budget_calibration import read_rows
from scripts.grounded_runtime.budget import spend
from src.schemas import ExperimentResult
from src.storage import write_json_atomic
from src.llm.client import LLMOutputError
from src.proposer import ProposerBudgetExhausted
from src.runner import run_experiment
from src.registry import get_registry
from src.validator import validate_config
from src.llm.integrity import decode_config
import numpy as np

BASE=ROOT/'artifacts/feedback_v8_probe'
OLD=ROOT/'artifacts/quality_study_v1'
ARMS=('v7_feedback','v8_feedback','v8_blind')


def freeze():
    parent=read(OLD/'contract.json')
    cases=[c for c in parent['cases'] if c['seed']==42]
    tasks=[];input_hashes={}; caps={}
    for ci,case in enumerate(cases):
        sid=f"{case['case_id']}/with_feedback/repeat_1"
        source=OLD/'sessions'/sid/'state.json'
        input_hashes[str(source.relative_to(ROOT))]=sha(source)
        caps[case['case_id']]=next(s['cap_usd'] for s in parent['sessions'] if s['id']==sid)
        for pi,prefix in enumerate((9,19)):
            # Rotate order; all arms see exactly the same tried configurations.
            order=ARMS[(ci+pi)%3:]+ARMS[:(ci+pi)%3]
            for arm in order:
                tasks.append({'id':f"{case['case_id']}/prefix_{prefix}/{arm}",
                              'case_id':case['case_id'],'prefix':prefix,'arm':arm,
                              'source':str(source.relative_to(ROOT))})
    sources={**parent['sources'],**{str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'scripts/planning_v8/__init__.py',ROOT/'scripts/planning_v8/decision.py']}}
    contract={'version':'fixed-context-v8-probe-v1','cases':cases,'tasks':tasks,'case_caps':caps,
              'max_attempts_per_task':2,'max_output_tokens':4000,'model':parent['model'],'profile':parent['profile'],
              'scope':'development regression contexts already inspected; one next decision per arm, no claim about full-session quality',
              'previous_plans':[],'selection':'all six fixed positions; no rejection of unfavorable cases',
              'metrics':['first_response_valid','accepted_within_two_attempts','proposal_cv','retained_incumbent_gain'],
              'gate':'Do not expand to a full matrix unless v8 feedback has positive mean retained gain and exceeds both controls, with no worse acceptance count. This is a pilot gate, not significance.',
              'budget_scope':'all arms and both prefixes share one original case cap per dataset; no transfer across cases',
              'stage_cap_usd':round(sum(caps.values()),8),'test_access':False,'source_sha256':sources,'input_sha256':input_hashes}
    path=BASE/'contract.json'
    if path.exists():
        if read(path)!=contract:raise ValueError('Frozen probe changed')
    else:
        BASE.mkdir(parents=True,exist_ok=True);write_json_atomic(path,contract)
        for name in sources:
            dst=BASE/'source_archive'/name;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes((ROOT/name).read_bytes())
    return contract


def inputs(task):
    state=read(ROOT/task['source'])
    return [ExperimentResult.from_dict(r) for r in state['results'][:task['prefix']]]


def calls(c):
    cfg={'prior_ledgers':[],'stage_cap_usd':c['stage_cap_usd'],'shared_cap_usd':c['stage_cap_usd'],
         'max_stage_api_attempts':36,'model':c['model'],'max_output_tokens':c['max_output_tokens'],'api_timeout_seconds':180}
    bundles={}
    for task in c['tasks']:
        dest=BASE/'tasks'/task['id'];dest.mkdir(parents=True,exist_ok=True);path=dest/'decision.json'
        state=read(path) if path.exists() else {'task':task,'attempts':[],'status':'pending'}
        if state['status'] in ('accepted','rejected','budget_exhausted'):continue
        case=next(x for x in c['cases'] if x['case_id']==task['case_id'])
        if case['case_id'] not in bundles:
            b=bundle(case['data_id'],case['seed'])
            if b['data']!=case['data'] or b['split']!=case['split']:raise ValueError('Data identity changed')
            bundles[case['case_id']]=b
        b=bundles[case['case_id']];history=inputs(task)
        module=v7 if task['arm']=='v7_feedback' else v8
        feedback=task['arm']!='v8_blind'
        client=RequestBudgetClient(ROOT,cfg,BASE/'ledger.jsonl',task['case_id'],profile=c['profile'],case_cap=c['case_caps'][task['case_id']])
        while len(state['attempts'])<c['max_attempts_per_task'] or (state['attempts'] and state['attempts'][-1]['status']=='response'):
            previous=state['attempts'][-1] if state['attempts'] else None
            if previous and previous['status']=='requesting':raise RuntimeError('Unresolved request; retain reservation, do not call again')
            if previous and previous['status']=='response':event=previous
            else:
                messages,schema,ctx=module.build_request(history,b['metadata'],feedback=feedback,previous_plans=[],
                        validation_errors=[a['error'] for a in state['attempts'] if 'error' in a])
                event={'status':'requesting','messages':messages,'schema':schema,'context':ctx}
                state['attempts'].append(event);write_json_atomic(path,state)
                try:r=client.chat(messages,response_schema=schema)
                except ProposerBudgetExhausted:
                    event['status']='budget_exhausted';state['status']='budget_exhausted';write_json_atomic(path,state);break
                except LLMOutputError:
                    event.update(status='rejected',error='Incomplete or refused output');write_json_atomic(path,state);continue
                event.update(status='response',raw_response=r.text,response_id=r.response_id);write_json_atomic(path,state)
            try:
                config,decision,audit=module.validate_response(event['raw_response'],event['schema'],event['context'],history,
                         dataset=f"openml_{case['data_id']}",seed=case['seed'],experiment_id=f"probe_{task['prefix']}_{task['arm']}")
                verdict=validate_config(config,get_registry(),min(len(tr) for tr,_ in b['folds']))
                if not verdict.is_valid:raise ValueError('; '.join(verdict.errors))
            except (ValueError,KeyError,TypeError) as exc:
                event.update(status='rejected',error=str(exc));write_json_atomic(path,state);continue
            event['status']='accepted';state.update(status='accepted',config=config.to_dict(),decision=decision,audit=audit)
            write_json_atomic(path,state);break
        if state['status']=='pending':state['status']='rejected';write_json_atomic(path,state)
        print(task['id'],state['status'],len(state['attempts']),flush=True)


def measure_task(task,c,b):
    dest=BASE/'tasks'/task['id'];state=read(dest/'decision.json')
    if state['status']!='accepted':return
    if (dest/'result.json').exists():return
    case=next(x for x in c['cases'] if x['case_id']==task['case_id'])
    cfg=decode_config(state['config'],get_registry())
    digest=hashlib.sha256(key(cfg,b['metadata']).encode()).hexdigest();parts=[]
    for tag,folds in {'primary':case['split']['cv_folds'],**case['confirmation_folds']}.items():
        old=OLD/'cache'/case['case_id']/f'{digest}_{tag}.json'
        path=BASE/'measurements'/case['case_id']/f'{digest}_{tag}.json';path.parent.mkdir(parents=True,exist_ok=True)
        with path.with_suffix('.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            if not path.exists():
                if old.exists():raw=read(old);provenance={'reused_from':str(old.relative_to(ROOT)),'sha256':sha(old)}
                else:
                    marker=path.with_suffix('.started')
                    if marker.exists():raise RuntimeError('Interrupted CPU measurement; inspect before retry')
                    marker.write_text('started')
                    raw=run_experiment(cfg,b['X'],b['y'],[(np.array(tr),np.array(va)) for tr,va in folds],list(b['X'].columns),[],timeout=120).to_dict()
                    provenance={'new_cpu_fit':True}
                if raw['status']=='success':validate_result_context(raw,case['data_id'],case['seed'],{'cv_folds':folds})
                if key(ExperimentResult.from_dict(raw).config,b['metadata'])!=key(cfg,b['metadata']):raise ValueError('Cache config mismatch')
                write_json_atomic(path,raw);write_json_atomic(path.with_suffix('.provenance.json'),provenance)
            raw=read(path)
        parts.append(ExperimentResult.from_dict(raw))
    result=aggregate(cfg,parts,0);write_json_atomic(dest/'result.json',result.to_dict())
    print('ML',task['id'],result.status,result.mean_cv_macro_f1,flush=True)


def report(c):
    rows=[]
    for task in c['tasks']:
        dest=BASE/'tasks'/task['id'];state=read(dest/'decision.json');h=inputs(task)
        incumbent=max(r.mean_cv_macro_f1 for r in h if r.status=='success')
        result=read(dest/'result.json') if (dest/'result.json').exists() else None
        score=result['mean_cv_macro_f1'] if result and result['status']=='success' else None
        rows.append({**task,'status':state['status'],'first_response_valid':state['attempts'][0]['status']=='accepted',
                     'attempts':len(state['attempts']),'incumbent':incumbent,'proposal_cv':score,
                     'retained_incumbent_gain':max(0,score-incumbent) if score is not None else 0.,
                     'decision_sha256':sha(dest/'decision.json'),
                     'result_sha256':sha(dest/'result.json') if result else None})
    summary={}
    for arm in ARMS:
        ar=[r for r in rows if r['arm']==arm];scores=[r['proposal_cv'] for r in ar if r['proposal_cv'] is not None]
        summary[arm]={'tasks':len(ar),'first_response_valid':sum(r['first_response_valid'] for r in ar),
                      'accepted':sum(r['status']=='accepted' for r in ar),'successful_ml':len(scores),
                      'improved_incumbent':sum(r['retained_incumbent_gain']>0 for r in ar),
                      'mean_retained_gain':statistics.mean(r['retained_incumbent_gain'] for r in ar),
                      'mean_proposal_cv_successful_only':statistics.mean(scores) if scores else None}
    led=read_rows(BASE/'ledger.jsonl')
    for case_id,cap in c['case_caps'].items():
        assert float(spend([r for r in led if r['session']==case_id]))<=cap+1e-12
    assert not any(r['status']!='response' or r.get('budget_anomaly') for r in led)
    target=summary['v8_feedback'];controls=[summary[a] for a in ('v7_feedback','v8_blind')]
    gate=target['mean_retained_gain']>0 and all(target['mean_retained_gain']>r['mean_retained_gain'] and target['accepted']>=r['accepted'] for r in controls)
    out={'scope':c['scope'],'summary':summary,'tasks':rows,'expand_gate_passed':gate,
         'usage_usd':float(spend(led,False)),'budget_usd':float(spend(led)), 'responses':len(led),
         'contract_sha256':sha(BASE/'contract.json'),'ledger_sha256':sha(BASE/'ledger.jsonl')}
    write_json_atomic(BASE/'results.json',out);print(json.dumps(out['summary']), 'gate',gate,'usage',out['usage_usd'],flush=True)


def main():
    p=argparse.ArgumentParser();p.add_argument('--live',action='store_true');p.add_argument('--measure',action='store_true');p.add_argument('--report',action='store_true');args=p.parse_args()
    c=freeze()
    with (BASE/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if args.live:calls(c)
        if args.measure:
            bundles={x['case_id']:bundle(x['data_id'],x['seed']) for x in c['cases']}
            with ThreadPoolExecutor(max_workers=3) as pool:
                futures=[pool.submit(measure_task,t,c,bundles[t['case_id']]) for t in c['tasks']]
                for f in futures:f.result()
        if args.report:report(c)
    if not any((args.live,args.measure,args.report)):print('Frozen',len(c['tasks']),'tasks; total shared caps',c['stage_cap_usd'])


if __name__=='__main__':main()
