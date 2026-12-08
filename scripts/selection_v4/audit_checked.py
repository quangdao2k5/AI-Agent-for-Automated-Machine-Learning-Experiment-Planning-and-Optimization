"""Verify stored prompts, actions, CV receipts and costs; no API or ML fitting."""
import argparse
from collections import Counter
from scripts.selection_v4 import study as s
from scripts.planning_v7 import decision as normal
from scripts.planning_v7_repair import decision as repair
from scripts.run_budget_calibration import read_rows
from scripts.grounded_suite import read,sha,require,validate_result_context
from scripts.selection_v2.guard import quote
from scripts.verify_published_targets import split_fingerprint
from scripts.prepare_budget_witness_v3 import signature
from scripts.quality_study_v1.repeated import aggregate
from src.schemas import ExperimentResult
from src.storage import write_json_atomic
from scripts.grounded_runtime.budget import amount
import hashlib


def main(scope):
    c=s.contract();counts=Counter();sources={};seen=set()
    for model in c['models']:
        if scope=='pilot' and model=='reference':continue
        for case in c['cases']:
            if scope=='pilot' and case['id'] not in ('15_42','1120_42'):continue
            folder=s.folder_for(model,case)
            require((folder/'complete.json').exists(),'Missing session '+model+'/'+case['id'])
            st=read(folder/'state.json');rows=read_rows(folder/'ledger.jsonl');receipt=read(folder/'complete.json')
            require(receipt['state_sha256']==sha(folder/'state.json'),'State changed')
            if model!='reference':require(receipt['ledger_sha256']==sha(folder/'ledger.jsonl') and receipt['contract_sha256']==sha(s.BASE/'contract.json'),'Receipt mismatch')
            points=s.points_from(st,rows)
            b=s.prior.bundle(case['data_id'],case['seed'])
            require(split_fingerprint(b['foldsets'])==case['foldsets_sha256'] and split_fingerprint(b['split'])==case['split_sha256'],'Folds changed')
            history=[ExperimentResult.from_dict(st['results'][0])];executed=[];j=0
            require(history[0].mean_cv_macro_f1==case['baseline_score'],'Baseline changed')
            for i,e in enumerate(st['events']):
                phase=i>=st.get('event_prefix_count',float('inf'))
                policy=repair if phase else normal
                attempts=[x for x in st['events'][st.get('event_prefix_count',0) if phase else 0:i] if x['turn']==e['turn']]
                plans=[{'experiment_id':x['experiment_id'],**{k:x['decision'][k] for k in ('hypothesis','expected_outcome','reflection','next_plan')}} for x in executed]
                messages,schema,supplied=policy.build_request(history,b['metadata'],feedback=True,previous_plans=plans,validation_errors=[x['error'] for x in attempts if 'error' in x])
                require((messages,schema,supplied)==(e['messages'],e['schema'],e['supplied']),'Context/schema mismatch')
                cfg={'model':c['models'][model],'max_output_tokens':2000 if phase else 4000}
                q=quote(messages,schema,cfg,c['profiles'][model])
                if e['status']=='budget_exhausted':
                    if model!='reference':
                        used=points[-1]['upper_usd'] if points else 0.
                        eligible=[o for o in case['objectives'] if not s.prefix(points,case['baseline_score'],o)['closed'] and used+q['reserved_usd']<=o['cap_usd']+1e-12]
                        require(not eligible or len(rows)>=c['max_requests'],'Premature budget stop')
                    continue
                row=rows[j];j+=1
                require(row['request_quote']==q and row['reserved_usd']==q['reserved_usd'],'Quote mismatch')
                if model!='reference':
                    earlier=points[:j-1];used=earlier[-1]['upper_usd'] if earlier else 0.
                    require(any(not s.prefix(earlier,case['baseline_score'],o)['closed'] and used+q['reserved_usd']<=o['cap_usd']+1e-12 for o in case['objectives']),'Request had no funded objective')
                if row['status']=='unknown':
                    require(receipt.get('hold_index')==j-1 and
                            e['status']=='requesting' and receipt['held_usd']==q['reserved_usd'],
                            'Unexpected unknown usage')
                    if not receipt.get('resumed'):
                        require(st['status']=='budget_exhausted_after_timeout_hold' and j==len(rows) and
                                s.spend(rows)+amount(q['reserved_usd']) > amount(case['collection_cap_usd']),
                                'Timeout left enough for the next request')
                    counts['unknown_requests']+=1
                    continue
                require(row['status']=='response' and not row.get('budget_anomaly'),'Unresolved API request')
                require(row['response_id'] not in seen,'Duplicate API response');seen.add(row['response_id'])
                require(0<=row['cached_tokens']<=row['prompt_tokens']<=q['input_tokens_reserved'] and row['completion_tokens']<=cfg['max_output_tokens'],'Token envelope mismatch')
                spec=c['models'][model]
                u=(row['prompt_tokens']*spec['input']+row['completion_tokens']*spec['output'])/1e6
                k=u-row['cached_tokens']*(spec['input']-spec['cached'])/1e6
                require(abs(u-row['upper_cost_usd'])<1e-12 and abs(k-row['cost_usd'])<1e-12,'Cost mismatch')
                counts['responses']+=1
                if e['status']=='rejected':counts['rejected']+=1;continue
                require(e['status']=='executed' and e['response_id']==row['response_id'],'Unfinished response')
                cfg,decision,verdict=policy.validate_response(e['raw_response'],schema,supplied,history,dataset=f"openml_{case['data_id']}",seed=case['seed'],experiment_id=e['experiment_id'])
                actual=ExperimentResult.from_dict(st['results'][len(history)])
                require(cfg==actual.config and cfg.to_dict()==e['config'] and decision==e['decision'] and verdict==e['audit'],'Action/result mismatch')
                digest=hashlib.sha256(signature(cfg).encode()).hexdigest();parts=[]
                for tag,folds in b['foldsets'].items():
                    path=(s.prior.BASE if model=='reference' else s.BASE)/'cache'/case['id']/f'{digest}_{tag}.json'
                    raw=read(path);cache_receipt=read(path.with_suffix('.receipt.json'))
                    require(cache_receipt['sha256']==sha(path) and cache_receipt['folds']==split_fingerprint(folds),'ML receipt mismatch')
                    validate_result_context(raw,case['data_id'],case['seed'],{'cv_folds':folds})
                    require(signature(raw['config'])==signature(cfg),'ML config mismatch')
                    parts.append(ExperimentResult.from_dict(raw));counts['three_fold_blocks']+=1;sources[str(path.relative_to(s.ROOT))]=sha(path)
                rebuilt=aggregate(cfg,parts,sum(p.elapsed_seconds for p in parts))
                rebuilt_fields=rebuilt.to_dict();actual_fields=actual.to_dict()
                # Construction creates a fresh timestamp; compare all measured fields.
                rebuilt_fields.pop('timestamp');actual_fields.pop('timestamp')
                require(rebuilt_fields==actual_fields,'Nine-fold aggregate differs')
                history.append(actual);executed.append(e);counts['executed']+=1
            require(j==len(rows) and len(history)==len(st['results']),'Unbound rows')
            if model!='reference':require(len(rows)<=46 and float(s.spend(rows))<=case['collection_cap_usd']+1e-12,'Cap exceeded')
            counts['sessions']+=1
            for name in ('state.json','ledger.jsonl','complete.json'):sources[str((folder/name).relative_to(s.ROOT))]=sha(folder/name)
    result={'scope':scope,'passed':True,'counts':dict(counts),'contract_sha256':sha(s.BASE/'contract.json'),
            'source_sha256':sources,'api_calls':0,'ml_fits':0,'auditor_sha256':sha(__import__('pathlib').Path(__file__))}
    write_json_atomic(s.BASE/f'{scope}_audit.json',result);print(dict(counts))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('scope',choices=['pilot','all'])
    p.add_argument('--include-closed-timeout',action='store_true')
    args=p.parse_args()
    if args.include_closed_timeout:
        from scripts.selection_v4.timeout_close import use_closed_view
        use_closed_view()
    main(args.scope)
