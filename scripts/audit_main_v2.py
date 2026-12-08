"""Auditable v2 prefixes of the frozen five-method benchmark. Never select with test."""
import argparse,json,sys,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts import main_benchmark as b
from scripts.main_benchmark_recovery import all_calls,dispositions
from scripts.selection_v2.guard import quote
from scripts.grounded_runtime_v4 import decision
from src.registry import get_registry
from src.proposers.no_feedback import build_blind_messages
BASE=ROOT/'artifacts/main_benchmark_v2'
OLD=b.BASE

def audit():
    BASE.mkdir(parents=True,exist_ok=True)
    policy=b.read(ROOT/'configs/grounded_cost_policy_v2.json');plan=b.read(b.PLAN)
    profile=b.read(ROOT/'artifacts/week7/model_selection_v2/profiles.json')['reference']
    old=b.read(OLD/'summary.json');ledger=all_calls();reg=get_registry();rows=[]
    for archive in [OLD,OLD/'local_tpe_v3']:
        for name,digest in b.read(archive/'contract.json')['sources'].items():
            assert b.sha(ROOT/name)==digest and b.sha(archive/'source_archive'/name)==digest,name
    for row in old['runs']:
        parent=ROOT/row['folder'];folder=parent;calls=[c for c in ledger if c['session']==row['case_id']+':'+row['method']]
        ext=BASE/'recovery_01/extensions'/row['case_id']/row['method']
        if (ext/'summary.json').exists():
            folder=ext;calls+= [c for ledger_path in [BASE/'ledger.jsonl',BASE/'recovery_01/ledger.jsonl'] for c in b.read_rows(ledger_path) if c['session']==row['case_id']+':'+row['method']]
        history=[b.ExperimentResult.from_dict(r) for r in b.read_rows(folder/'results.jsonl')]
        assert b.sha(folder/'results.jsonl')==b.read(folder/'committed.json')['sha256']
        case=b.read(parent/'session.json')['contract']['case'];cap=policy['groups'][case['group']]['cap_usd']
        status=b.read(folder/'summary.json')['status'];kept=[];used=0.;cut=None;selected=history
        if row['method'].startswith('llm'):
            entries=b.read_rows(folder/'decisions.jsonl');byid={e['response_id']:e for e in entries if e.get('response_id')}
            for call in calls:
                if call['status']=='response':e=byid[call['response_id']]
                else:
                    failed=BASE/'extensions'/row['case_id']/row['method']/'decisions.jsonl'
                    unknown_entries=b.read_rows(failed) if failed.exists() else entries
                    e=next(e for e in unknown_entries if e['status']=='api_failed' and not e.get('response_id'))
                q=quote(e['messages'],e['response_schema'],plan['execution'],profile)
                # Unknown old requests keep their original accounting reservation; no presumed refund.
                reserve=max(q['reserved_usd'],call['reserved_usd']) if call['status']=='unknown' else q['reserved_usd']
                if used+reserve>cap+1e-12:cut={'before_response':call.get('response_id'),'reservation':reserve};break
                if call['status']=='response':assert call['prompt_tokens']<=q['input_tokens_reserved']
                kept.append(call);used=float(b.spend(kept))
            ids={byid[c['response_id']]['experiment_id'] for c in kept if c['status']=='response' and byid[c['response_id']]['status']=='executed'}
            selected=[history[0]]+[r for r in history[1:] if r.experiment_id in ids]
            assert selected==history[:len(selected)],'Must be contiguous ML prefix'
            for c in kept:
                if c['status']!='response':continue
                e=byid[c['response_id']];h=[r for r in history if r.experiment_id in e['history_ids']]
                assert e['budget_remaining']==24-len(h)
                if row['method']=='llm_agent':
                    mem=decision.build_memory(h,entries[:entries.index(e)],e['budget_remaining'],reg)
                    assert mem==json.loads(e['messages'][1]['content'].split('\n',1)[1])['memory']
                    if e['status']=='executed':assert decision.validate_evidence(e['decision'],mem)==e['evidence_validation']
                else:
                    assert e['messages']==build_blind_messages((folder/'system_prompt.txt').read_text(),b.read(folder/'dataset_summary.json'),h,e['budget_remaining'],len(e['messages'])>2)
                if e['status']=='executed':b.bind(e,next(r for r in selected if r.experiment_id==e['experiment_id']).config,reg)
        best=b.get_best_so_far(selected);final=b.read(parent/'final_evaluation.json')
        assert not final['selection_uses_test'] and b.sha(parent/'model.joblib')==final['model_sha256']
        same=best.experiment_id==final['selected_experiment_id'] and best.config.to_dict()==final['selected_config']
        rows.append({'case_id':row['case_id'],'method':row['method'],'dataset':row['dataset'],'seed':row['seed'],
            'parent':str(parent.relative_to(ROOT)),'folder':str(folder.relative_to(ROOT)),'parent_results_sha256':b.sha(parent/'results.jsonl'),
            'group':case['group'],'cap_usd':cap,'old_upper_usd':row['upper_usd'],'upper_usd':used,'known_usd':float(b.spend(kept,False)),
            'old_ml_results':row['ml_results'],'ml_results':len(selected),'old_status':row['status'],
            'status':'v2_budget_stop' if cut else status,'stop_before':cut,
            'needs_extension':folder==parent and not cut and status=='budget_exhausted' and len(history)<24,
            'retained_result_ids':[r.experiment_id for r in selected],
            'retained_response_ids':[c['response_id'] for c in kept if c['status']=='response'],
            'best_cv':best.mean_cv_macro_f1,'selected_config':best.config.to_dict(),
            'test_reusable':same,'test_macro_f1':final['test_macro_f1'] if same else None,
            'source_final_sha256':b.sha(parent/'final_evaluation.json')})
    out={'policy_sha256':b.sha(ROOT/'configs/grounded_cost_policy_v2.json'),'profile_sha256':b.sha(ROOT/'artifacts/week7/model_selection_v2/profiles.json'),
         'protocol':'Replay first affordable contiguous prefix, preserve old infrastructure failures; extend only old budget stops; choose by CV only.',
         'test_previously_seen':True,'runs':rows}
    b.write_json_atomic(BASE/'analysis.json',out)
    print(json.dumps({'rows':len(rows),'cuts':[(r['case_id'],r['method'],r['ml_results']) for r in rows if r['stop_before']],
       'extensions':[(r['case_id'],r['method'],r['ml_results']) for r in rows if r['needs_extension']],
       'changed_test_selection':[(r['case_id'],r['method']) for r in rows if not r['test_reusable']]},indent=2))
    return out

if __name__=='__main__':audit()
