"""Matched action-selection probe with two repetitions, shared per-case caps."""
import argparse,fcntl,json,sys,hashlib,statistics
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.planning_v9 import decision as policy
from scripts.grounded_suite import read,sha,validate_result_context
from scripts.matched_v1.data import bundle
from scripts.quality_study_v1.repeated import aggregate
from scripts.planning_v6.decision import key
from scripts.selection_v2.client import RequestBudgetClient
from scripts.run_budget_calibration import read_rows
from scripts.grounded_runtime.budget import spend
from src.storage import write_json_atomic
from src.schemas import ExperimentResult
from src.llm.integrity import decode_config
from src.registry import get_registry
from src.validator import validate_config
from src.llm.client import LLMOutputError
from src.proposer import ProposerBudgetExhausted
from src.runner import run_experiment

BASE=ROOT/'artifacts/feedback_v9_probe'
PARENT=ROOT/'artifacts/feedback_v8_probe'
ARMS=('with_feedback','without_feedback')


def history(t):return [ExperimentResult.from_dict(r) for r in read(ROOT/t['source'])['results'][:t['prefix']]]


def freeze():
    parent=read(PARENT/'contract.json');tasks=[];contexts=[]
    for i,t in enumerate(x for x in parent['tasks'] if x['arm']=='v8_feedback'):
        case=next(c for c in parent['cases'] if c['case_id']==t['case_id']);b=bundle(case['data_id'],case['seed'])
        assert b['data']==case['data'] and b['split']==case['split']
        h=history(t);actions=policy.pool(h,b['metadata'])
        contexts.append({'id':f"{t['case_id']}/prefix_{t['prefix']}",'actions':actions})
        for repeat in (1,2):
            order=ARMS if (i+repeat)%2 else tuple(reversed(ARMS))
            for arm in order:tasks.append({**t,'id':f"{t['case_id']}/prefix_{t['prefix']}/{arm}/repeat_{repeat}",'arm':arm,'repeat':repeat})
    sources={**parent['source_sha256'],**{str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'scripts/action_changes_v1.py',ROOT/'scripts/action_changes_v2.py',ROOT/'scripts/planning_v9/__init__.py',ROOT/'scripts/planning_v9/decision.py']}}
    c={'version':'metric-independent-actions-v9-probe-v1','cases':parent['cases'],'tasks':tasks,'contexts':contexts,
       'case_caps':parent['case_caps'],'stage_cap_usd':parent['stage_cap_usd'],'model':parent['model'],'profile':parent['profile'],
       'max_output_tokens':4000,'max_attempts':2,'max_stage_api_attempts':48,'source_sha256':sources,'input_sha256':parent['input_sha256'],
       'scope':'fixed-history development diagnostic, two repetitions per arm/context; not full-trajectory or independent generalization evaluation',
       'gate':'feedback must have positive mean retained incumbent gain and exceed blind, with no fewer accepted decisions, before expanding to a full search study',
       'test_access':False,'pool_policy':'all parents in configuration history; no metrics, statuses, incumbent ranking, witness scores or outcome-based pruning',
       'budget_scope':'both arms, both repeats and both prefixes share one established case cap per dataset',
       'selection':'use all six parent contexts including the two with no known improving action; do not cherry-pick only positive witnesses'}
    path=BASE/'contract.json'
    if path.exists():
        if read(path)!=c:raise ValueError('Frozen v9 probe changed')
    else:
        BASE.mkdir(parents=True,exist_ok=True);write_json_atomic(path,c)
        for name in sources:
            dst=BASE/'source_archive'/name;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes((ROOT/name).read_bytes())
    return c


def calls(c):
    config={'prior_ledgers':[],'stage_cap_usd':c['stage_cap_usd'],'shared_cap_usd':c['stage_cap_usd'],
            'max_stage_api_attempts':c['max_stage_api_attempts'],'model':c['model'],'max_output_tokens':4000,'api_timeout_seconds':180}
    for t in c['tasks']:
        path=BASE/'tasks'/t['id']/'decision.json';path.parent.mkdir(parents=True,exist_ok=True)
        state=read(path) if path.exists() else {'task':t,'status':'pending','attempts':[]}
        if state['status'] in ('accepted','rejected','budget_exhausted'):continue
        case=next(x for x in c['cases'] if x['case_id']==t['case_id']);b=bundle(case['data_id'],case['seed']);h=history(t)
        client=RequestBudgetClient(ROOT,config,BASE/'ledger.jsonl',t['case_id'],profile=c['profile'],case_cap=c['case_caps'][t['case_id']])
        while len(state['attempts'])<c['max_attempts'] or (state['attempts'] and state['attempts'][-1]['status']=='response'):
            last=state['attempts'][-1] if state['attempts'] else None
            if last and last['status']=='requesting':raise RuntimeError('Unresolved request; retain reservation, no automatic retry')
            if last and last['status']=='response':event=last
            else:
                m,s,ctx=policy.build_request(h,b['metadata'],feedback=t['arm']=='with_feedback',validation_errors=[a['error'] for a in state['attempts'] if 'error' in a])
                event={'messages':m,'schema':s,'context':ctx,'status':'requesting'};state['attempts'].append(event);write_json_atomic(path,state)
                try:r=client.chat(m,response_schema=s)
                except ProposerBudgetExhausted:
                    event['status']='budget_exhausted';state['status']='budget_exhausted';write_json_atomic(path,state);break
                except LLMOutputError:
                    event.update(status='rejected',error='Incomplete or refused output');write_json_atomic(path,state);continue
                event.update(status='response',raw_response=r.text,response_id=r.response_id);write_json_atomic(path,state)
            try:
                cfg,d,a=policy.validate_response(event['raw_response'],event['schema'],event['context'],h,dataset=f"openml_{case['data_id']}",seed=case['seed'],experiment_id='chosen_action')
                v=validate_config(cfg,get_registry(),min(len(tr) for tr,_ in b['folds']))
                if not v.is_valid:raise ValueError('; '.join(v.errors))
            except (ValueError,KeyError,TypeError) as e:
                event.update(status='rejected',error=str(e));write_json_atomic(path,state);continue
            event['status']='accepted';state.update(status='accepted',config=cfg.to_dict(),decision=d,audit=a);write_json_atomic(path,state);break
        if state['status']=='pending':state['status']='rejected';write_json_atomic(path,state)
        print(t['id'],state['status'],len(state['attempts']),flush=True)


def measure(t,c,b):
    dest=BASE/'tasks'/t['id'];d=read(dest/'decision.json')
    if d['status']!='accepted' or (dest/'result.json').exists():return
    case=next(x for x in c['cases'] if x['case_id']==t['case_id']);cfg=decode_config(d['config'],get_registry())
    digest=hashlib.sha256(key(cfg,b['metadata']).encode()).hexdigest();parts=[]
    roots=[ROOT/'artifacts/quality_study_v1/cache',ROOT/'artifacts/action_neighborhood_v1/measurements',PARENT/'measurements']
    for tag,folds in {'primary':case['split']['cv_folds'],**case['confirmation_folds']}.items():
        path=BASE/'measurements'/case['case_id']/f'{digest}_{tag}.json';path.parent.mkdir(parents=True,exist_ok=True)
        with path.with_suffix('.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            if not path.exists():
                origin=next((r/case['case_id']/path.name for r in roots if (r/case['case_id']/path.name).exists()),None)
                if origin:raw=read(origin);provenance={'reused_from':str(origin.relative_to(ROOT)),'sha256':sha(origin)}
                else:
                    marker=path.with_suffix('.started')
                    if marker.exists():raise RuntimeError('Interrupted CPU fit; inspect before retry')
                    marker.write_text('started')
                    raw=run_experiment(cfg,b['X'],b['y'],[(np.array(tr),np.array(va)) for tr,va in folds],list(b['X'].columns),[],timeout=120).to_dict();provenance={'new_cpu_fit':True}
                if raw['status']=='success':validate_result_context(raw,case['data_id'],case['seed'],{'cv_folds':folds})
                assert key(ExperimentResult.from_dict(raw).config,b['metadata'])==key(cfg,b['metadata'])
                write_json_atomic(path,raw);write_json_atomic(path.with_suffix('.provenance.json'),provenance)
            raw=read(path)
        parts.append(ExperimentResult.from_dict(raw))
    result=aggregate(cfg,parts,0);write_json_atomic(dest/'result.json',result.to_dict())
    print('ML',t['id'],result.status,result.mean_cv_macro_f1,flush=True)


def report(c):
    rows=[];summary={}
    for t in c['tasks']:
        dest=BASE/'tasks'/t['id'];d=read(dest/'decision.json');h=history(t);inc=max(r.mean_cv_macro_f1 for r in h if r.status=='success')
        r=read(dest/'result.json') if (dest/'result.json').exists() else None
        score=r['mean_cv_macro_f1'] if r and r['status']=='success' else None
        rows.append({**t,'status':d['status'],'first_response_valid':d['attempts'][0]['status']=='accepted','attempts':len(d['attempts']),
                     'incumbent_cv':inc,'proposal_cv':score,'retained_gain':max(0,score-inc) if score is not None else 0,
                     'action_id':d.get('decision',{}).get('action_id'),'decision_sha256':sha(dest/'decision.json'),
                     'result_sha256':sha(dest/'result.json') if r else None})
    for arm in ARMS:
        group=[r for r in rows if r['arm']==arm];scores=[r['proposal_cv'] for r in group if r['proposal_cv'] is not None]
        summary[arm]={'decisions':len(group),'accepted':sum(r['status']=='accepted' for r in group),'first_response_valid':sum(r['first_response_valid'] for r in group),
                      'successful_ml':len(scores),'improved_incumbent':sum(r['retained_gain']>1e-12 for r in group),
                      'mean_retained_gain':statistics.mean(r['retained_gain'] for r in group),
                      'mean_proposal_cv_successful_only':statistics.mean(scores) if scores else None}
    led=read_rows(BASE/'ledger.jsonl');assert all(r['status']=='response' and not r.get('budget_anomaly') for r in led)
    assert float(spend(led))<=c['stage_cap_usd']+1e-12
    costs={}
    for case,cap in c['case_caps'].items():
        rr=[r for r in led if r['session']==case];costs[case]={'usage_usd':float(spend(rr,False)),'budget_usd':float(spend(rr)),'cap_usd':cap}
        assert costs[case]['budget_usd']<=cap+1e-12
    f,n=[summary[a] for a in ARMS]
    out={'scope':c['scope'],'summary':summary,'tasks':rows,'costs':costs,'responses':len(led),
         'usage_usd':float(spend(led,False)),'budget_usd':float(spend(led)),
         'expand_gate_passed':f['mean_retained_gain']>n['mean_retained_gain'] and f['mean_retained_gain']>0 and f['accepted']>=n['accepted'],
         'contract_sha256':sha(BASE/'contract.json'),'ledger_sha256':sha(BASE/'ledger.jsonl')}
    write_json_atomic(BASE/'results.json',out);print(json.dumps(summary),out['usage_usd'],'gate',out['expand_gate_passed'],flush=True)


def main():
    p=argparse.ArgumentParser();p.add_argument('--live',action='store_true');p.add_argument('--measure',action='store_true');p.add_argument('--report',action='store_true');a=p.parse_args();c=freeze()
    with (BASE/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if a.live:calls(c)
        if a.measure:
            bundles={x['case_id']:bundle(x['data_id'],x['seed']) for x in c['cases']}
            with ThreadPoolExecutor(max_workers=3) as pool:
                futures=[pool.submit(measure,t,c,bundles[t['case_id']]) for t in c['tasks']]
                for f in futures:f.result()
        if a.report:report(c)
    if not any((a.live,a.measure,a.report)):print('Frozen',len(c['tasks']),'decisions; total cap',c['stage_cap_usd'],'pool sizes',[len(x['actions']) for x in c['contexts']])


if __name__=='__main__':main()
