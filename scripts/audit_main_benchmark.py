"""Read-only audit and predeclared qualitative sample extraction for final benchmark."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts import main_benchmark as b
from scripts.grounded_runtime_v4 import decision
from src.proposers.no_feedback import build_blind_messages
from src.registry import get_registry
from scripts.main_benchmark_tpe_cached import primary_folder, BASE as TPE_BASE


def main(partial=False):
    contract=b.read(b.BASE/'contract.json');plan=contract['plan'];reg=get_registry()
    for name,digest in contract['sources'].items():
        if b.sha(ROOT/name)!=digest or b.sha(b.BASE/'source_archive'/name)!=digest:
            raise ValueError('Source changed: '+name)
    ledger=b.read_rows(b.BASE/'ledger.jsonl')
    tpe_contract=b.read(TPE_BASE/'contract.json')
    for name,digest in tpe_contract['sources'].items():
        if b.sha(ROOT/name)!=digest or b.sha(TPE_BASE/'source_archive'/name)!=digest:raise ValueError('TPE source changed')
    terminal={cid+':'+m for cid in plan['case_ids'] for m in plan['methods']
              if (primary_folder(cid,m)/'summary.json').exists() and b.read(primary_folder(cid,m)/'summary.json')['status'] in b.TERMINAL}
    if partial:ledger=[r for r in ledger if r['session'] in terminal]
    from scripts.main_benchmark_recovery import dispositions
    closed={r['session']:r for r in dispositions() if not partial or r['session'] in terminal}
    for row in ledger:
        if row['status']=='unknown':
            if row['session'] not in closed or row['reserved_usd']!=closed[row['session']]['reserved_usd']:
                raise ValueError('Unreconciled API request')
        elif row['status']!='response':raise ValueError('Invalid API status')
    by_response={r['response_id']:r for r in ledger if r['status']=='response'}
    if len(by_response)!=sum(r['status']=='response' for r in ledger):raise ValueError('Repeated response ID')
    claims=executed=local_count=blind_checked=accounted=test_count=cache_hits=0;failures=[];samples=[];missing=[];all_response_ids=set()
    for cid in plan['case_ids']:
        bundle=b.runtime.load_case(cid)
        for method in plan['methods']:
            folder=primary_folder(cid,method)
            if partial and cid+':'+method not in terminal:continue
            manifest=b.read(folder/'session.json');accounted+=1
            if manifest['status'] not in b.TERMINAL:raise ValueError('Unfinished session')
            if manifest['contract']['sources']!=(tpe_contract if method=='optuna_tpe' else contract)['sources']:raise ValueError('Session source differs')
            results=[b.ExperimentResult.from_dict(r) for r in b.read_rows(folder/'results.jsonl')]
            if b.read(folder/'committed.json')['sha256']!=b.sha(folder/'results.jsonl'):raise ValueError('Results changed')
            if results[0].to_dict()!=bundle.baseline.to_dict():raise ValueError('Baseline differs')
            for r in results:
                b.runner.suite.validate_result_context(r.to_dict(),int(bundle.case['request']['dataset'].removeprefix('openml_')),
                    bundle.case['request']['seed'],{'cv_folds':bundle.folds})
            if not partial or (folder/'final_evaluation.json').exists():
                best=b.get_best_so_far(results);final=b.read(folder/'final_evaluation.json')
                if final['selected_experiment_id']!=best.experiment_id or final['selection_uses_test']:
                    raise ValueError('Final selection differs from CV incumbent')
                if final['results_sha256']!=b.sha(folder/'results.jsonl'):raise ValueError('Test evaluated different results')
                if final['status']=='success' and final['model_sha256']!=b.sha(folder/'model.joblib'):raise ValueError('Final model changed')
                test_count+=1
            if method in b.LOCAL:
                events=b.read(folder/'local_journal.json')
                if method=='optuna_tpe':
                    from scripts.main_benchmark_tpe_cached import CachedTPEAgent
                    with TemporaryDirectory() as td:
                        target=Path(td);b.write_json_atomic(target/'local_journal.json',events)
                        CachedTPEAgent(bundle).on_session_resume(target,results)
                for e in events:
                    if e['status']=='cached_duplicate':
                        prior=next((r for r in results[:e['turn']] if r.experiment_id==e['cached_from']),None)
                        if prior is None or prior.mean_cv_macro_f1!=e['cached_cv'] or prior.status!=e['cached_status'] or prior.config.signature()!=b.decode_config(e['proposed_config'],reg).signature():raise ValueError('Invalid cached TPE feedback')
                        cache_hits+=1
                for r in results:
                    matches=[e for e in events if e['experiment_id']==r.experiment_id and e['status']=='executed']
                    if len(matches)!=1:raise ValueError('Missing/duplicate local execution')
                    b.bind(matches[0],r.config,reg,initial=r is results[0]);local_count+=1
                continue
            entries=b.read_rows(folder/'decisions.jsonl');by_id={r.experiment_id:r for r in results}
            for i,e in enumerate(entries):
                if e.get('source')!='llm':continue
                rid=e.get('response_id')
                if rid:
                    if rid in all_response_ids:raise ValueError('Response counted twice')
                    all_response_ids.add(rid);call=by_response[rid]
                    if call['session']!=cid+':'+method or call['model']!=e['llm_model']:raise ValueError('API attribution mismatch')
                    if call['prompt_tokens']!=e['prompt_tokens'] or call['completion_tokens']!=e['completion_tokens']:raise ValueError('Usage mismatch')
                elif e['status']!='api_failed':raise ValueError('Missing paid response identity')
                history=[by_id[k] for k in e['history_ids']]
                if method=='llm_no_feedback':
                    expected=build_blind_messages((folder/'system_prompt.txt').read_text(),b.read(folder/'dataset_summary.json'),
                        history,e['budget_remaining'],len(e['messages'])>2)
                    if e['messages']!=expected or e['response_schema']!=b.read(folder/'response_schema.json'):
                        raise ValueError('Blind allowlist changed')
                    blind_checked+=1
                else:
                    memory=decision.build_memory(history,entries[:i],e['budget_remaining'],reg)
                    if memory!=json.loads(e['messages'][1]['content'].split('\n',1)[1])['memory']:raise ValueError('Memory mismatch')
                    if e['response_schema']!=decision.constrain_evidence_schema(decision.build_response_schema(reg),memory):
                        raise ValueError('Evidence schema mismatch')
                    if e['status']=='executed':
                        verdict=decision.validate_evidence(e['decision'],memory)
                        if verdict!=e['evidence_validation']:raise ValueError('Evidence audit differs')
                        claims+=verdict['claims_checked']
                if e['status']=='executed':
                    b.bind(e,by_id[e['experiment_id']].config,reg);executed+=1
                elif rid:
                    failures.append({'case_id':cid,'method':method,'decision_id':e['decision_id'],
                                     'status':e['status'],'reason':e.get('error',e.get('rejection_reason'))})
            rows=[r for r in ledger if r['session']==cid+':'+method]
            cap=b.read(ROOT/plan['policy_path'])['groups'][bundle.case['group']]['cap_usd']
            if b.spend(rows)>b.amount(cap):raise ValueError('Case cap exceeded')
            # Fixed rubric sample, without selecting by favorable LLM outcomes.
            selected={}
            for slot in (2,10,20):
                if len(results)>=slot:selected.setdefault(slot,[]).append('fixed_slot')
                else:missing.append({'case_id':cid,'method':method,'slot':slot,'reason':manifest['status']})
            for kind in ('after_non_improvement','after_ml_failure'):
                for slot in range(3,len(results)+1):
                    last=results[slot-2];old=b.get_best_so_far(results[:slot-2])
                    match=(last.status!='success') if kind=='after_ml_failure' else (last.status=='success' and last.mean_cv_macro_f1<=old.mean_cv_macro_f1)
                    if match:selected.setdefault(slot,[]).append(kind);break
            for slot,why in sorted(selected.items()):
                result=results[slot-1]
                e=next(e for e in entries if e.get('experiment_id')==result.experiment_id and e['status']=='executed')
                previous=next((p for p in entries if p.get('experiment_id')==results[slot-2].experiment_id and p.get('decision')),None)
                following=next((p for p in entries if p.get('experiment_id')==(results[slot].experiment_id if slot<len(results) else None) and p.get('decision')),None)
                samples.append({'sample_id':cid+':'+method+':'+str(slot),'case_id':cid,'method':method,'slot':slot,'selection':why,
                    'decision_id':e['decision_id'],'experiment_id':result.experiment_id,'decision':e['decision'],
                    'config':result.config.to_dict(),'available_context':e['messages'][1]['content'],
                    'previous_decision':previous.get('decision') if previous else None,
                    'following_decision':following.get('decision') if following else None,
                    'result_cv':result.mean_cv_macro_f1,'incumbent_before':b.get_best_so_far(results[:slot-1]).mean_cv_macro_f1,
                    'reasoning_log':str((folder/'decisions.jsonl').relative_to(ROOT))})
    if all_response_ids!=set(by_response):raise ValueError('Unattributed API calls')
    verification={'complete':accounted==45 and test_count==45,'test_evaluations_verified':test_count,'accounted_sessions':accounted,'normally_terminated_sessions':accounted-len(closed),'claims_verified':claims,'llm_executions_verified':executed,
                  'cached_tpe_feedback_verified':cache_hits,'local_results_verified':local_count,'blind_requests_checked':blind_checked,
                  'api_responses':len(by_response),'unknown_reserved_attempts':len(ledger)-len(by_response),'infrastructure_closed_sessions':list(closed),'all_case_caps_respected':True,'source_archive_verified':True,
                  'full_free_text_reasoning_verified':False,'rejected_outputs':failures,
                  'sample_count':len(samples),'missing_fixed_samples':missing}
    b.write_json_atomic(b.BASE/('verification_partial.json' if partial else 'verification.json'),verification)
    b.write_json_atomic(b.BASE/('reasoning_samples_partial.json' if partial else 'reasoning_samples.json'),samples)
    print(json.dumps({k:v for k,v in verification.items() if k not in ('rejected_outputs','missing_fixed_samples')},indent=2))


if __name__=='__main__':
    from scripts.main_benchmark_recovery import reporting_mode
    reporting_mode()
    main(partial='--partial' in sys.argv)
