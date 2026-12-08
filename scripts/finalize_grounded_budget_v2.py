"""Finite pilot: frozen calibration selection, USD policy, then held-out validation.
No changes to the frozen v4 Agent, targets, folds, or historical runs.
"""
import argparse
from contextlib import ExitStack
from decimal import Decimal, ROUND_CEILING
import fcntl
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.grounded_runtime_v4 import runtime,decision
from scripts.grounded_runtime.budget import spend,prior_spend,amount
from scripts.grounded_suite import read,sha
from scripts.run_budget_calibration import read_rows
from scripts.run_grounded_stage import OfflineClient
from src.llm.payload import factor_schema
from src.proposer import ProposerBudgetExhausted,ProposerFatalError
from src.schemas import ExperimentResult
from src.registry import get_registry
from src.storage import write_json_atomic

BASE=ROOT/'artifacts/week7/grounded_budget_final_v2'
PLAN=ROOT/'configs/grounded_budget_completion_v2.json'
POLICY=ROOT/'configs/grounded_cost_policy_v1.json'
TERMINAL={'completed','target_met','budget_exhausted','invalid_output_stop'}


def reservation(config):
    s=config['model']
    return (amount(s['context'])*amount(s['input'])+amount(config['max_output_tokens'])*amount(s['output']))/Decimal(1000000)


class CappedClient(runtime.StageClient):
    def __init__(self,*args,case_cap=None,**kwargs):
        super().__init__(*args,**kwargs);self.case_cap=case_cap
        self._client=self._client.with_options(timeout=self.config['api_timeout_seconds'])
    def settings(self):
        return {**super().settings(),'case_cap_usd':self.case_cap,'api_timeout_seconds':self.config['api_timeout_seconds'],'admission_version':'utf8-envelope-v1',
                'max_serialized_payload_bytes':50000,'input_token_admission_bound':58192}
    def chat(self,messages,temperature=None,response_schema=None):
        wire=json.dumps({'messages':messages,'schema':factor_schema(response_schema)},ensure_ascii=False).encode()
        if len(wire)>50000:raise ProposerFatalError('Payload exceeds verified admission envelope; no API call')
        rows=[r for r in read_rows(self.ledger) if r['session']==self.session]
        if self.case_cap is not None and spend(rows)+reservation(self.config)>amount(self.case_cap):
            raise ProposerBudgetExhausted('case_usd_cap_before_transport')
        return super().chat(messages,temperature,response_schema)


def sources():
    return {**runtime.source_hashes(),str(PLAN.relative_to(ROOT)):sha(PLAN),
            'scripts/finalize_grounded_budget_v2.py':sha(ROOT/'scripts/finalize_grounded_budget_v2.py')}


def stage_config(stage):
    plan=read(PLAN);config=plan['execution'].copy()
    config['prior_ledgers']=list(plan['prior_ledgers'])
    if stage=='validation':
        ledger=BASE/'calibration/ledger.jsonl'
        config['prior_ledgers'].append({'path':str(ledger.relative_to(ROOT)),'sha256':sha(ledger)})
    config['stage_cap_usd']=plan['stage_caps_usd'][stage]
    config['allowed_case_ids']=plan[stage+'_ids']
    return config


def stage_summary(stage,config):
    out=BASE/stage;rows=read_rows(out/'ledger.jsonl')
    total=prior_spend(ROOT,config)+spend(rows)
    report={'stage':stage,'sessions':[read(p) for p in sorted((out/'live').glob('*/summary.json'))],
            'api_calls':len(rows),'known_usd':float(spend(rows,False)),'upper_usd':float(spend(rows)),
            'study_upper_usd':float(total),'study_remaining_usd':float(amount(5)-total)}
    write_json_atomic(out/'summary.json',report);return report


def execute(stage,live=False):
    config=stage_config(stage);out=BASE/stage;out.mkdir(parents=True,exist_ok=True)
    policy=read(POLICY) if stage=='validation' else None
    if policy:
        if policy['plan_sha256']!=sha(PLAN):raise ValueError('Plan changed after policy freeze')
        for path,digest in policy['calibration_artifact_hashes'].items():
            if sha(ROOT/path)!=digest:raise ValueError('Calibration changed after freeze')
    with ExitStack() as stack:
        for path in [(ROOT/r['path']).parent/'.lock' for r in config['prior_ledgers']]+[out/'.lock']:
            f=stack.enter_context(path.open('a'));fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        bundles=[runtime.load_case(cid) for cid in config['allowed_case_ids']]
        for b in bundles:
            if b.case['request']['role']!=stage:raise ValueError('Wrong dataset role')
            a=runtime.make_agent(b,OfflineClient());wire=json.dumps(a._build_messages([b.baseline],23))
            if any(s in wire for s in ('witness_config','reference_cv','result_file')):raise ValueError('Reference leak')
        write_json_atomic(out/'preflight.json',{'cases':[b.case['request']['request_id'] for b in bundles],
            'role':stage,'prior_upper_usd':float(prior_spend(ROOT,config)),'new_api_calls':0})
        if not live:print('Offline preflight passed:',stage,len(bundles));return
        if (out/'STOP').exists():raise ValueError('STOP exists; review first')
        frozen={'config':config,'sources':sources(),'policy_sha256':sha(POLICY) if policy else None}
        contract=out/'live_contract.json'
        if contract.exists():
            if read(contract)!=frozen:raise ValueError('Frozen stage contract changed')
        else:
            write_json_atomic(contract,frozen)
            for name in frozen['sources']:
                p=out/'source_archive'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/name).read_bytes())
        # Each session is finished before starting the next; no repeated already-complete calls.
        for bundle in bundles:
            cid=bundle.case['request']['request_id'];folder=out/'live'/cid
            prior=read(folder/'session.json') if (folder/'session.json').exists() else None
            if prior and prior['status'] in TERMINAL:continue
            cap=policy['groups'][bundle.case['group']]['cap_usd'] if policy else None
            client=CappedClient(ROOT,config,out/'ledger.jsonl',cid,case_cap=cap)
            result=runtime.run_case(bundle,client,folder,config,resume=prior is not None)
            report=stage_summary(stage,config)
            print(json.dumps({'case_finished':result,'stage_known_usd':report['known_usd'],
                              'study_upper_usd':report['study_upper_usd']}),flush=True)
            # A legitimate per-case ceiling is a final result, not a stage failure.
            if result['status']=='invalid_output_stop':
                write_json_atomic(out/'review_needed.json',{'case_id':cid,'reason':'two invalid proposals; inspect before resuming'})
                return
            if result['status']=='budget_exhausted' and cap is None:return
        stage_summary(stage,config)


def analyze_folder(folder,ledger):
    case=read(folder/'session.json')['contract']['case'];r=case['request']
    results=read_rows(folder/'results.jsonl');entries=read_rows(folder/'decisions.jsonl')
    if read(folder/'committed.json')['sha256']!=sha(folder/'results.jsonl'):raise ValueError('Result hash changed')
    by_id={e['experiment_id']:e for e in results};by_response={e['response_id']:e for e in entries if e.get('response_id')}
    calls=[e for e in ledger if e['session']==r['request_id']]
    best=r['baseline_cv'];curve=[{'calls':0,'upper_usd':0.,'known_usd':0.,'best_cv':best}]
    first_hit=None
    for i,call in enumerate(calls,1):
        entry=by_response.get(call.get('response_id'),{});res=by_id.get(entry.get('experiment_id'))
        if res and res['status']=='success':best=max(best,res['mean_cv_macro_f1'])
        point={'calls':i,'upper_usd':float(spend(calls[:i])),'known_usd':float(spend(calls[:i],False)),'best_cv':best}
        curve.append(point)
        if r['objective']=='reach_target' and first_hit is None and best>=r['target_cv']:first_hit=point
    summary=read(folder/'summary.json') if (folder/'summary.json').exists() else {'status':read(folder/'session.json')['status'],'best_cv':best}
    if abs(best-summary['best_cv'])>1e-12:raise ValueError('Best mismatch')
    if first_hit and first_hit['calls']!=len(calls):raise ValueError('Extra calls after target')
    return {'case_id':r['request_id'],'dataset':r['dataset'],'seed':r['seed'],'group':case['group'],
            'role':r['role'],'objective':r['objective'],'target_cv':r.get('target_cv'),'baseline_cv':r['baseline_cv'],
            'status':summary['status'],'censored':summary['status']=='interrupted','best_cv':best,'gain_cv':best-r['baseline_cv'],
            'target_met':first_hit is not None,'first_hit':first_hit,'curve':curve,
            'known_usd':float(spend(calls,False)),'upper_usd':float(spend(calls)),
            'api_calls':len(calls),'new_ml_runs':len(results)-1,
            'successful_ml_runs':sum(e['status']=='success' for e in results[1:]),
            'folder':str(folder.relative_to(ROOT))}


def audit_stage(out, *, write=True):
    contract=read(out/'live_contract.json')
    for name,digest in contract['sources'].items():
        if sha(ROOT/name)!=digest or sha(out/'source_archive'/name)!=digest:raise ValueError('Source changed: '+name)
    ledger=read_rows(out/'ledger.jsonl');rows=[];count=claims=0;reg=get_registry()
    if any(r['status'] not in ('response','unknown') for r in ledger):raise ValueError('Unexpected ledger status')
    for folder in sorted((out/'live').iterdir()):
        if not folder.is_dir():continue
        rows.append(analyze_folder(folder,ledger))
        by_id={r.experiment_id:r for r in map(ExperimentResult.from_dict,read_rows(folder/'results.jsonl'))}
        entries=read_rows(folder/'decisions.jsonl')
        for i,e in enumerate(entries):
            if e.get('source')!='llm':continue
            history=[by_id[k] for k in e['history_ids']]
            memory=decision.build_memory(history,entries[:i],e['budget_remaining'],reg)
            if memory!=json.loads(e['messages'][1]['content'].split('\n',1)[1])['memory']:raise ValueError('Memory mismatch')
            if decision.constrain_evidence_schema(decision.build_response_schema(reg),memory)!=e['response_schema']:raise ValueError('Schema mismatch')
            if e['status']=='executed':
                checked=decision.validate_evidence(e['decision'],memory)
                if checked!=e['evidence_validation']:raise ValueError('Evidence mismatch')
                runtime.validate_bound_decision(e,by_id[e['experiment_id']].config,reg);claims+=checked['claims_checked']
            count+=1
    audit={'cases':rows,'api_calls':len(ledger),'decisions_audited':count,'claims_checked':claims,
           'unknown_attempts':sum(r['status']=='unknown' for r in ledger),'known_usd':float(spend(ledger,False)),'upper_usd':float(spend(ledger)),
           'full_prose_semantics_verified':False,'source_archive_verified':True}
    if write:write_json_atomic(out/'analysis.json',audit)
    return audit


def derive_policy(rows,plan):
    if any(r['role']!='calibration' for r in rows):raise ValueError('Validation must not fit caps')
    groups={}
    reserve=reservation(plan['execution'])
    for group in sorted({r['group'] for r in rows}):
        members=[r for r in rows if r['group']==group];required=[]
        for r in members:
            if r['objective']=='reach_target':
                point=r['first_hit'] or r['curve'][-1]
                kind='first_target' if r['first_hit'] else 'censored_full_horizon_not_a_guarantee'
            elif r.get('censored'):
                point=r['curve'][-1];kind='interrupted_full_conservative_cost_not_95pct'
            else:
                threshold=r['baseline_cv']+plan['maximize_gain_retained']*r['gain_cv']
                point=next(p for p in r['curve'] if p['best_cv']>=threshold-1e-12)
                kind='first_95pct_observed_gain'
            required.append({'case_id':r['case_id'],'basis':kind,'needed_upper_usd':point['upper_usd'],
                             'calls':point['calls'],'gain_cv':r['gain_cv'],'target_met':r['target_met']})
        cap=(max(amount(e['needed_upper_usd']) for e in required)+reserve).quantize(Decimal('.01'),rounding=ROUND_CEILING)
        groups[group]={'cap_usd':float(cap),'calibration_cases':len(members),
                       'calibration_datasets':sorted({r['dataset'] for r in members}),
                       'reserve_margin_usd':float(reserve),'evidence':required}
    if len(groups)!=6:raise ValueError('Six groups required')
    return groups


def freeze():
    if POLICY.exists():raise ValueError('Policy already frozen; cannot retune after validation')
    plan=read(PLAN);old=ROOT/'artifacts/week7/grounded_stage3_v4'
    old_rows=audit_stage(old,write=False)['cases'];new=audit_stage(BASE/'calibration')['cases']
    if {r['case_id'] for r in new}!=set(plan['calibration_ids']):raise ValueError('Missing calibration cases')
    if any(r['status'] not in TERMINAL for r in old_rows+new):raise ValueError('Unfinished calibration')
    interrupted_out=ROOT/plan['reuse_interrupted_calibration']
    reused=audit_stage(interrupted_out,write=False)['cases']
    rows=old_rows+reused+new;groups=derive_policy(rows,plan)
    artifacts=[old/'ledger.jsonl',interrupted_out/'ledger.jsonl',BASE/'calibration/ledger.jsonl']
    artifacts += [ROOT/r['folder']/n for r in rows for n in ('results.jsonl','decisions.jsonl','session.json')]
    policy={'version':'grounded-cost-policy-v1','status':'frozen_before_heldout_agent_runs',
            'plan_sha256':sha(PLAN),'runtime':'grounded-derived-v4','model':plan['execution']['model'],
            'partition_path':'configs/grounded_partition_v1.json','partition_sha256':sha(ROOT/'configs/grounded_partition_v1.json'),
            'unit':'USD API only; conservative no-cache usage; excludes local CPU and baseline training',
            'max_ml_slots':24,'rule':'ceil_cent(max calibration time-to-target or time-to-95pct-observed-gain + one worst admitted request)',
            'guarantee':'spending ceiling under pinned pricing/admission envelope, not guaranteed target success or global optimum',
            'groups':groups,'calibration_artifact_hashes':{str(p.relative_to(ROOT)):sha(p) for p in artifacts}}
    write_json_atomic(POLICY,policy);write_json_atomic(BASE/'calibration_cases.json',rows)
    print(json.dumps({g:v['cap_usd'] for g,v in groups.items()}))


def main():
    p=argparse.ArgumentParser();p.add_argument('command',choices=['calibration','freeze','validation','audit'])
    p.add_argument('--live',action='store_true');a=p.parse_args();BASE.mkdir(parents=True,exist_ok=True)
    if a.command=='freeze':freeze()
    elif a.command=='audit':
        for stage in ('calibration','validation'):
            if (BASE/stage/'ledger.jsonl').exists():
                r=audit_stage(BASE/stage);print(stage,{k:v for k,v in r.items() if k!='cases'})
    else:execute(a.command,a.live)

if __name__=='__main__':main()
