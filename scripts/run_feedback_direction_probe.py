"""Offline diagnosis and a budgeted one-step feedback comparison."""
import argparse
from collections import Counter
from contextlib import ExitStack
from dataclasses import replace
import fcntl
from pathlib import Path
from statistics import mean
from unittest.mock import patch

from scripts import evaluate_quality_study as cv_audit
from scripts import feedback_direction as policy
from scripts import run_feedback_v9_probe as runner
from scripts import verify_feedback_v9_probe as verifier
from scripts.attainable_target_gate import verify_hashes
from scripts.grounded_runtime.budget import spend
from scripts.grounded_suite import read, require, sha
from scripts.selection_v2.guard import quote
from src.storage import write_json_atomic

ROOT = runner.ROOT
BASE = ROOT/'artifacts/feedback_direction_probe'
V9 = runner.BASE
NEIGHBORHOOD = ROOT/'artifacts/action_neighborhood_v1'
AUDIT_SEEDS = (1103,2207)


def context_id(task):
    return f"{task['case_id']}/prefix_{task['prefix']}"


def prepare():
    path = BASE/'contract.json'
    require(not (BASE/'ledger.jsonl').exists() and not (BASE/'tasks').exists(),
            'Cannot refresh preparation after live attempts')
    old = read(V9/'contract.json')
    verify_hashes(ROOT,{**old['source_sha256'],**old['input_sha256']})
    tasks = [task for task in old['tasks'] if task['repeat']==1]
    cases = {case['case_id']:case for case in old['cases']}
    require(len(tasks)==12 and len({context_id(t) for t in tasks})==6,'Unexpected paired matrix')
    budget = read(ROOT/'configs/grounded_cost_policy_v4.json')
    selected = read(ROOT/'configs/selected_llm_holdout_v1.json')
    case_caps = {case_id:budget['groups'][case['group']]['cap_usd'] for case_id,case in cases.items()}
    contract = {**old,'version':'feedback-direction-v1','date':'2026-11-29','tasks':tasks,
                'max_attempts':1,'max_stage_api_attempts':len(tasks),'max_output_tokens':2600,'model':selected['model'],
                'profile':selected['input_profile'],'case_caps':case_caps,'stage_cap_usd':round(sum(case_caps.values()),9),
                'scope':'one paired next-action decision per context on six known development histories',
                'gate':'all six pairs measured and feedback mean audit-CV gain >0 and > blind, with at least two pairs won',
                'audit_cv_seeds':list(AUDIT_SEEDS),
                'budget_scope':'one sum of six-group v4 caps; both conditions and both prefixes share one cap per dataset',
                'selection':'all six historical v9 contexts including those without a known improvement; one call per arm/context'}
    important = [Path(__file__),ROOT/'scripts/feedback_direction.py',ROOT/'scripts/evaluate_quality_study.py',
                 ROOT/'scripts/verify_feedback_v9_probe.py',ROOT/'configs/grounded_cost_policy_v4.json',
                 ROOT/'configs/selected_llm_holdout_v1.json',V9/'contract.json',
                 ROOT/'artifacts/action_neighborhood_v2/results.json']
    contract['source_sha256'] = {**old['source_sha256'],**{str(p.relative_to(ROOT)):sha(p) for p in important}}
    neighborhood = read(ROOT/'artifacts/action_neighborhood_v2/results.json')
    grouped = {}
    for row in neighborhood['actions']:
        grouped.setdefault(row['context_id'],[]).append(row)
    context_rows = {}
    quote_totals = Counter()
    for task in tasks:
        case = cases[task['case_id']]
        data = runner.bundle(case['data_id'],case['seed'])
        require(data['data']==case['data'] and data['split']==case['split'],'Dataset or split changed')
        history = runner.history(task)
        feedback = task['arm']=='with_feedback'
        messages,schema,ctx = policy.build_request(history,data['metadata'],feedback=feedback)
        pricing = {'model':contract['model'],'max_output_tokens':contract['max_output_tokens']}
        request_quote = quote(messages,schema,pricing,contract['profile'])
        quote_totals[task['case_id']] += request_quote['reserved_usd']
        require(request_quote['reserved_usd']<=case_caps[task['case_id']],'Request is unaffordable')
        if not feedback:
            altered = [replace(r,status='success',mean_cv_macro_f1=.999,cv_scores={'macro_f1':[.999]*9}) for r in history]
            require(policy.build_request(altered,data['metadata'],feedback=False)==(messages,schema,ctx),
                    'Measured results changed blind request')
            continue
        incumbent = max((r for r in history if r.status=='success'),key=lambda r:r.mean_cv_macro_f1)
        cid = context_id(task)
        outcomes = []
        for action in grouped[cid]:
            result_path = NEIGHBORHOOD/'tasks'/action['id']/'result.json'
            result = runner.ExperimentResult.from_dict(read(result_path))
            require(result.status=='success' and abs(result.mean_cv_macro_f1-action['cv'])<1e-12,
                    'Stored neighborhood result changed')
            deltas = policy.delta_by_repeat(result,incumbent)
            outcomes.append({'action':action['id'],'family':result.config.model_id,
                             'mean_delta':mean(deltas),'positive_repeats':sum(d>policy.EPSILON for d in deltas)})
            contract['input_sha256'][str(result_path.relative_to(ROOT))] = sha(result_path)
        context_rows[cid] = {'direction':ctx['search_direction'],'neighborhood':outcomes}
    require(all(quote_totals[k]<=cap+1e-12 for k,cap in case_caps.items()),
            'Four worst-case quotes do not fit the dataset cap')
    write_json_atomic(path,contract)
    write_json_atomic(BASE/'offline.json',{'contexts':context_rows,'quoted_sum_per_case_usd':dict(quote_totals),
        'api_calls':0,'ml_fits':0,'contract_sha256':sha(path)})
    print('Offline probe prepared',len(context_rows),'contexts',len(tasks),'requests at most',
          contract['stage_cap_usd'],'USD maximum',flush=True)
    for cid,row in context_rows.items():
        improving = [a for a in row['neighborhood'] if a['mean_delta']>policy.EPSILON]
        print(cid,'switch hint',row['direction']['consider_switch'],'improving',len(improving),
              'wins all three repeats',sum(a['positive_repeats']==3 for a in improving),flush=True)


def audit_comparison(contract):
    winners=[]
    for task in contract['tasks']:
        history = runner.history(task)
        incumbent = max((r for r in history if r.status=='success'),key=lambda r:r.mean_cv_macro_f1)
        folder = BASE/'tasks'/task['id']
        decision = read(folder/'decision.json')
        candidate = runner.ExperimentResult.from_dict(read(folder/'result.json')) if decision['status']=='accepted' else None
        improved = (candidate and candidate.status=='success' and
                    candidate.mean_cv_macro_f1>incumbent.mean_cv_macro_f1+policy.EPSILON)
        selected = candidate if improved else incumbent
        ids = [('incumbent',incumbent)] if task['arm']=='with_feedback' else []
        ids.append((task['arm'],selected))
        for method,result in ids:
            winners.append({'session':{'id':context_id(task)+'/'+method,'case_id':task['case_id'],
                            'method':method,'repeat':task['prefix']},
                            'selected_config':result.config.to_dict(),'search_repeated_cv':result.mean_cv_macro_f1})
    lock = BASE/'audit_lock.json'
    if lock.exists():
        require(read(lock)['selections']==winners,'Audit selection changed')
    else:
        write_json_atomic(lock,{'selections':winners,'results_sha256':sha(BASE/'results.json')})
    with patch.object(cv_audit,'BASE',BASE):
        measured=[row for case in contract['cases'] for row in cv_audit.audit_case(case,winners,AUDIT_SEEDS)]
    pairs = []
    for cid in sorted({context_id(t) for t in contract['tasks']}):
        case_id,prefix = cid.split('/prefix_')
        scores = {r['method']:r['audit_cv'] for r in measured if r['case_id']==case_id and r['repeat']==int(prefix)}
        require(len(scores)==3,'Missing audit pair')
        pairs.append({'context':cid,**scores,
                      'paired_delta':scores['with_feedback']-scores['without_feedback']
                      if all(v is not None for v in scores.values()) else None})
    complete = all(r['paired_delta'] is not None for r in pairs)
    fb_gain = mean(r['with_feedback']-r['incumbent'] for r in pairs) if complete else None
    paired_delta = mean(r['paired_delta'] for r in pairs) if complete else None
    won = sum(r['paired_delta'] is not None and r['paired_delta']>policy.EPSILON for r in pairs)
    outcome = read(BASE/'results.json')
    all_measured = all(s['successful_ml']==6 for s in outcome['summary'].values())
    write_json_atomic(BASE/'comparison.json',{'pairs':pairs,'measurements':measured,'complete':complete,
        'mean_feedback_gain':fb_gain,'mean_paired_delta':paired_delta,'feedback_pair_wins':won,
        'gate_passed':complete and all_measured and fb_gain>policy.EPSILON and paired_delta>policy.EPSILON and won>=2,
        'locked_choices_sha256':sha(lock),'test_access':False})


def run(stage,live):
    contract = read(BASE/'contract.json')
    verify_hashes(ROOT,{**contract['source_sha256'],**contract['input_sha256']})
    with (BASE/'.lock').open('a') as lock, ExitStack() as stack:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        stack.enter_context(patch.multiple(runner,BASE=BASE,PARENT=V9,policy=policy,freeze=lambda:contract))
        if stage=='call':
            require(live,'Explicit live run is required')
            runner.calls(contract)
        else:
            require(all((BASE/'tasks'/t['id']/'decision.json').exists() for t in contract['tasks']),
                    'The matrix has missing decisions')
            for case in contract['cases']:
                data=runner.bundle(case['data_id'],case['seed'])
                for task in contract['tasks']:
                    if task['case_id']==case['case_id']:
                        runner.measure(task,contract,data)
            runner.report(contract)
            verifier.main()
            audit_comparison(contract)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('stage',choices=['prepare','call','evaluate'])
    parser.add_argument('--live',action='store_true')
    args=parser.parse_args()
    if args.stage=='prepare':
        prepare()
    else:
        run(args.stage,args.live)
