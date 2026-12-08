"""Reuse only causally admissible historical prefixes under policy v2; preserve v1."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.grounded_suite import read,sha
from scripts.run_budget_calibration import read_rows
from scripts.grounded_runtime.budget import spend
from scripts.selection_v2.guard import estimate,quote
from scripts.grounded_runtime_v4 import runtime,decision
from src.schemas import ExperimentResult
from src.registry import get_registry
from src.storage import write_json_atomic
BASE=ROOT/'artifacts/week7/model_selection_v2'
OLD=ROOT/'artifacts/week7/model_selection_v1'

def inputs():
    plan=read(ROOT/'configs/model_selection_v1.json');policy=read(ROOT/'configs/grounded_cost_policy_v2.json')
    specs={'reference':policy['model'],**plan['models']}
    frozen=read(OLD/'contract.json')
    for path,digest in frozen['sources'].items():
        assert sha(ROOT/path)==digest and sha(OLD/'source_archive'/path)==digest
    return plan,policy,specs

def sources(model,cid,plan):
    if model=='reference':
        folder=ROOT/plan['reference_dir']/'live'/cid
        calls=[r for r in read_rows(ROOT/plan['reference_dir']/'ledger.jsonl') if r['session']==cid]
    else:
        folder=OLD/'live'/model/cid
        calls=[r for r in read_rows(OLD/'ledger.jsonl') if r['session']==model+':'+cid]
    return folder,calls

def main():
    BASE.mkdir(parents=True,exist_ok=True);plan,policy,specs=inputs();profiles={}
    for model,spec in specs.items():
        profile={'model':spec['id'],'encoding':'o200k_base','overhead_tokens':0}
        residuals=[];hashes={}
        for cid in plan['case_ids']:
            folder,calls=sources(model,cid,plan)
            by_id={e['response_id']:e for e in read_rows(folder/'decisions.jsonl') if e.get('response_id')}
            for c in calls:
                assert c['status']=='response'
                e=by_id[c['response_id']]
                assert c['prompt_tokens']==e['prompt_tokens']
                residuals.append(c['prompt_tokens']-estimate(e['messages'],e['response_schema'],profile)['local_tokens'])
            hashes[str(folder.relative_to(ROOT))]=sha(folder/'decisions.jsonl')
        profile.update(overhead_tokens=max(0,max(residuals)),responses=len(residuals),sources=hashes,
                       scope='retrospective token-envelope calibration only; not independent generalization guarantee')
        profiles[model]=profile
    pp=BASE/'profiles.json'
    if pp.exists():assert read(pp)==profiles,'Profiles frozen before extension'
    else:write_json_atomic(pp,profiles)
    rows=[]
    for model,spec in specs.items():
        config={**plan['execution'],'model':spec}
        for cid in plan['case_ids']:
            folder,calls=sources(model,cid,plan);original_folder=folder
            oldsummary=read(folder/'summary.json');case=read(folder/'session.json')['contract']['case']
            oldcalls=list(calls)
            continuation=BASE/'live'/model/cid
            if (continuation/'summary.json').exists():
                folder=continuation
                calls += [r for r in read_rows(BASE/'ledger.jsonl') if r['session']==model+':'+cid]
                terminal=read(folder/'summary.json')['status']
            else:terminal=oldsummary['status']
            entries=read_rows(folder/'decisions.jsonl');results=read_rows(folder/'results.jsonl')
            assert sha(folder/'results.jsonl')==read(folder/'committed.json')['sha256']
            by_response={e['response_id']:e for e in entries if e.get('response_id')}
            by_id={r['experiment_id']:ExperimentResult.from_dict(r) for r in results}
            cap=policy['groups'][case['group']]['cap_usd'];used=0.;kept=[];stopping=None
            for c in calls:
                assert c['status']=='response' and not c.get('budget_anomaly')
                e=by_response[c['response_id']]
                assert e['budget_remaining']==24-len(e['history_ids'])
                q=quote(e['messages'],e['response_schema'],config,profiles[model])
                assert c['prompt_tokens']<=q['input_tokens_reserved']
                if used+q['reserved_usd']>cap+1e-12:
                    stopping={'response_id':c['response_id'],'prior_cost':used,'reservation':q['reserved_usd']};break
                kept.append(c);used+=c['upper_cost_usd']
            chosen=[by_response[c['response_id']] for c in kept]
            executed=[e for e in chosen if e['status']=='executed'];reg=get_registry()
            for e in executed:
                runtime.validate_bound_decision(e,by_id[e['experiment_id']].config,reg)
                memory=decision.build_memory([by_id[k] for k in e['history_ids']],entries[:entries.index(e)],e['budget_remaining'],reg)
                assert memory==json.loads(e['messages'][1]['content'].split('\n',1)[1])['memory']
                assert decision.validate_evidence(e['decision'],memory)==e['evidence_validation']
            request=case['request'];baseline=request['baseline_cv']
            best=max([baseline]+[by_id[e['experiment_id']].mean_cv_macro_f1 for e in executed if by_id[e['experiment_id']].status=='success'])
            pending=not stopping and terminal=='budget_exhausted' and len(results)<24
            rows.append({'model':model,'case_id':cid,'group':case['group'],'objective':request['objective'],
                         'folder':str(folder.relative_to(ROOT)),'original_folder':str(original_folder.relative_to(ROOT)),
                         'old_upper_usd':float(spend(oldcalls)),'old_full_exceeds_new_cap':float(spend(oldcalls))>cap+1e-12,
                         'cap_usd':cap,'upper_usd':float(spend(kept)),'known_usd':float(spend(kept,False)),
                         'calls':len(kept),'available_calls':len(calls),'accepted':len(executed),'baseline_cv':baseline,'best_cv':best,
                         'target_met':request['objective']=='reach_target' and best>=request['target_cv'],
                         'relative_gain':max(0,min(1,(best-baseline)/(1-baseline))),
                         'status':'v2_budget_stop' if stopping else terminal,'stop_before':stopping,'needs_extension':pending,
                         'prefix_response_ids':[c['response_id'] for c in kept]})
    rankings=[]
    for model in specs:
        cs=[c for c in rows if c['model']==model];target=sum(c['target_met'] for c in cs)
        gain=sum(c['relative_gain'] for c in cs if c['objective']=='maximize')/2
        calls=sum(c['calls'] for c in cs);accepted=sum(c['accepted'] for c in cs)
        points={'T':50*target/4,'G':30*gain,'V':20*accepted/calls}
        rankings.append({'model':model,'target_hits':target,'api_responses':calls,'accepted':accepted,'points':points,
                         'total':sum(points.values()),'within_caps':all(c['upper_usd']<=c['cap_usd'] for c in cs),
                         'upper_usd':sum(c['upper_usd'] for c in cs),'provisional':any(c['needs_extension'] for c in cs)})
    rankings.sort(key=lambda r:r['total'],reverse=True)
    result={'policy_sha256':sha(ROOT/'configs/grounded_cost_policy_v2.json'),'profiles_sha256':sha(pp),
            'weights':{'T':50,'G':30,'V':20},'method':'frozen v2 cap admission replay plus only necessary live extensions; old output failures retained',
            'reasoning_quality_scored':False,'cases':rows,'ranking':rankings,
            'complete':not any(c['needs_extension'] for c in rows),'new_api_usage_usd':float(spend(read_rows(BASE/'ledger.jsonl'),False))}
    write_json_atomic(BASE/'analysis.json',result)
    print(json.dumps({'ranking':rankings,'pending':[(c['model'],c['case_id']) for c in rows if c['needs_extension']],
                      'truncated':[(c['model'],c['case_id'],c['calls'],c['available_calls']) for c in rows if c['stop_before']]},indent=2))

if __name__=='__main__':main()
