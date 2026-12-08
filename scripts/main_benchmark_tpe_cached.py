"""CPU-only correction of local duplicate sampling; old execution artifacts stay intact."""
from dataclasses import replace
import fcntl
import json
from pathlib import Path
import sys
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts import main_benchmark as b

BASE=b.BASE/'local_tpe_v3'
EXTRA=['scripts/main_benchmark_tpe_cached.py','docs/MAIN_BENCHMARK_AMENDMENT_02.md']


def primary_folder(cid,method):
    return (BASE if method=='optuna_tpe' else b.BASE)/'sessions'/cid/method


def sources():return {**b.sources(),**{p:b.sha(ROOT/p) for p in EXTRA}}


def freeze():
    original=b.freeze();BASE.mkdir(parents=True,exist_ok=True)
    config={**original['plan']['execution'],'max_proposal_attempts':100}
    contract={'original_contract_sha256':b.sha(b.BASE/'contract.json'),'sources':sources(),
              'method':'optuna_tpe','case_ids':original['plan']['case_ids'],'config':config,'new_api_cost_usd':0}
    path=BASE/'contract.json'
    if path.exists():
        if b.read(path)!=contract:raise ValueError('Frozen TPE correction changed')
    else:
        b.write_json_atomic(path,contract)
        for name in contract['sources']:
            p=BASE/'source_archive'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/name).read_bytes())
    return contract



class CachedTPEAgent(b.LocalAgent):
    def __init__(self,bundle):
        super().__init__(bundle,'optuna_tpe');self.cache={}

    def session_metadata(self):
        return {**super().session_metadata(),'local_journal':'main-v3-cached-tpe','duplicate_feedback':'cached_observed_score'}

    def key(self,c):return b.normalize_config(c,self.registry).signature()

    def observe(self,result):
        super().observe(result);self.cache[self.key(result.config)]=result

    def reject(self,config,reason):
        prior=self.cache.get(self.key(config))
        if reason!='Duplicate configuration' or prior is None:return super().reject(config,reason)
        self.inner.observe(replace(prior,config=config,experiment_id=config.experiment_id))
        self._pending_entry.update(status='cached_duplicate',reason=reason,cached_from=prior.experiment_id,
                                   cached_cv=prior.mean_cv_macro_f1,cached_status=prior.status)
        self._pending_entry=None;self.flush()

    def on_session_resume(self,folder,history):
        self.folder=Path(folder);events=b.read(self.folder/'local_journal.json');byid={r.experiment_id:r for r in history}
        for e in events:
            generated=self.inner.propose(history[:e['turn']],e['budget_remaining'])
            recorded=b.decode_config(e['proposed_config'],self.registry)
            if self.key(generated)!=self.key(recorded):raise ValueError('Cached TPE replay changed')
            if e['experiment_id'] in byid:
                r=byid[e['experiment_id']]
                if b.normalize_config(r.config,self.registry)!=recorded:raise ValueError('Result/journal differs')
                self.inner.observe(replace(r,config=generated,experiment_id=generated.experiment_id))
                self.cache[self.key(r.config)]=r;e['status']='executed'
            elif e['status']=='cached_duplicate':
                r=self.cache.get(self.key(recorded))
                if r is None or r.experiment_id!=e['cached_from'] or r.mean_cv_macro_f1!=e['cached_cv'] or r.status!=e['cached_status']:
                    raise ValueError('Cached feedback differs from prior committed result')
                self.inner.observe(replace(r,config=generated,experiment_id=generated.experiment_id))
            elif e['status']=='rejected':self.inner.reject(generated,e['reason'])
            elif e is events[-1] and e['status']=='proposed':
                self.inner._pending_config_id=recorded.experiment_id;self._pending_entry=e
            else:raise ValueError('Unresolved cached TPE event')
        self.events=events;self.flush()


def run():
    contract=freeze();b.runner.source_hashes=sources
    # This runner is restricted to a local client; no API client is constructed.
    b.runner.make_agent=lambda bundle,client:CachedTPEAgent(bundle)
    with (BASE/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for cid in contract['case_ids']:
            folder=primary_folder(cid,'optuna_tpe');previous=b.read(folder/'session.json') if (folder/'session.json').exists() else None
            if previous and previous['status'] in b.TERMINAL:continue
            print(json.dumps({'start_tpe_v3':cid}),flush=True)
            result=b.runner.run_case(b.runtime.load_case(cid),SimpleNamespace(method='optuna_tpe'),folder,contract['config'],resume=previous is not None)
            print(json.dumps({'finished_tpe_v3':cid,**result}),flush=True)


def prefix_audit():
    contract=freeze();checked=[]
    for cid in contract['case_ids']:
        old=b.read_rows(b.BASE/'sessions'/cid/'optuna_tpe'/'results.jsonl')
        new=b.read_rows(primary_folder(cid,'optuna_tpe')/'results.jsonl')
        if not old or len(new)<len(old):raise ValueError('Missing TPE prefix')
        events=b.read(b.BASE/'sessions'/cid/'optuna_tpe'/'local_journal.json')
        length=min([e['turn'] for e in events if e.get('reason')=='Duplicate configuration'] or [len(old)])
        for a,c in zip(old[:length],new[:length]):
            aa=b.ExperimentResult.from_dict(a);cc=b.ExperimentResult.from_dict(c)
            if aa.config.signature()!=cc.config.signature() or aa.status!=cc.status:raise ValueError('TPE prefix config/status changed')
            if aa.mean_cv_macro_f1!=cc.mean_cv_macro_f1:raise ValueError('TPE prefix CV changed')
        checked.append({'case_id':cid,'old_results':len(old),'new_results':len(new),'verified_prefix_length':length,'prefix_verified':True})
    b.write_json_atomic(BASE/'prefix_verification.json',checked)
    print(json.dumps(checked,indent=2))


def finalize():
    from scripts.main_benchmark_recovery import reporting_mode
    reporting_mode();contract=freeze();plan=b.read(b.PLAN)
    original=[b.BASE/'sessions'/cid/m for cid in plan['case_ids'] for m in plan['methods']]
    folders=[primary_folder(cid,m) for cid in plan['case_ids'] for m in plan['methods']]
    for folder in original+folders:
        if not (folder/'summary.json').exists() or b.read(folder/'summary.json')['status'] not in b.TERMINAL:
            raise ValueError('All original/corrected searches must terminate before test')
    prefix_audit()
    with (b.BASE/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for folder in folders:
            r=b.final_test(folder);print(folder.parent.name,folder.name,r['status'],r.get('test_macro_f1'),flush=True)


if __name__=='__main__':
    {'run':run,'audit':prefix_audit,'finalize':finalize}[sys.argv[1]]()
