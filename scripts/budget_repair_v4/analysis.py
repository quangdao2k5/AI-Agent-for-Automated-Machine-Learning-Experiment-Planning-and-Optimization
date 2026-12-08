"""Auditable fixed-target/cap replay of the frozen anytime optimizer.

Includes rejected calls and request admission, not just successful ML calls.
No fixed margin is added. Never fit a cap using confirmation outcomes.
"""
from collections import defaultdict
from decimal import Decimal, ROUND_CEILING
import math
from scripts.budget_repair_v4 import study
from scripts.grounded_suite import read, require, sha
from scripts.selection_v2.guard import quote
from scripts.run_budget_calibration import read_rows
from src.storage import write_json_atomic

GROUPS=tuple(f'{goal}__{profile}' for profile in ('numeric','structured')
             for goal in ('target_lower_gap','target_higher_gap','maximize'))


def trajectory(state, ledger, contract):
    initial=state['results'][0]
    require(initial['status']=='success','Missing baseline')
    best=initial['mean_cv_macro_f1'];upper=known=floor=0.;j=0;points=[]
    result_map={r['experiment_id']:r for r in state['results'][1:]}
    require(len(result_map)==len(state['results'])-1,'Duplicate ML result')
    seen=set()
    for i,event in enumerate(state['events']):
        if event['status']=='budget_exhausted':continue # no billed API attempt
        require(j<len(ledger),'Missing API ledger row')
        row=ledger[j];j+=1
        output=contract['repair_output_tokens'] if i>=state.get('event_prefix_count',math.inf) else contract['normal_output_tokens']
        cfg={'model':contract['model'],'max_output_tokens':output}
        q=quote(event['messages'],event['schema'],cfg,contract['input_profile'])
        require(row['request_quote']==q and abs(row['reserved_usd']-q['reserved_usd'])<1e-12,'Request/ledger mismatch')
        floor=max(floor,upper+row['reserved_usd'])
        if row['status']!='response':
            require(j==len(ledger) and event['status']=='requesting','Unknown request must be last')
            # Unknown usage is held; no successful result may be inferred.
            upper+=row['reserved_usd'];break
        require(not row.get('budget_anomaly'),'Usage anomaly')
        require(row['prompt_tokens']<=q['input_tokens_reserved'] and row['completion_tokens']<=output,'Bad token envelope')
        spec=contract['model']
        u=(row['prompt_tokens']*spec['input']+row['completion_tokens']*spec['output'])/1e6
        k=u-row['cached_tokens']*(spec['input']-spec['cached'])/1e6
        require(abs(u-row['upper_cost_usd'])<1e-12 and abs(k-row['cost_usd'])<1e-12,'Cost mismatch')
        upper+=u;known+=k;floor=max(floor,upper)
        if event['status']=='executed':
            require(event['response_id']==row['response_id'],'Response identity mismatch')
            r=result_map[event['experiment_id']];seen.add(event['experiment_id'])
            require(r['config']==event['config'],'Executed config mismatch')
            if r['status']=='success':best=max(best,r['mean_cv_macro_f1'])
        else:require(event['status']=='rejected','Unfinished execution')
        points.append({'calls':j,'best_cv':best,'upper_usd':upper,'known_usd':known,'admission_cap_usd':floor})
    require(j==len(ledger) and seen==set(result_map),'Unbound calls/results')
    return points


def first_hit(target, baseline, points):
    require(math.isfinite(target) and baseline<=target<=1,'Invalid target')
    if target<=baseline:return {'calls':0,'best_cv':baseline,'upper_usd':0.,'known_usd':0.,'admission_cap_usd':0.}
    return next((p for p in points if p['best_cv']>=target-1e-12),None)


def replay_at_cap(points, cap, baseline, target=None):
    """Exact admission replay: stop before any unaffordable request, even rejected."""
    best=baseline;calls=0;cost=0.
    for p in points:
        if target is not None and best>=target-1e-12:break
        if p['admission_cap_usd']>cap+1e-12:break
        best=p['best_cv'];calls=p['calls'];cost=p['upper_usd']
    return {'best_cv':best,'calls':calls,'budget_usd':cost,'hit':target is not None and best>=target-1e-12}


def weighted_rate(rows, cap):
    datasets=defaultdict(lambda:defaultdict(list))
    for r in rows:datasets[r['data_id']][r['seed']].append(r)
    rates={d:sum(sum(r['required_cap_usd'] is not None and r['required_cap_usd']<=cap+1e-12 for r in rr)/len(rr)
                 for rr in seeds.values())/len(seeds) for d,seeds in datasets.items()}
    return {'rate':sum(rates.values())/len(rates) if rates else None,'by_dataset':rates}


def fit_group(rows, coverage=.8, min_datasets=2):
    require(rows and all(r['role']=='calibration' for r in rows),'Calibration only')
    require(len({r['id'] for r in rows})==len(rows),'Duplicate target')
    for r in rows:
        v=r['required_cap_usd'];require(v is None or (math.isfinite(v) and v>=0),'Invalid cap')
    levels=sorted({0.}|{float(Decimal(str(r['required_cap_usd'])).quantize(Decimal('.001'),rounding=ROUND_CEILING))
                      for r in rows if r['required_cap_usd'] is not None})
    curve=[{'cap_usd':v,**weighted_rate(rows,v)} for v in levels]
    sufficient=len({r['data_id'] for r in rows})>=min_datasets
    cap=next((p['cap_usd'] for p in curve if p['rate']>=coverage-1e-12),None) if sufficient else None
    return {'cap_usd':cap,'curve':curve,'requests':len(rows),'datasets':len({r['data_id'] for r in rows}),
            'unreached':sum(r['required_cap_usd'] is None for r in rows),
            'status':'candidate' if cap is not None else 'coverage_not_attained' if sufficient else 'insufficient_datasets'}


def collect(role):
    c=read(study.BASE/'contract.json');rows=[];sources={}
    for case in [x for x in c['cases'] if x['role']==role]:
        folder=study.BASE/'sessions'/case['id'];receipt=read(folder/'complete.json')
        require(receipt['contract_sha256']==sha(study.BASE/'contract.json') and receipt['state_sha256']==sha(folder/'state.json'),'Session receipt mismatch')
        st=read(folder/'state.json');ledger=read_rows(folder/'ledger.jsonl');points=trajectory(st,ledger,c)
        for path in (folder/'state.json',folder/'ledger.jsonl',folder/'complete.json'):
            sources[str(path.relative_to(study.ROOT))]=sha(path)
        base=case['baseline_score'];targets=list(case['targets'])
        complete=st['status']=='completed' and len(st['results'])==c['max_slots']
        best=max([base]+[p['best_cv'] for p in points])
        targets.append({'group':'maximize__'+case['profile'],'target':base+.95*(best-base) if complete else None,
                        'reference_complete':complete,'flat_baseline':complete and best<=base+1e-12})
        hits=[]
        for index,t in enumerate(targets):
            h=first_hit(t['target'],base,points) if t['target'] is not None else None
            if h:
                require(replay_at_cap(points,h['admission_cap_usd'],base,t['target'])['hit'],'Admission replay mismatch')
            row={'id':case['id']+'_'+str(index),'session':case['id'],'data_id':case['data_id'],'seed':case['seed'],
                 'role':role,**t,'required_cap_usd':h['admission_cap_usd'] if h else None,
                 'first_hit':h,'terminal_status':st['status'],'collected_best_cv':best}
            rows.append(row)
            if t['group'].startswith('target'):hits.append((t['target'],h))
        for (lo,lh),(hi,hh) in zip(hits,hits[1:]):
            require(lo<=hi and (not hh or (lh and lh['admission_cap_usd']<=hh['admission_cap_usd'])),'Target monotonicity failed')
    return rows,sources


def freeze():
    require(not (study.BASE/'frozen_caps.json').exists(),'Caps already frozen')
    c=read(study.BASE/'contract.json');rows,sources=collect('calibration');groups={}
    for g in GROUPS:
        subset=[r for r in rows if r['group']==g]
        groups[g]=fit_group(subset,c['cap_fit']['coverage'],3 if g.startswith('maximize') else 2)
    for profile in ('numeric','structured'):
        low,high=(groups[x+'__'+profile] for x in ('target_lower_gap','target_higher_gap'))
        if low['cap_usd'] is not None and high['cap_usd'] is not None:
            high['unconstrained_cap_usd']=high['cap_usd'];high['cap_usd']=max(low['cap_usd'],high['cap_usd'])
    out={'contract_sha256':sha(study.BASE/'contract.json'),'groups':groups,'rows':rows,'source_sha256':sources,
         'status':'calibration_candidates_not_confirmed','new_policy_activated':False}
    write_json_atomic(study.BASE/'frozen_caps.json',out)
    print({g:(v['cap_usd'],v['status']) for g,v in groups.items()})


def confirm():
    c=read(study.BASE/'contract.json');caps=read(study.BASE/'frozen_caps.json')
    require(caps['contract_sha256']==sha(study.BASE/'contract.json'),'Contract changed')
    rows,sources=collect('confirmation');groups={}
    for g in GROUPS:
        subset=[r for r in rows if r['group']==g];cap=caps['groups'][g]['cap_usd']
        measured=weighted_rate(subset,cap) if cap is not None and subset else {'rate':None,'by_dataset':{}}
        groups[g]={'cap_usd':cap,'requests':len(subset),**measured,
                   'status':'pilot_pass' if measured['rate'] is not None and measured['rate']>=c['cap_fit']['coverage'] else 'not_confirmed'}
    write_json_atomic(study.BASE/'confirmation.json',{'groups':groups,'rows':rows,'sources':sources,
                     'caps_sha256':sha(study.BASE/'frozen_caps.json'),'new_policy_activated':False})
    print(groups)


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['freeze','confirm']);a=p.parse_args()
    freeze() if a.stage=='freeze' else confirm()
