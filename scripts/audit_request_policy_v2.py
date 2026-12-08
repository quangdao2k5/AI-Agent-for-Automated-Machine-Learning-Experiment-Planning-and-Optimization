"""Offline verification and export for the staged request-budget study."""
import argparse,hashlib,json,math,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_request_policy_study_v2 import OUT
from scripts.recover_request_policy_validation import session_path,verify_recovery
from scripts.run_budget_calibration import read_rows
from scripts.continue_budget_calibration import bounded_costs
from scripts.request_policy_core import classify,VERSION,replay_cap,meets_quality,select_cap
from scripts.policy_json_adapter import parse_wire
from src.registry import get_registry
from src.llm.integrity import decode_config
from src.llm.memory import validate_evidence
from src.validator import validate_config,normalize_config
from src.storage import write_json_atomic


def audit(export=False):
    verify_recovery()
    contract=json.loads((OUT/'contract.json').read_text());config=contract['config']
    for name,digest in contract['sources'].items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,name
    for name,digest in json.loads((OUT/'prepared_integrity.json').read_text()).items():
        assert hashlib.sha256((OUT/name).read_bytes()).hexdigest()==digest,name
    tasks=json.loads((OUT/'tasks.json').read_text());ledger=read_rows(OUT/'ledger.jsonl');price=config['model']
    reserve=(price['input']*price['context']+price['output']*config['max_output_tokens'])/1e6
    ids=set()
    for call in ledger:
        assert call['model']==price['id']
        assert math.isclose(call['reserved_usd'],reserve,abs_tol=1e-12)
        if call['status']=='response':
            assert 0<=call['cached_tokens']<=call['prompt_tokens']
            upper=(call['prompt_tokens']*price['input']+call['completion_tokens']*price['output'])/1e6
            actual=upper-call['cached_tokens']*(price['input']-price['cached'])/1e6
            assert math.isclose(upper,call['upper_cost_usd'],abs_tol=1e-12)
            assert math.isclose(actual,call['cost_usd'],abs_tol=1e-12)
            assert upper<=reserve
            assert call['response_id'] not in ids;ids.add(call['response_id'])
    reg=get_registry();sessions=[];claims=0
    for task in tasks:
        ref=json.loads((OUT/task['reference_file']).read_text())
        assert classify(task['request'],ref['metadata'])==task['group']
        path=session_path(task,config)
        if not (path/'summary.json').exists():continue
        row=json.loads((path/'summary.json').read_text());results=read_rows(path/'results.jsonl');entries=read_rows(path/'decisions.jsonl')
        assert json.loads((path/'data_manifest.json').read_text())['data_sha256']==ref['data_sha256']
        assert math.isclose(row['initial_cv'],ref['baseline_cv'],abs_tol=1e-12)
        assert row['slots']==len(results)
        assert row['best_cv']==max(r['mean_cv_macro_f1'] for r in results if r['status']=='success')
        calls=[c for c in ledger if c['session']==row['session']]
        assert math.isclose(row['cost_usd'],bounded_costs(calls),abs_tol=1e-12)
        for r in results:
            if not r['config']:continue
            conf=decode_config(r['config'],reg);assert validate_config(conf,reg).is_valid
            matching=[e for e in entries if e.get('status')=='executed' and e.get('experiment_id')==r['experiment_id']]
            assert len(matching)==1;e=matching[0]
            assert e['outcome']['mean_cv_macro_f1']==r['mean_cv_macro_f1']
            if e.get('source')=='llm':
                parsed=parse_wire(e['raw_response'],conf.dataset,conf.seed,decision_version=2)
                assert parsed.parse_error is None
                assert normalize_config(parsed.config,reg).signature()==normalize_config(conf,reg).signature()
                mem=json.loads(e['messages'][1]['content'].split('\n',1)[1])['memory']
                claims+=validate_evidence(e['decision'],mem)['claims_checked']
                assert normalize_config(decode_config(e['proposed_config'],reg),reg).signature()==normalize_config(conf,reg).signature()
                assert any(c.get('response_id')==e['response_id'] for c in calls)
        sessions.append({'partition':task['partition'],'group':task['group'],**row})
    upper=bounded_costs(ledger,conservative=True);assert upper<=config['total_cap_usd']+1e-12
    report={'verified_sessions':len(sessions),'sessions_by_partition':{p:sum(r['partition']==p for r in sessions) for p in ('gate','train','validation')},
            'successful_ml':sum(r['successful_ml'] for r in sessions),'claims_checked':claims,
            'api_attempts':len(ledger),'known_cost_usd':bounded_costs(ledger),'conservative_usd':upper,
            'unknown_attempts':sum(c['status']!='response' for c in ledger),'total_cap_usd':config['total_cap_usd'],'prior_conservative_usd':config['prior_study_conservative_usd'],
            'combined_conservative_usd':upper+config['prior_study_conservative_usd'],
            'rubric_scored':False,'main_benchmark_run':False,'test_evaluated':False}
    write_json_atomic(OUT/'verification.json',report)
    if export:
        assert json.loads((OUT/'quality_gate.json').read_text())['passed']
        assert json.loads((OUT/'training_quality_gate.json').read_text())['passed']
        selected=json.loads((OUT/'selected_caps.json').read_text());validated=json.loads((OUT/'validated_policy.json').read_text())
        assert report['sessions_by_partition']['train']==36
        # Recompute every training replay; cap choice cannot use validation outcomes.
        rebuilt=[]
        for task in tasks:
            if task['partition']!='train':continue
            path=session_path(task,config);row=json.loads((path/'summary.json').read_text());ref=json.loads((OUT/task['reference_file']).read_text())
            for cap in config['candidate_caps_usd']:
                r=replay_cap(read_rows(path/'results.jsonl'),read_rows(path/'decisions.jsonl'),[c for c in ledger if c['session']==row['session']],cap)
                rebuilt.append({'group':task['group'],'cap_usd':cap,'usable':r is not None,
                                'quality_met':r is not None and r['successful_ml']>=2 and meets_quality(r['best_cv'],task['request'],ref['reference_cv'],config['maximize_reference_tolerance'])})
        for group,cap in selected['groups'].items():
            assert cap==select_cap([r for r in rebuilt if r['group']==group],config['candidate_caps_usd'],config['required_group_success_rate'])
        assert len(validated['outcomes'])==18
        for task in tasks:
            if task['partition']!='validation':continue
            outcome=next(r for r in validated['outcomes'] if r['task']==task['case']['id'])
            cap=selected['groups'][task['group']]
            if cap is None:assert outcome['status']=='no_training_cap';continue
            path=session_path(task,config);row=json.loads((path/'summary.json').read_text());ref=json.loads((OUT/task['reference_file']).read_text())
            assert outcome['quality_met']==(row['successful_ml']>=2 and meets_quality(row['best_cv'],task['request'],ref['reference_cv'],config['maximize_reference_tolerance']))
            calls=[c for c in ledger if c['session']==row['session']]
            assert bounded_costs(calls,conservative=True)<=cap+1e-12
        for group,row in validated['groups'].items():
            observations=[r for r in validated['outcomes'] if r['group']==group]
            assert len(observations)==3
            rate=sum(r['quality_met'] for r in observations)/3
            assert row['validated_cap_usd']==(selected['groups'][group] if rate>=config['required_group_success_rate'] else None)
        metas=[json.loads((OUT/t['reference_file']).read_text())['metadata'] for t in tasks if t['partition']!='gate']
        bounds={k:[min(m[k] for m in metas),max(m[k] for m in metas)] for k in ('n_samples','n_features','minority_fraction','missing_fraction')}
        policy={'status':'validated_pilot','version':config['version'],'classifier_version':VERSION,'model':price['id'],
                'max_ml_slots':config['max_ml_slots'],'metadata_bounds':bounds,'groups':validated['groups'],
                'reference':'validated_policy.json','limitations':'Small synthetic sample, not a success guarantee; no cap for unsupported/failed groups.'}
        write_json_atomic(OUT/'policy.json',policy)
    print(json.dumps(report,indent=2))
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--export',action='store_true');audit(p.parse_args().export)
