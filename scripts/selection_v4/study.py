"""Frozen development comparison: reuse reference traces, collect challengers.

No test access. Objectives stay in the external controller, not the LLM context.
Each objective stops permanently at its first unaffordable call or target hit.
"""
import argparse
from collections import defaultdict
from dataclasses import replace
import fcntl
from importlib.metadata import version
import json
from pathlib import Path
import hashlib
import numpy as np
from scripts.budget_repair_v4 import study as prior, completion, analysis as prior_analysis
from scripts.grounded_suite import read, sha, require, validate_result_context
from scripts.attainable_target_gate import verify_hashes
from scripts.run_budget_calibration import read_rows
from scripts.selection_v2.client import RequestBudgetClient
from scripts.selection_v2.guard import quote
from scripts.grounded_runtime.budget import spend
from scripts.verify_published_targets import split_fingerprint
from scripts.prepare_budget_witness_v3 import signature
from scripts.quality_study_v1.repeated import aggregate
from src.schemas import ExperimentResult
from src.runner import run_experiment
from src.storage import write_json_atomic
from src.proposer import ProposerBudgetExhausted

ROOT = prior.ROOT
BASE = ROOT/'artifacts/model_selection_v4'


def objectives(case, policy):
    return [dict(id=f"{case['id']}:target:{i}", group=t['group'], target=t['target'],
                 cap_usd=policy['groups'][t['group']]['cap_usd']) for i,t in enumerate(case['targets'])] + [
        dict(id=case['id']+':maximize', group='maximize__'+case['profile'], target=None,
             cap_usd=policy['groups']['maximize__'+case['profile']]['cap_usd'])]


def prefix(points, baseline, obj):
    out={'calls':0,'accepted':0,'best_cv':baseline,'budget_usd':0.,'usage_usd':0.,'closed':False,'reason':None}
    for p in points:
        if obj['target'] is not None and out['best_cv']>=obj['target']:
            out.update(closed=True,reason='target_met');break
        if p['admission_cap_usd']>obj['cap_usd']+1e-12:
            out.update(closed=True,reason='budget');break
        out.update(calls=p['calls'],accepted=p['accepted'],best_cv=p['best_cv'],
                   budget_usd=p['upper_usd'],usage_usd=p['known_usd'])
    if obj['target'] is not None and out['best_cv']>=obj['target']:
        out.update(closed=True,reason='target_met')
    out['hit']=obj['target'] is not None and out['best_cv']>=obj['target']
    out['gain']=max(0.,min(1.,(out['best_cv']-baseline)/(1-baseline)))
    return out


def points_from(state, ledger):
    """Ledger order includes every charged rejection; unknown calls hold money."""
    events=[e for e in state['events'] if e['status']!='budget_exhausted']
    require(len(events)>=len(ledger),'Missing event')
    results={r['experiment_id']:r for r in state['results'][1:]}
    best=state['results'][0]['mean_cv_macro_f1'];upper=known=floor=0.;accepted=0;out=[]
    for i,row in enumerate(ledger):
        e=events[i];floor=max(floor,upper+row['reserved_usd'])
        if row['status']=='unknown':
            require(e['status']=='requesting','Unknown request event mismatch')
            upper+=row['reserved_usd']
        else:
            require(row['status']=='response' and not row.get('budget_anomaly'),'API anomaly')
            upper+=row['upper_cost_usd'];known+=row['cost_usd']
            if e['status']=='executed':
                require(e['response_id']==row['response_id'],'Response mismatch')
                r=results[e['experiment_id']];accepted+=1
                if r['status']=='success':best=max(best,r['mean_cv_macro_f1'])
            else:require(e['status']=='rejected','Incomplete execution')
        floor=max(floor,upper)
        out.append(dict(calls=i+1,accepted=accepted,best_cv=best,upper_usd=upper,known_usd=known,admission_cap_usd=floor))
    return out


def prepare():
    require(not (BASE/'contract.json').exists(),'Already frozen')
    inventory=read(ROOT/'artifacts/model_selection_reuse_v4/reference_inventory.json')
    verify_hashes(ROOT,inventory['source_sha256'])
    old=read(prior.BASE/'contract.json');amend=read(completion.BASE/'amendment.json')
    policy=read(ROOT/'configs/grounded_cost_policy_v4.json')
    verify_hashes(ROOT,policy['source_sha256'])
    plan=read(ROOT/'configs/model_selection_v1.json')
    profiles=read(ROOT/'artifacts/week7/model_selection_v2/profiles.json')
    models={'reference':old['model'],**plan['models']}
    profiles['reference']=old['input_profile']
    cases=[];sources={}
    for r in inventory['cases']:
        folder=completion.effective_folder(r,amend)
        st=read(folder/'state.json');receipt=read(folder/'complete.json')
        require(receipt['state_sha256']==sha(folder/'state.json'),'Reference changed')
        require(st['status']=='completed' and len(st['results'])==24,'Reference incomplete')
        ledger=read_rows(folder/'ledger.jsonl');prior_analysis.trajectory(st,ledger,old)
        case={**r,'objectives':objectives(r,policy),'reference_folder':str(folder.relative_to(ROOT))}
        case['collection_cap_usd']=max(o['cap_usd'] for o in case['objectives'])
        cases.append(case)
        for p in (folder/'state.json',folder/'ledger.jsonl',folder/'complete.json',ROOT/r['baseline_file']):sources[str(p.relative_to(ROOT))]=sha(p)
    # Entire approved inventory, not a subset chosen after looking at outcomes.
    require(len(cases)==24 and len({r['data_id'] for r in cases})==8,'Unexpected inventory')
    for name in ('configs/grounded_cost_policy_v4.json','configs/experiment_space.json','uv.lock',
                 'artifacts/model_selection_reuse_v4/reference_inventory.json','artifacts/week7/model_selection_v2/profiles.json',
                 'artifacts/budget_repair_v4/study/contract.json'):
        sources[name]=sha(ROOT/name)
    # Pin all existing runtime Python dependencies, including transitive policies.
    for parent in ('src','scripts'):
        for p in (ROOT/parent).rglob('*.py'):sources[str(p.relative_to(ROOT))]=sha(p)
    ceiling=round(2*sum(r['collection_cap_usd'] for r in cases),9)
    c={'date':'2026-11-28','version':'llm-selection-v4','cases':cases,'models':models,'profiles':profiles,
       'policy':policy['groups'],'versions':old['versions'],'max_slots':24,'max_requests':46,
       'normal_output_tokens':4000,'repair_output_tokens':2000,'api_timeout_seconds':300,
       'new_sessions':48,'reference_sessions_reused':24,'new_api_ceiling_usd':ceiling,
       'authorization':'User approved supplement two challengers within frozen per-case caps; separate from completed cap-fit study',
       'scores':{'T':50,'G':30,'V':20,'T_mean':'equal 4 target groups, then dataset, seed, eligible targets',
                 'G_mean':'equal 2 maximize profiles, then dataset, seed; (best-LR)/(1-LR)',
                 'V_ratio':'unique executed proposals / unique API attempts admitted by at least one objective; unknown counts as unsuccessful'},
       'selection':'highest unrounded T+G+V; exact ties retained, no cost tie breaker',
       'scope':'development screening; caps fitted with reference on these data, not independent generalization test',
       'test_access':False,'target_semantics':'evaluator-only first-hit stopping; no target/cap in prompt',
       'price_sources':{m:'https://developers.openai.com/api/docs/models/'+v['id'].rsplit('-',3)[0] for m,v in models.items()},
       'pricing_checked_date':'2026-11-28','price_scope':'official standard token rates, estimated usage dollars; not a provider invoice',
       'files':sources}
    write_json_atomic(BASE/'contract.json',c)
    print(json.dumps({'cases':len(cases),'new_sessions':48,'ceiling_usd':ceiling,'reused_sessions':24}))


def contract():
    c=read(BASE/'contract.json');verify_hashes(ROOT,c['files'])
    require(c['versions']=={p:version(p) for p in c['versions']},'Library versions changed')
    return c


class GoalClient(RequestBudgetClient):
    def __init__(self,*args,case,**kwargs):
        self.case=case
        super().__init__(*args,**kwargs)

    def chat(self,messages,temperature=None,response_schema=None):
        state=read(self.ledger.parent/'state.json');ledger=read_rows(self.ledger)
        points=points_from(state,ledger)
        q=quote(messages,response_schema,self.config,self.profile)
        used=float(spend(ledger))
        active=[o for o in self.case['objectives'] if not prefix(points,self.case['baseline_score'],o)['closed']
                and used+q['reserved_usd']<=o['cap_usd']+1e-12]
        if not active:raise ProposerBudgetExhausted('All objectives hit target or exhausted their own caps')
        return super().chat(messages,temperature,response_schema)


class Executor:
    def __init__(self,case,b):self.case,self.b=case,b
    def __call__(self,cfg,*args,**kwargs):
        digest=hashlib.sha256(signature(cfg).encode()).hexdigest();parts=[]
        for tag,folds in self.b['foldsets'].items():
            path=BASE/'cache'/self.case['id']/f'{digest}_{tag}.json';path.parent.mkdir(parents=True,exist_ok=True)
            with path.with_suffix('.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX)
                if not path.exists():
                    cached=prior.BASE/'cache'/self.case['id']/path.name
                    if cached.exists():
                        raw=read(cached)
                        require(read(cached.with_suffix('.receipt.json'))=={'sha256':sha(cached),'folds':split_fingerprint(folds)},'Old ML receipt changed')
                        provenance={'reused_from':str(cached.relative_to(ROOT)),'source_sha256':sha(cached)}
                    else:
                        marker=path.with_suffix('.started')
                        require(not marker.exists(),'Interrupted CPU trial requires review')
                        marker.write_text('ML repetition started')
                        raw=run_experiment(cfg,self.b['X'],self.b['y'],folds,list(self.b['X'].columns),[],timeout=120).to_dict()
                        provenance={'new_cpu_measurement':True}
                    require(signature(raw['config'])==signature(cfg),'Cache config mismatch')
                    validate_result_context(raw,self.case['data_id'],self.case['seed'],{'cv_folds':folds})
                    write_json_atomic(path,raw)
                    write_json_atomic(path.with_suffix('.receipt.json'),{'sha256':sha(path),'folds':split_fingerprint(folds),**provenance})
                raw=read(path);receipt=read(path.with_suffix('.receipt.json'))
                require(receipt['sha256']==sha(path) and receipt['folds']==split_fingerprint(folds),'Cache receipt mismatch')
                require(signature(raw['config'])==signature(cfg),'Cache signature mismatch')
                validate_result_context(raw,self.case['data_id'],self.case['seed'],{'cv_folds':folds})
                parts.append(ExperimentResult.from_dict(raw))
        return aggregate(cfg,parts,sum(p.elapsed_seconds for p in parts))


def run(model,case_id,live):
    require(live and model in ('mini41','nano'),'Only explicit challenger API runs allowed')
    c=contract();case=next(x for x in c['cases'] if x['id']==case_id)
    folder=BASE/'sessions'/model/case_id;folder.mkdir(parents=True,exist_ok=True)
    with (folder/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if (folder/'complete.json').exists():print('Already complete',model,case_id);return
        require(not (folder/'last_api_error.json').exists(),'Review prior API error; no automatic retry')
        ledger=folder/'ledger.jsonl';ledger.touch(exist_ok=True)
        require(all(r['status']=='response' and not r.get('budget_anomaly') for r in read_rows(ledger)),'Unreconciled API request')
        b=prior.bundle(case['data_id'],case['seed'])
        require(b['data']==case['data'] and split_fingerprint(b['split'])==case['split_sha256'] and split_fingerprint(b['foldsets'])==case['foldsets_sha256'],'Data or folds changed')
        initial=ExperimentResult.from_dict(read(ROOT/case['baseline_file']))
        initial=replace(initial,experiment_id='baseline',config=replace(initial.config,experiment_id='baseline'))
        session={'id':case_id,'method':'with_feedback'}
        cfg={'prior_ledgers':[],'stage_cap_usd':case['collection_cap_usd'],'shared_cap_usd':case['collection_cap_usd'],
             'max_stage_api_attempts':c['max_requests'],'model':c['models'][model],
             'max_output_tokens':4000,'api_timeout_seconds':c['api_timeout_seconds']}
        path=folder/'state.json'
        try:
            st=read(path) if path.exists() else None
            if not st or st.get('phase','normal')=='normal':
                client=GoalClient(ROOT,cfg,ledger,case_id,profile=c['profiles'][model],case_cap=case['collection_cap_usd'],case=case)
                st=prior.normal_run(session,case,b,initial,folder,client,executor=Executor(case,b))
                if st['status']=='invalid_output_stop':
                    st.update(status='running',phase='repair',event_prefix_count=len(st['events']));write_json_atomic(path,st)
            if st.get('phase')=='repair' and st['status']=='running':
                client=GoalClient(ROOT,{**cfg,'max_output_tokens':2000},ledger,case_id,profile=c['profiles'][model],case_cap=case['collection_cap_usd'],case=case)
                st=prior.repair_run(session,case,b,initial,folder,client,executor=Executor(case,b))
            write_json_atomic(folder/'complete.json',{'state_sha256':sha(path),'ledger_sha256':sha(ledger),
                 'contract_sha256':sha(BASE/'contract.json'),'model':model,'case_id':case_id,'status':st['status'],'slots':len(st['results'])})
        finally:
            rows=read_rows(ledger);require(float(spend(rows))<=case['collection_cap_usd']+1e-12,'Case cap exceeded')
            write_json_atomic(folder/'cost.json',{'usage_usd':float(spend(rows,False)),'budget_usd':float(spend(rows)),
                 'cap_usd':case['collection_cap_usd'],'attempts':len(rows)})


def folder_for(model,case):
    return ROOT/case['reference_folder'] if model=='reference' else BASE/'sessions'/model/case['id']


def mean_by_dataset_seed(rows,key):
    groups=defaultdict(lambda:defaultdict(list))
    for r in rows:groups[r['data_id']][r['seed']].append(float(r[key]))
    require(bool(groups),'Empty score group')
    return float(np.mean([np.mean([np.mean(values) for values in seeds.values()]) for seeds in groups.values()]))


def summarize():
    c=contract();rows=[];missing=[];totals={};sources={};scores=[]
    for model in c['models']:
        union_calls=union_accepted=0;money=known=0.
        for case in c['cases']:
            folder=folder_for(model,case)
            if not (folder/'complete.json').exists():missing.append([model,case['id']]);continue
            receipt=read(folder/'complete.json');st=read(folder/'state.json');ledger=read_rows(folder/'ledger.jsonl')
            require(receipt['state_sha256']==sha(folder/'state.json'),'State receipt changed')
            if model!='reference':require(receipt['contract_sha256']==sha(BASE/'contract.json') and receipt['ledger_sha256']==sha(folder/'ledger.jsonl'),'New receipt mismatch')
            points=points_from(st,ledger);case_rows=[]
            for obj in case['objectives']:
                r={**obj,**prefix(points,case['baseline_score'],obj),'model':model,'case_id':case['id'],
                   'data_id':case['data_id'],'seed':case['seed'],'baseline':case['baseline_score']}
                rows.append(r);case_rows.append(r)
            longest=max(case_rows,key=lambda r:r['calls'])
            union_calls+=longest['calls'];union_accepted+=longest['accepted']
            money+=float(spend(ledger));known+=float(spend(ledger,False))
            for name in ('state.json','ledger.jsonl','complete.json'):sources[str((folder/name).relative_to(ROOT))]=sha(folder/name)
        totals[model]={'api_attempts_scored_once':union_calls,'executed_scored_once':union_accepted,'full_source_budget_usd':money,'full_source_usage_usd':known,
                       'new_money':model!='reference'}
        if any(m==model for m,_ in missing):continue
        rr=[r for r in rows if r['model']==model];target_groups=sorted(g for g in c['policy'] if g.startswith('target'))
        target_rates={g:mean_by_dataset_seed([r for r in rr if r['group']==g],'hit') for g in target_groups}
        gains={g:mean_by_dataset_seed([r for r in rr if r['group']==g],'gain') for g in c['policy'] if g.startswith('maximize')}
        points={'T':50*float(np.mean(list(target_rates.values()))),'G':30*float(np.mean(list(gains.values()))),
                'V':20*union_accepted/union_calls if union_calls else 0.}
        scores.append({'model':model,'points':points,'total':sum(points.values()),'target_group_rates':target_rates,'maximize_group_gains':gains,
                       'flat_target_hits':sum(r['hit'] for r in rr),'flat_target_count':sum(r['target'] is not None for r in rr)})
    new_budget=sum(t['full_source_budget_usd'] for m,t in totals.items() if m!='reference')
    require(new_budget<=c['new_api_ceiling_usd']+1e-9,'Total cap exceeded')
    write_json_atomic(BASE/'analysis.json',{'contract_sha256':sha(BASE/'contract.json'),'complete':not missing,'missing':missing,'rows':rows,
            'ranking':sorted(scores,key=lambda r:-r['total']) if not missing else [],'completed_model_scores':scores,
            'totals':totals,'new_budget_usd':new_budget,'new_usage_usd':sum(t['full_source_usage_usd'] for m,t in totals.items() if m!='reference'),
            'source_sha256':sources,'scope':c['scope']})
    print(json.dumps({'complete':not missing,'missing':len(missing),'new_budget_usd':new_budget,'scores':scores},indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','run','summarize']);p.add_argument('--model');p.add_argument('--case');p.add_argument('--live',action='store_true');a=p.parse_args()
    if a.action=='prepare':prepare()
    elif a.action=='summarize':summarize()
    else:run(a.model,a.case,a.live)
