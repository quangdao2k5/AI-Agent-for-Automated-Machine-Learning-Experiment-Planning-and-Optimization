"""Fixed-case, fixed-cap LLM screening. No changes to frozen Agent or past runs."""
import argparse
from contextlib import ExitStack
import fcntl
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.grounded_runtime_v4 import runtime, decision
from scripts.model_selection_client import SelectionClient
from scripts.grounded_runtime.budget import spend, prior_spend, amount
from scripts.finalize_grounded_budget_v2 import reservation, analyze_folder
from scripts.grounded_suite import read, sha
from scripts.run_budget_calibration import read_rows
from scripts.run_grounded_stage import OfflineClient
from src.llm.payload import factor_schema
from src.proposer import ProposerBudgetExhausted, ProposerFatalError
from src.storage import write_json_atomic
from src.schemas import ExperimentResult
from src.registry import get_registry

BASE = ROOT / 'artifacts/week7/model_selection_v1'
PLAN = ROOT / 'configs/model_selection_v1.json'
TERMINAL = {'completed', 'target_met', 'budget_exhausted', 'invalid_output_stop'}


class CappedClient(SelectionClient):
    def __init__(self, *args, case_cap, **kwargs):
        super().__init__(*args, **kwargs)
        self.case_cap = case_cap
        self._client = self._client.with_options(timeout=self.config['api_timeout_seconds'])

    def settings(self):
        return {**super().settings(), 'runtime':'grounded-derived-v4-selection-v1',
                'case_cap_usd':self.case_cap, 'api_timeout_seconds':self.config['api_timeout_seconds'],
                'input_token_admission_bound':58192, 'max_serialized_payload_bytes':50000}

    def chat(self, messages, temperature=None, response_schema=None):
        if (BASE / 'STOP').exists():
            raise ProposerFatalError('STOP requested; no call')
        wire = json.dumps({'messages':messages, 'schema':factor_schema(response_schema)}, ensure_ascii=False).encode()
        if len(wire) > 50000:
            raise ProposerFatalError('Input outside admission envelope; no call')
        calls = [r for r in read_rows(self.ledger) if r['session'] == self.session]
        if spend(calls) + reservation(self.config) > amount(self.case_cap):
            raise ProposerBudgetExhausted('case_usd_cap_before_transport')
        return super().chat(messages, temperature, response_schema)


def sources():
    paths = ['scripts/select_llm.py', 'scripts/model_selection_client.py',
             'scripts/finalize_grounded_budget_v2.py', str(PLAN.relative_to(ROOT))]
    return {**runtime.source_hashes(), **{p:sha(ROOT/p) for p in paths}}


def execute(model, smoke=False):
    plan = read(PLAN)
    policy = read(ROOT/plan['policy_path'])
    if sha(ROOT/plan['policy_path']) != plan['policy_sha256']:
        raise ValueError('Policy changed')
    config = {**plan['execution'], 'model':plan['models'][model], 'prior_ledgers':plan['prior_ledgers']}
    BASE.mkdir(parents=True, exist_ok=True)
    with ExitStack() as stack:
        for p in [*( (ROOT/r['path']).parent/'.lock' for r in config['prior_ledgers']), BASE/'.lock']:
            handle = stack.enter_context(p.open('a'))
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        frozen = {'sources':sources(), 'plan':plan}
        path = BASE/'contract.json'
        if path.exists():
            if read(path) != frozen: raise ValueError('Frozen selection contract changed')
        else:
            write_json_atomic(path, frozen)
            for name in frozen['sources']:
                p = BASE/'source_archive'/name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes((ROOT/name).read_bytes())
        for cid in plan['case_ids'][:1] if smoke else plan['case_ids']:
            bundle = runtime.load_case(cid)
            if bundle.case['request']['role'] != 'calibration': raise ValueError('Selection data leakage')
            messages = runtime.make_agent(bundle, OfflineClient())._build_messages([bundle.baseline], 23)
            if any(k in json.dumps(messages) for k in ('witness_config', 'reference_cv', 'result_file')):
                raise ValueError('Witness leak')
            folder = BASE/'live'/model/cid
            old = read(folder/'session.json') if (folder/'session.json').exists() else None
            if old and old['status'] in TERMINAL: continue
            client = CappedClient(ROOT, config, BASE/'ledger.jsonl', model+':'+cid,
                                 case_cap=policy['groups'][bundle.case['group']]['cap_usd'])
            print(json.dumps({'starting':model, 'case':cid}), flush=True)
            result = runtime.run_case(bundle, client, folder, config, resume=old is not None,
                                      pause_after_slots=2 if smoke else None)
            print(json.dumps({'model':model, **result, 'selection_upper_usd':float(spend(read_rows(BASE/'ledger.jsonl')))}), flush=True)
            # Invalid output is a measured failure, not permission to change prompts or retry from scratch.


def prefix_count(calls, cap, reserve):
    kept = []
    for call in calls:
        if spend(kept) + amount(reserve) > amount(cap): break
        kept.append(call)
    return len(kept)


def analyze():
    plan = read(PLAN); policy = read(ROOT/plan['policy_path'])
    frozen = read(BASE/'contract.json')
    for name, digest in frozen['sources'].items():
        if sha(ROOT/name) != digest or sha(BASE/'source_archive'/name) != digest:
            raise ValueError('Source changed: '+name)
    ledger = read_rows(BASE/'ledger.jsonl'); rows = []; reg = get_registry()
    for model in ['reference', *plan['models']]:
        for cid in plan['case_ids']:
            folder = ROOT/plan['reference_dir']/'live'/cid if model=='reference' else BASE/'live'/model/cid
            if not (folder/'summary.json').exists(): continue
            case = read(folder/'session.json')['contract']['case']
            cap = policy['groups'][case['group']]['cap_usd']
            calls = [r for r in read_rows(ROOT/plan['reference_dir']/'ledger.jsonl') if r['session']==cid] if model=='reference' else [dict(r,session=cid) for r in ledger if r['session']==model+':'+cid]
            entries = read_rows(folder/'decisions.jsonl')
            results = read_rows(folder/'results.jsonl')
            if model=='reference':
                # Only replay the admitted historical prefix: each decision saw the exact same ML-slot budget.
                n = prefix_count(calls, cap, plan['reference_reservation_usd'])
                truncated = n < len(calls); calls = calls[:n]
            else: truncated = False
            ids = {r.get('response_id') for r in calls if r.get('response_id')}
            selected = [e for e in entries if e.get('response_id') in ids]
            executed_ids = {e['experiment_id'] for e in selected if e['status']=='executed'}
            measured = [r for r in results[1:] if r['experiment_id'] in executed_ids]
            best = max([case['request']['baseline_cv'], *[r['mean_cv_macro_f1'] for r in measured if r['status']=='success']])
            claims = 0
            by_id = {r['experiment_id']:ExperimentResult.from_dict(r) for r in results}
            for i,e in enumerate(entries):
                if e not in selected or e['status']!='executed': continue
                history = [by_id[k] for k in e['history_ids']]
                memory = decision.build_memory(history, entries[:i], e['budget_remaining'], reg)
                if memory != json.loads(e['messages'][1]['content'].split('\n',1)[1])['memory']: raise ValueError('Memory mismatch')
                if decision.constrain_evidence_schema(decision.build_response_schema(reg),memory)!=e['response_schema']: raise ValueError('Schema mismatch')
                verdict=decision.validate_evidence(e['decision'],memory)
                if verdict!=e['evidence_validation']: raise ValueError('Evidence mismatch')
                runtime.validate_bound_decision(e, by_id[e['experiment_id']].config, reg)
                claims += verdict['claims_checked']
            request=case['request']; base=request['baseline_cv']
            if spend(calls)>amount(cap): raise ValueError('Cap exceeded')
            if read(folder/'committed.json')['sha256']!=sha(folder/'results.jsonl'): raise ValueError('Result changed')
            rows.append({'model':model,'case_id':cid,'group':case['group'],'objective':request['objective'],
                         'baseline_cv':base,'best_cv':best,'target_cv':request.get('target_cv'),
                         'target_met':request['objective']=='reach_target' and best>=request['target_cv'],
                         'relative_error_reduction':(best-base)/(1-base), 'cap_usd':cap,
                         'known_usd':float(spend(calls,False)), 'upper_usd':float(spend(calls)),
                         'calls':len(calls), 'accepted':len(executed_ids),'successful_ml':sum(r['status']=='success' for r in measured),
                         'claims_verified':claims,'status':'replay_cap_stop' if truncated else read(folder/'summary.json')['status'],
                         'historical_prefix_replay':model=='reference','folder':str(folder.relative_to(ROOT))})
    ranking=[]
    for model in ['reference',*plan['models']]:
        rr=[r for r in rows if r['model']==model]
        mx=[r['relative_error_reduction'] for r in rr if r['objective']=='maximize']
        calls=sum(r['calls'] for r in rr)
        ranking.append({'model':model,'complete_cases':len(rr),'target_hits':sum(r['target_met'] for r in rr),
                        'maximize_mean_relative_error_reduction':sum(mx)/len(mx) if mx else 0,
                        'accepted_rate':sum(r['accepted'] for r in rr)/calls if calls else 0,
                        'upper_usd':sum(r['upper_usd'] for r in rr)})
    ranking.sort(key=lambda r:(-r['target_hits'],-r['maximize_mean_relative_error_reduction'],-r['accepted_rate'],r['upper_usd']))
    total=prior_spend(ROOT,plan)+spend(ledger)
    report={'cases':rows,'ranking':ranking,'selection_known_usd':float(spend(ledger,False)),
            'selection_upper_usd':float(spend(ledger)), 'study_upper_usd':float(total),
            'study_remaining_usd':float(amount(5)-total),'unknown_attempts':sum(r['status']=='unknown' for r in ledger),
            'complete':len(rows)==18 and all(r['status'] not in ('paused','running','interrupted') for r in rows),
            'full_prose_semantics_verified':False}
    write_json_atomic(BASE/'analysis.json',report)
    print(json.dumps({k:v for k,v in report.items() if k!='cases'},indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=['run','smoke','analyze']);p.add_argument('--model',choices=['nano','mini41'])
    a=p.parse_args()
    if a.command=='analyze':analyze()
    else:
        if not a.model:p.error('--model required')
        execute(a.model,smoke=a.command=='smoke')
