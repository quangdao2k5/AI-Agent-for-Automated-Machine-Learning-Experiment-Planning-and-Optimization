"""Audit combined segments without inventing usage for timed-out requests."""
import argparse
import copy
import hashlib
from collections import Counter
from pathlib import Path
from scripts.budget_repair_v4 import final_validation as f,final_recovery as recovery,analysis
from scripts.grounded_suite import read,sha,require,validate_result_context
from scripts.run_budget_calibration import read_rows
from scripts.grounded_runtime.budget import spend
from scripts.selection_v2.guard import quote
from scripts.verify_published_targets import split_fingerprint
from scripts.prepare_budget_witness_v3 import signature
from scripts.quality_study_v1.repeated import aggregate
from scripts.planning_v7 import decision as normal
from scripts.planning_v7_repair import decision as repair
from scripts.attainable_target_gate import verify_hashes
from src.schemas import ExperimentResult
from src.storage import write_json_atomic


def view(case):
    parent=f.BASE/'sessions'/case['id'];sources={};holds=[]
    if case['id'] in recovery.IDS:
        rc=read(recovery.BASE/'contract.json');verify_hashes(f.ROOT,rc['files'])
        o=next(x for x in rc['origins'] if x['id']==case['id']);folder=recovery.BASE/'sessions'/case['id']
        require(sha(parent/'state.json')==o['state_sha256'] and sha(parent/'ledger.jsonl')==o['ledger_sha256'],'Parent changed')
        old=read(parent/'state.json');s=copy.deepcopy(read(folder/'state.json'));idx=len(old['events'])-1
        require(s['results'][:len(old['results'])]==old['results'] and s['events'][:idx]==old['events'][:-1],'Committed prefix changed')
        s['events'].insert(idx,old['events'][-1])
        if s.get('event_prefix_count',-1)>=idx:s['event_prefix_count']+=1
        prior=read_rows(parent/'ledger.jsonl');fresh=read_rows(folder/'ledger.jsonl')
        require(prior[-1]['status']=='unknown' and all(r['status']=='response' for r in prior[:-1]+fresh),'Unexpected unknown request')
        rows=prior+fresh;holds=[len(prior)-1]
        require(read(folder/'complete.json')['recovery_contract_sha256']==sha(recovery.BASE/'contract.json'),'Recovery receipt differs')
        for p in (parent/'state.json',parent/'ledger.jsonl',parent/'last_api_error.json',recovery.BASE/'contract.json'):
            sources[str(p.relative_to(f.ROOT))]=sha(p)
        ledgers=[parent/'ledger.jsonl',folder/'ledger.jsonl']
    else:
        folder=parent;s=read(folder/'state.json');rows=read_rows(folder/'ledger.jsonl');ledgers=[folder/'ledger.jsonl']
    receipt=read(folder/'complete.json')
    require(receipt['state_sha256']==sha(folder/'state.json') and receipt['contract_sha256']==sha(f.BASE/'contract.json') and receipt['frozen_caps_sha256']==sha(f.BASE/'revised_caps.json'),'Receipt mismatch')
    for p in (folder/'state.json',folder/'ledger.jsonl',folder/'complete.json'):sources[str(p.relative_to(f.ROOT))]=sha(p)
    require(float(spend(rows))<=f.CAP+1e-12 and len(rows)<=46,'Original cap/request bound exceeded')
    return s,rows,holds,sources,ledgers


def trajectory(s,rows,c,holds):
    """Unknown calls consume their complete reservation and add no ML result."""
    best=s['results'][0]['mean_cv_macro_f1'];upper=known=floor=0.;j=0;points=[];seen=set()
    results={r['experiment_id']:r for r in s['results'][1:]}
    require(len(results)==len(s['results'])-1,'Duplicate result')
    for i,e in enumerate(s['events']):
        if e['status']=='budget_exhausted':continue
        row=rows[j];output=c['repair_output_tokens'] if i>=s.get('event_prefix_count',float('inf')) else c['normal_output_tokens']
        q=quote(e['messages'],e['schema'],{'model':c['model'],'max_output_tokens':output},c['input_profile'])
        require(row['request_quote']==q and row['reserved_usd']==q['reserved_usd'],'Quote changed')
        floor=max(floor,upper+row['reserved_usd'])
        if j in holds:
            require(row['status']=='unknown' and e['status']=='requesting','Hold not tied to timed-out request')
            upper+=row['reserved_usd']
        else:
            require(row['status']=='response' and not row.get('budget_anomaly'),'Unresolved new request')
            require(0<=row['cached_tokens']<=row['prompt_tokens']<=q['input_tokens_reserved'] and 0<=row['completion_tokens']<=output,'Token envelope mismatch')
            spec=c['model'];u=(row['prompt_tokens']*spec['input']+row['completion_tokens']*spec['output'])/1e6
            k=u-row['cached_tokens']*(spec['input']-spec['cached'])/1e6
            require(abs(row['upper_cost_usd']-u)<1e-12 and abs(row['cost_usd']-k)<1e-12,'Wrong cost')
            upper+=u;known+=k
            if e['status']=='executed':
                require(e['response_id']==row['response_id'],'Response ID mismatch')
                result=results[e['experiment_id']];require(result['config']==e['config'],'Config binding mismatch');seen.add(e['experiment_id'])
                if result['status']=='success':best=max(best,result['mean_cv_macro_f1'])
            else:require(e['status']=='rejected','Unfinished response')
        j+=1;floor=max(floor,upper)
        points.append({'calls':j,'best_cv':best,'upper_usd':upper,'known_usd':known,'admission_cap_usd':floor})
    require(j==len(rows) and seen==set(results),'Unbound request/results')
    require(abs(upper-float(spend(rows)))<1e-9 and abs(known-float(spend(rows,False)))<1e-9,'Totals mismatch')
    return points


def audit():
    c=f.contract();counts=Counter();sources={};ids=set();hold_rows=[]
    for case in c['cases']:
        s,rows,holds,src,_=view(case);sources.update(src);trajectory(s,rows,c,holds)
        for j,row in enumerate(rows):
            if j in holds:hold_rows.append({'case':case['id'],'request_index':j,'held_usd':row['reserved_usd']});continue
            require(row['response_id'] not in ids,'Duplicate response ID');ids.add(row['response_id'])
        b=f.bundle(case['data_id'],case['seed']);history=[ExperimentResult.from_dict(s['results'][0])];executed=[]
        require(history[0].mean_cv_macro_f1==case['baseline_score'],'Baseline changed')
        for i,e in enumerate(s['events']):
            is_repair=i>=s.get('event_prefix_count',float('inf'));policy=repair if is_repair else normal
            earlier=s['events'][s.get('event_prefix_count',0) if is_repair else 0:i]
            attempts=[x for x in earlier if x['turn']==e['turn']]
            plans=[{'experiment_id':x['experiment_id'],**{k:x['decision'][k] for k in ('hypothesis','expected_outcome','reflection','next_plan')}} for x in executed]
            messages,schema,supplied=policy.build_request(history,b['metadata'],feedback=True,previous_plans=plans,validation_errors=[x['error'] for x in attempts if 'error' in x])
            require(e['messages']==messages and e['schema']==schema and e['supplied']==supplied,'Context not derived from history')
            counts['request_contexts_rebuilt']+=1
            if e['status']!='executed':continue
            cfg,decision,verdict=policy.validate_response(e['raw_response'],schema,supplied,history,dataset=f"openml_{case['data_id']}",seed=case['seed'],experiment_id=e['experiment_id'])
            actual=ExperimentResult.from_dict(s['results'][len(history)])
            require(cfg==actual.config and cfg.to_dict()==e['config'] and decision==e['decision'] and verdict==e['audit'],'Validated action mismatch')
            key=hashlib.sha256(signature(cfg).encode()).hexdigest();parts=[]
            for tag,ff in b['foldsets'].items():
                p=f.BASE/'cache'/case['id']/f'{key}_{tag}.json';raw=read(p)
                require(read(p.with_suffix('.receipt.json'))=={'sha256':sha(p),'folds':split_fingerprint(ff)},'Cache receipt changed')
                require(signature(raw['config'])==signature(cfg),'Cached config differs');validate_result_context(raw,case['data_id'],case['seed'],{'cv_folds':ff})
                parts.append(ExperimentResult.from_dict(raw));sources[str(p.relative_to(f.ROOT))]=sha(p);counts['three_fold_blocks']+=1
            expected=aggregate(cfg,parts,sum(x.elapsed_seconds for x in parts)).to_dict()
            require(all(actual.to_dict()[k]==v for k,v in expected.items() if k!='timestamp'),'Aggregate changed')
            history.append(actual);executed.append(e);counts['executed_actions']+=1;counts['ml_'+actual.status]+=1
        require(len(history)==len(s['results']),'Unbound ML result')
        counts['sessions']+=1;counts['paid_requests']+=len(rows)-len(holds);counts['unknown_requests']+=len(holds);counts['baseline_results']+=1
        print(case['id'],len(history),s['status'],'verified',flush=True)
    write_json_atomic(f.BASE/'audit_all.json',{'status':'verified','counts':dict(counts),'source_sha256':sources,'unknown_holds':hold_rows,
        'auditor_sha256':sha(Path(__file__)),'api_calls':0,'new_ml_fits':0,'test_evaluated':False})
    print(dict(counts))


def summarize():
    c=f.contract();r=read(f.BASE/'revised_caps.json');rows=[];sources={};totals={'budget_usd':0.,'usage_usd':0.,'calls':0,'ml_slots':0,'unknown_hold_usd':0.,'unknown_requests':0}
    for case in c['cases']:
        s,ledger,holds,src,_=view(case);sources.update(src);points=trajectory(s,ledger,c,holds)
        base=case['baseline_score'];best=max([base]+[p['best_cv'] for p in points]);complete=s['status']=='completed' and len(s['results'])==24
        targets=[*case['targets'],{'group':'maximize__'+case['profile'],'target':base+.95*(best-base) if complete else None,'reference_complete':complete,'flat_baseline':complete and best<=base+1e-12}]
        for i,t in enumerate(targets):
            h=analysis.first_hit(t['target'],base,points) if t['target'] is not None else None;cap=r['groups'][t['group']]['cap_usd']
            replay=analysis.replay_at_cap(points,cap,base,t['target']) if t['target'] is not None else None
            require(replay is None or replay['hit']==bool(h and h['admission_cap_usd']<=cap+1e-12),'Replay differs')
            rows.append({'id':case['id']+'_'+str(i),'session':case['id'],'data_id':case['data_id'],'seed':case['seed'],'role':'confirmation',**t,'required_cap_usd':h['admission_cap_usd'] if h else None,'first_hit':h,'replay':replay,'status':s['status']})
        totals['budget_usd']+=float(spend(ledger));totals['usage_usd']+=float(spend(ledger,False));totals['calls']+=len(ledger);totals['ml_slots']+=len(s['results'])
        totals['unknown_requests']+=len(holds);totals['unknown_hold_usd']+=sum(ledger[i]['reserved_usd'] for i in holds)
    groups={}
    for g,v in r['groups'].items():
        rr=[row for row in rows if row['group']==g];rate=analysis.weighted_rate(rr,v['cap_usd'])
        groups[g]={'cap_usd':v['cap_usd'],'revised':v['revised'],'requests':len(rr),**rate,'status':'not_tested' if not rr else 'pilot_pass' if rate['rate']>=.8-1e-12 else 'not_confirmed'}
    require(c['previous_budget_usd']+totals['budget_usd']<=f.TOTAL+1e-12,'Total cap exceeded')
    write_json_atomic(f.BASE/'confirmation.json',{'groups':groups,'rows':rows,'totals':totals,
        'all_stage_budget_usd':c['previous_budget_usd']+totals['budget_usd'],'all_stage_usage_usd':r['previous_usage_usd']+totals['usage_usd'],
        'source_sha256':sources,'revised_caps_sha256':sha(f.BASE/'revised_caps.json'),'new_policy_activated':False})
    print(groups);print(totals)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['audit','summarize']);a=p.parse_args();globals()[a.stage]()
