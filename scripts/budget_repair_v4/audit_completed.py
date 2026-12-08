"""Offline replay of actual prompts, validated actions, cached ML and USD.

No model API, no fitting, no test-set evaluation. Keep the study sources frozen.
"""
import argparse
import hashlib
from pathlib import Path
from collections import Counter
from scripts.budget_repair_v4 import completion as cp,study,analysis
from scripts.grounded_suite import read,sha,require,validate_result_context
from scripts.prepare_budget_witness_v3 import signature
from scripts.verify_published_targets import split_fingerprint
from scripts.quality_study_v1.repeated import aggregate
from scripts.planning_v7 import decision as normal
from scripts.planning_v7_repair import decision as repair
from scripts.run_budget_calibration import read_rows
from src.schemas import ExperimentResult
from src.storage import write_json_atomic


def main(role):
    c,a=cp.contract();counts=Counter();sources={};response_ids=set();resumptions=[]
    cases=[x for x in c['cases'] if role=='all' or x['role']==role]
    for case in cases:
        folder=cp.effective_folder(case,a);s=read(folder/'state.json');receipt=read(folder/'complete.json')
        require(receipt['state_sha256']==sha(folder/'state.json'),'State receipt mismatch')
        if case['role']=='confirmation':require(receipt['frozen_caps_sha256']==sha(cp.BASE/'frozen_caps.json'),'Confirmation preceded caps')
        ledger=read_rows(folder/'ledger.jsonl');analysis.trajectory(s,ledger,c)
        require(all(r['status']=='response' for r in ledger),'Unresolved usage')
        for row in ledger:
            require(row['response_id'] not in response_ids,'A paid response counted twice')
            response_ids.add(row['response_id'])
        b=study.bundle(case['data_id'],case['seed']);history=[ExperimentResult.from_dict(s['results'][0])];executed=[]
        require(history[0].mean_cv_macro_f1==case['baseline_score'],'Baseline differs')
        for index,e in enumerate(s['events']):
            is_repair=index>=s.get('event_prefix_count',float('inf'));policy=repair if is_repair else normal
            earlier=s['events'][s.get('event_prefix_count',0) if is_repair else 0:index]
            attempts=[p for p in earlier if p['turn']==e['turn']]
            plans=[{'experiment_id':p['experiment_id'],**{k:p['decision'][k] for k in ('hypothesis','expected_outcome','reflection','next_plan')}} for p in executed]
            messages,schema,supplied=policy.build_request(history,b['metadata'],feedback=True,previous_plans=plans,
                validation_errors=[p['error'] for p in attempts if 'error' in p])
            require(e['messages']==messages and e['schema']==schema and e['supplied']==supplied,'Request not derived from declared history')
            counts['request_contexts_rebuilt']+=1
            if e['status']!='executed':continue
            cfg,decision,audit=policy.validate_response(e['raw_response'],e['schema'],e['supplied'],history,
                dataset=f"openml_{case['data_id']}",seed=case['seed'],experiment_id=e['experiment_id'])
            result=ExperimentResult.from_dict(s['results'][len(history)])
            require(cfg==result.config and cfg.to_dict()==e['config'] and decision==e['decision'] and audit==e['audit'],'Validated action differs')
            key=hashlib.sha256(signature(cfg).encode()).hexdigest();parts=[]
            for tag,folds in b['foldsets'].items():
                path=study.BASE/'cache'/case['id']/f'{key}_{tag}.json';raw=read(path)
                require(read(path.with_suffix('.receipt.json'))=={'sha256':sha(path),'folds':split_fingerprint(folds)},'ML receipt differs')
                require(signature(raw['config'])==signature(cfg),'Wrong ML configuration')
                validate_result_context(raw,case['data_id'],case['seed'],{'cv_folds':folds})
                parts.append(ExperimentResult.from_dict(raw));sources[str(path.relative_to(study.ROOT))]=sha(path)
                counts['three_fold_blocks']+=1
            expected=aggregate(cfg,parts,sum(p.elapsed_seconds for p in parts)).to_dict();actual=result.to_dict()
            require(all(actual[k]==v for k,v in expected.items() if k!='timestamp'),'Aggregate differs')
            history.append(result);executed.append(e);counts['executed_actions']+=1;counts['ml_'+result.status]+=1
        require(len(history)==len(s['results']),'Unbound ML results')
        for p in (folder/'state.json',folder/'ledger.jsonl',folder/'complete.json'):sources[str(p.relative_to(study.ROOT))]=sha(p)
        counts['sessions']+=1;counts['paid_requests']+=len(ledger);counts['baseline_results']+=1
        print(case['id'],len(history),s['status'],'verified',flush=True)
    for origin in a['calibration_resumptions']:
        id=origin['case_id'];old=study.BASE/'sessions'/id;new=cp.BASE/'sessions'/id
        s=read(old/'state.json');ns=read(new/'state.json');lr=read_rows(old/'ledger.jsonl');nr=read_rows(new/'ledger.jsonl')
        require(sha(old/'state.json')==origin['original_state_sha256'] and sha(old/'ledger.jsonl')==origin['original_ledger_sha256'],'Original overwritten')
        require(ns['results'][:23]==s['results'] and ns['events'][:len(s['events'])-1]==s['events'][:-1] and nr[:len(lr)]==lr,'Paid prefix changed')
        resumptions.append({'case':id,'new_requests':len(nr)-len(lr),'original_preserved':True})
    write_json_atomic(cp.BASE/f'audit_{role}.json',{'status':'verified','counts':dict(counts),'resumptions':resumptions,
        'source_sha256':sources,'auditor_sha256':sha(Path(__file__)),'api_calls':0,'new_ml_fits':0,'test_evaluated':False})
    print(dict(counts))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--role',choices=['calibration','confirmation','all'],default='all');main(p.parse_args().role)
