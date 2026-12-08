"""Frozen paired benchmark using grounded data and shared execution control flow."""
import argparse
from contextlib import ExitStack
from dataclasses import replace
import fcntl
import json
import multiprocessing as mp
from pathlib import Path
import statistics
import sys
import time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.grounded_runtime_v4 import runtime
from scripts.grounded_runtime_v2.runtime import isolated_module
from scripts.grounded_suite import read,sha,load_numeric_data
from scripts.run_budget_calibration import read_rows
from scripts.grounded_runtime.budget import spend,prior_spend,amount
from scripts.finalize_grounded_budget_v2 import CappedClient as BudgetClient
from scripts.policy_json_adapter import parse_wire,install
from src.proposers.no_feedback import NoFeedbackProposer
from src.proposers.random_search import RandomSearchProposer
from src.proposers.optuna_search import OptunaSearchProposer
from src.proposers.rule_based import RuleBasedProposer
from src.llm.integrity import decode_config,require_initial_config
from src.validator import normalize_config
from src.schemas import ExperimentResult
from src.storage import write_json_atomic,get_best_so_far
from src.data_manager import create_splits
from scripts.verify_published_targets import split_fingerprint
from src.final_evaluation import _worker

BASE=ROOT/'artifacts/main_benchmark_v1'
PLAN=ROOT/'configs/main_benchmark_v1.json'
LOCAL={'random_search':RandomSearchProposer,'optuna_tpe':OptunaSearchProposer,'rule_based':RuleBasedProposer}
TERMINAL={'completed','budget_exhausted','invalid_output_stop','target_met'}


def bind(entry,config,reg,*,initial=False):
    if initial:
        require_initial_config(config,reg);return
    if entry.get('source')=='llm' and 'reflection' in (entry.get('decision') or {}):
        return runtime.validate_bound_decision(entry,config,reg)
    if entry.get('experiment_id')!=config.experiment_id:raise ValueError('Decision ID mismatch')
    if decode_config(entry['proposed_config'],reg)!=normalize_config(config,reg):raise ValueError('Decision config mismatch')
    if entry.get('source')=='llm':
        if json.loads(entry['raw_response'])!=entry['decision']:raise ValueError('Raw output changed')
        proposal=parse_wire(entry['raw_response'],config.dataset,config.seed,decision_version=3)
        if proposal.parse_error or proposal.config is None:raise ValueError('Invalid blind response')
        if normalize_config(replace(proposal.config,experiment_id=config.experiment_id),reg)!=normalize_config(config,reg):
            raise ValueError('Blind output differs from executed config')


class LocalAgent:
    """Replay exact local ask/tell sequence, including fixed initialization and rejects."""
    def __init__(self,bundle,method):
        self.bundle=bundle;self.method=method
        r=bundle.case['request'];self.inner=LOCAL[method](r['dataset'],r['seed'])
        self.registry=self.inner.registry;self.events=[];self._pending_entry=None;self.folder=None
    def session_metadata(self):return {'method':self.method,'local_journal':'main-v1',**self.inner.session_metadata()}
    def flush(self):
        if self.folder:write_json_atomic(self.folder/'local_journal.json',self.events)
    def on_session_start(self,folder):self.folder=Path(folder);self.flush()
    def propose(self,history,budget_remaining):
        c=self.inner.propose(history,budget_remaining)
        e={'source':'local','status':'proposed','turn':len(history),'budget_remaining':budget_remaining,
           'experiment_id':c.experiment_id,'proposed_config':normalize_config(c,self.registry).to_dict(),
           'rule':getattr(self.inner,'last_rule',None)}
        self.events.append(e);self._pending_entry=e;self.flush();return c
    def reject(self,config,reason):
        self.inner.reject(config,reason);self._pending_entry.update(status='rejected',reason=reason)
        self._pending_entry=None;self.flush()
    def observe(self,result):
        if not self.events:
            generated=self.inner.propose([],24)
            if normalize_config(generated,self.registry).signature()!=normalize_config(result.config,self.registry).signature():
                raise ValueError('Local initialization differs')
            self.inner.observe(replace(result,experiment_id=generated.experiment_id,config=replace(result.config,experiment_id=generated.experiment_id)))
            self.events.append({'source':'system','status':'executed','turn':0,'budget_remaining':24,
                                'experiment_id':result.experiment_id,'proposed_config':result.config.to_dict()})
        else:
            self.inner.observe(result);self._pending_entry['status']='executed'
        self._pending_entry=None;self.flush()
    def on_session_end(self):self.flush()
    def on_session_resume(self,folder,history):
        self.folder=Path(folder);events=read(self.folder/'local_journal.json')
        byid={r.experiment_id:r for r in history}
        for e in events:
            generated=self.inner.propose(history[:e['turn']],e['budget_remaining'])
            recorded=decode_config(e['proposed_config'],self.registry)
            if normalize_config(generated,self.registry).signature()!=recorded.signature():raise ValueError('Replay changed')
            if e['experiment_id'] in byid:
                r=byid[e['experiment_id']]
                if normalize_config(r.config,self.registry)!=recorded:raise ValueError('Journal/result mismatch')
                self.inner.observe(replace(r,experiment_id=generated.experiment_id,config=replace(r.config,experiment_id=generated.experiment_id)))
                e['status']='executed'
            elif e['status']=='rejected':self.inner.reject(generated,e['reason'])
            elif e is events[-1] and e['status']=='proposed':
                # Pending IDs must agree with Optuna's in-memory ask state after replay.
                if hasattr(self.inner,'_pending_config_id'):self.inner._pending_config_id=recorded.experiment_id
                self._pending_entry=e
            else:raise ValueError('Unresolved local journal event')
        self.events=events;self.flush()


class Client(BudgetClient):
    def __init__(self,*args,method,**kwargs):
        super().__init__(*args,**kwargs);self.method=method


def make_agent(bundle,client):
    if client.method in LOCAL:return LocalAgent(bundle,client.method)
    if client.method=='llm_agent':return runtime.make_agent(bundle,client)
    install()
    import src.proposers.llm_agent as original
    original.validate_decision_config=bind
    r=bundle.case['request']
    return NoFeedbackProposer(r['dataset'],r['seed'],llm_client=client,payload_version=1,
        dataset_summary=runtime._agent.make_dataset_summary(r['dataset'],bundle.X,bundle.y,bundle.columns,[]))


def sources():
    paths=['scripts/main_benchmark.py','configs/main_benchmark_v1.json','configs/selected_llm_v1.json',
           'configs/grounded_cost_policy_v1.json','scripts/finalize_grounded_budget_v2.py',
           'docs/MAIN_BENCHMARK_PROTOCOL.md','docs/REASONING_RUBRIC.md']
    return {**runtime.source_hashes(),**{p:sha(ROOT/p) for p in paths}}


runner=isolated_module('scripts._main_benchmark_runner',ROOT/'scripts/grounded_runtime/runner.py')
runner.make_agent=make_agent;runner.validate_bound_decision=bind;runner.source_hashes=sources


def freeze():
    plan=read(PLAN);policy=read(ROOT/plan['policy_path'])
    assert sha(ROOT/plan['policy_path'])==plan['policy_sha256']
    assert sha(ROOT/'configs/selected_llm_v1.json')==plan['selected_llm_sha256']
    config={**plan['execution'],'prior_ledgers':plan['prior_ledgers']}
    maximum=0
    for cid in plan['case_ids']:
        b=runtime.load_case(cid)
        assert b.case['request']['role']=='validation' and b.case['request']['objective']=='maximize'
        maximum+=2*policy['groups'][b.case['group']]['cap_usd']
    if amount(round(maximum,8))+prior_spend(ROOT,config)>amount(5):raise ValueError('Matrix cannot fit authorization')
    BASE.mkdir(parents=True,exist_ok=True)
    contract={'plan':plan,'sources':sources(),'maximum_new_api_usd':round(maximum,8),'prior_upper_usd':float(prior_spend(ROOT,config))}
    if (BASE/'contract.json').exists():
        if read(BASE/'contract.json')!=contract:raise ValueError('Frozen benchmark changed')
    else:
        write_json_atomic(BASE/'contract.json',contract)
        for name in contract['sources']:
            p=BASE/'source_archive'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/name).read_bytes())
    return contract


def run(method=None,pause=None):
    contract=freeze();plan=contract['plan'];policy=read(ROOT/plan['policy_path'])
    config={**plan['execution'],'prior_ledgers':plan['prior_ledgers']}
    with ExitStack() as stack:
        for p in [*((ROOT/r['path']).parent/'.lock' for r in plan['prior_ledgers']),BASE/'.lock']:
            f=stack.enter_context(p.open('a'));fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for cid in plan['case_ids']:
            bundle=runtime.load_case(cid)
            for m in [method] if method else plan['methods']:
                folder=BASE/'sessions'/cid/m
                previous=read(folder/'session.json') if (folder/'session.json').exists() else None
                if previous and previous['status'] in TERMINAL:continue
                if m in LOCAL:
                    from types import SimpleNamespace
                    client=SimpleNamespace(method=m)
                else:
                    client=Client(ROOT,config,BASE/'ledger.jsonl',cid+':'+m,method=m,
                                  case_cap=policy['groups'][bundle.case['group']]['cap_usd'])
                print(json.dumps({'start':cid,'method':m}),flush=True)
                result=runner.run_case(bundle,client,folder,config,resume=previous is not None,pause_after_slots=pause)
                print(json.dumps({'finished':m,**result}),flush=True)


def final_test(folder):
    manifest=read(folder/'session.json')
    if manifest['status'] not in TERMINAL:raise ValueError('Search unfinished')
    history=[ExperimentResult.from_dict(r) for r in read_rows(folder/'results.jsonl')]
    best=get_best_so_far(history);c=manifest['contract'];request=c['case']['request']
    did=int(request['dataset'].removeprefix('openml_'))
    X,y,groups,meta=load_numeric_data(did);split=create_splits(X,y,groups,request['seed'])
    if split_fingerprint(split)!=c['provenance']['split_sha256'] or meta['data_sha256']!=c['provenance']['data_sha256']:
        raise ValueError('Test data/split changed')
    identity={'results_sha256':sha(folder/'results.jsonl'),'selected_experiment_id':best.experiment_id,
              'selected_config':best.config.to_dict(),'selected_cv_macro_f1':best.mean_cv_macro_f1,
              'selection_uses_test':False,'test_evaluated':True,'contract_sha256':sha(BASE/'contract.json')}
    dest=folder/'final_evaluation.json'
    if dest.exists():
        previous=read(dest)
        if any(previous.get(k)!=v for k,v in identity.items()):raise ValueError('Test identity changed')
        if previous['status']=='success' and sha(folder/'model.joblib')!=previous['model_sha256']:raise ValueError('Model artifact changed')
        return previous
    # Persist selection before accessing test outcome; interrupted refit is not silently repeated.
    intent=folder/'test_started.json'
    if intent.exists():raise ValueError('Interrupted test needs explicit reconciliation')
    write_json_atomic(intent,identity)
    context=mp.get_context('spawn');receiver,sender=context.Pipe(False)
    temp=folder/'model.pending.joblib'
    p=context.Process(target=_worker,args=(sender,(best.config,X,y,split,{'numeric_columns':list(X.columns),'categorical_columns':[]},temp)),daemon=True)
    start=time.perf_counter();p.start();sender.close()
    try:
        payload=receiver.recv() if receiver.poll(120) else {'status':'timeout'}
    except EOFError:payload={'status':'error','error':'worker exited without response'}
    finally:
        receiver.close()
        if p.is_alive():p.terminate()
        p.join(2)
        if p.is_alive():p.kill();p.join()
        p.close()
    if payload['status']=='success':
        temp.replace(folder/'model.joblib');payload['model_sha256']=sha(folder/'model.joblib')
    else:temp.unlink(missing_ok=True)
    payload.update(identity,elapsed_seconds=time.perf_counter()-start)
    write_json_atomic(dest,payload);return payload


def finalize():
    contract=freeze();plan=contract['plan']
    folders=[BASE/'sessions'/cid/m for cid in plan['case_ids'] for m in plan['methods']]
    if any(not (p/'summary.json').exists() or read(p/'summary.json')['status'] not in TERMINAL for p in folders):
        raise ValueError('All 45 search sessions must finish before any test evaluation')
    with (BASE/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for folder in folders:
            result=final_test(folder);print(folder.parent.name,folder.name,result['status'],result.get('test_macro_f1'),flush=True)


def summarize():
    plan=read(PLAN);ledger=read_rows(BASE/'ledger.jsonl');rows=[]
    for cid in plan['case_ids']:
        for method in plan['methods']:
            folder=BASE/'sessions'/cid/method
            if not (folder/'summary.json').exists():continue
            result=read(folder/'summary.json');history=[ExperimentResult.from_dict(x) for x in read_rows(folder/'results.jsonl')]
            req=read(folder/'session.json')['contract']['case']['request']
            calls=[c for c in ledger if c['session']==cid+':'+method]
            final=read(folder/'final_evaluation.json') if (folder/'final_evaluation.json').exists() else {}
            rows.append({**result,'method':method,'dataset':req['dataset'],'seed':req['seed'],'baseline_cv':req['baseline_cv'],
                         'known_usd':float(spend(calls,False)),'upper_usd':float(spend(calls)),
                         'new_ml_successes':sum(r.status=='success' for r in history[1:]),
                         'test_macro_f1':final.get('test_macro_f1'),'final_status':final.get('status'),
                         'milestones':{str(k):get_best_so_far(history[:k]).mean_cv_macro_f1 for k in plan['milestones']},
                         'folder':str(folder.relative_to(ROOT))})
    aggregates=[]
    for did in plan['datasets']:
        for method in plan['methods']:
            rr=[r for r in rows if r['dataset']==f'openml_{did}' and r['method']==method]
            a={'dataset':did,'method':method,'n':len(rr)}
            for key in ('best_cv','test_macro_f1'):
                values=[r[key] for r in rr if r[key] is not None]
                a[key]={'n':len(values),'mean':statistics.mean(values) if values else None,
                        'std':statistics.stdev(values) if len(values)>1 else None}
            aggregates.append(a)
    total=prior_spend(ROOT,plan)+spend(ledger)
    out={'runs':rows,'aggregates':aggregates,'new_known_usd':float(spend(ledger,False)),
         'new_upper_usd':float(spend(ledger)),'study_upper_usd':float(total),'remaining_usd':float(amount(5)-total),
         'complete':len(rows)==45 and all(r['status'] in TERMINAL and r['final_status'] is not None for r in rows)}
    write_json_atomic(BASE/'summary.json',out)
    print(json.dumps({k:v for k,v in out.items() if k not in ('runs','aggregates')},indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('command',choices=['freeze','run','finalize','summarize'])
    parser.add_argument('--method',choices=[*LOCAL,'llm_agent','llm_no_feedback']);parser.add_argument('--pause',type=int)
    args=parser.parse_args()
    if args.command=='freeze':print(freeze()['maximum_new_api_usd'])
    elif args.command=='run':run(args.method,args.pause)
    elif args.command=='finalize':finalize()
    else:summarize()
