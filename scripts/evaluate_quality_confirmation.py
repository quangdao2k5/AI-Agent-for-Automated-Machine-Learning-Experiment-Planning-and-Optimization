"""Evaluate a development-locked shortlist rule; no tuning or candidate fallback on test."""
import sys,json,hashlib,multiprocessing as mp,time,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_quality_confirmation import BASE
from scripts.grounded_suite import read,sha,load_numeric_data
from scripts.grounded_runtime_v4 import runtime
from src.data_manager import create_splits
from scripts.verify_published_targets import split_fingerprint
from src.schemas import ExperimentResult
from src.final_evaluation import _worker
from src.storage import write_json_atomic


def main():
    summary=read(BASE/'summary.json');contract=read(BASE/'contract.json');assert summary['complete']
    for name,d in contract['sources'].items():assert sha(ROOT/name)==d
    selections=[]
    for r in summary['sessions']:
        session=next(s for s in contract['sessions'] if (s['case_id'],s['method'])==(r['case_id'],r['method']))
        selected=r['confirmation_incumbent'] or r['search_incumbent']
        candidate=next(c for c in session['candidates'] if c['experiment_id']==selected)
        selections.append({'case_id':r['case_id'],'method':r['method'],'selected_config':candidate['config'],
             'changed':r['changed'],'fallback_due_to_confirmation_failure':r['confirmation_incumbent'] is None})
    locked={'summary_sha256':sha(BASE/'summary.json'),'contract_sha256':sha(BASE/'contract.json'),
            'source_sha256':sha(Path(__file__)),'selections':selections,'selection_uses_test':False,'test_previously_seen':True}
    dest=BASE/'test_selections.json'
    if dest.exists():assert read(dest)==locked
    else:write_json_atomic(dest,locked)
    # All candidate choices persisted BEFORE loading any test outcome.
    old=read(ROOT/'artifacts/main_benchmark_v2/summary.json')['runs'];v5=read(ROOT/'artifacts/planning_v5/comparison.json')['runs']
    rows=[]
    for selection in selections:
        cid=selection['case_id'];cfg=selection['selected_config'];bundle=runtime.load_case(cid)
        session=next(s for s in contract['sessions'] if (s['case_id'],s['method'])==(cid,selection['method']))
        c=ExperimentResult.from_dict(next(c for c in session['candidates'] if c['config']==cfg)).config
        original=next(r for r in v5 if r['case_id']==cid)['test'] if selection['method']=='planning_v5' else next(r for r in old if r['case_id']==cid and r['method']==selection['method'])['test_macro_f1']
        identity={k:v for k,v in cfg.items() if k!='experiment_id'}
        key=hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()[:24]
        folder=BASE/'test_evaluations'/key;folder.mkdir(parents=True,exist_ok=True);final_path=folder/'result.json'
        if final_path.exists():
            final=read(final_path);assert final['config']==identity and final['selection_sha256']==sha(dest)
            if final['status']=='success':assert sha(folder/'model.joblib')==final['model_sha256']
        else:
            started=folder/'started.json'
            if started.exists():raise ValueError('Interrupted test needs reconciliation')
            write_json_atomic(started,{'config':identity,'selection_sha256':sha(dest)})
            X,y,groups,meta=load_numeric_data(int(c.dataset.removeprefix('openml_')));split=create_splits(X,y,groups,c.seed)
            assert split_fingerprint(split)==bundle.provenance['split_sha256'] and meta['data_sha256']==bundle.provenance['data_sha256']
            context=mp.get_context('spawn');receiver,sender=context.Pipe(False);model=folder/'model.joblib'
            process=context.Process(target=_worker,args=(sender,(c,X,y,split,{'numeric_columns':list(X.columns),'categorical_columns':[]},model)),daemon=True)
            start=time.perf_counter();process.start();sender.close()
            try:final=receiver.recv() if receiver.poll(120) else {'status':'timeout'}
            except EOFError:final={'status':'error','error':'worker exited'}
            finally:
                receiver.close()
                if process.is_alive():process.terminate()
                process.join(2)
                if process.is_alive():process.kill();process.join()
                process.close()
            final.update(config=identity,selection_sha256=sha(dest),selection_uses_test=False,elapsed_seconds=time.perf_counter()-start)
            if final['status']=='success':final['model_sha256']=sha(model)
            write_json_atomic(final_path,final)
            print(cid,selection['method'],final['status'],flush=True)
        score=final.get('test_macro_f1')
        rows.append({**selection,'original_test':original,'confirmed_selection_test':score,
            'delta':score-original if score is not None else None,'evaluation':str(final_path.relative_to(ROOT))})
    aggregate=[]
    for method in sorted({r['method'] for r in rows}):
        group=[r for r in rows if r['method']==method];valid=[r for r in group if r['delta'] is not None]
        aggregate.append({'method':method,'n':len(group),'successful_tests':len(valid),'mean_test_delta':statistics.mean(r['delta'] for r in valid) if valid else None,
            'win_tie_loss':[sum(r['delta']>1e-12 for r in valid),sum(abs(r['delta'])<=1e-12 for r in valid),sum(r['delta']< -1e-12 for r in valid)]})
    out={'complete':len(rows)==30,'rows':rows,'aggregate':aggregate,'api_calls':0,'independent_validation':False,
         'caveat':'Exploratory old-test comparison after development-only selection. No test-based retry or promotion.'}
    write_json_atomic(BASE/'test_comparison.json',out);print(json.dumps(aggregate,indent=2))

if __name__=='__main__':main()
