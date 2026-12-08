"""One held-out evaluation per locked configuration, after all search/selection ends."""
import sys,json,hashlib,multiprocessing as mp,time,statistics
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.matched_v1.data import BASE,load_data
from scripts.matched_v1.runner import TERMINAL
from scripts.grounded_suite import read,sha
from src.llm.integrity import decode_config
from src.registry import get_registry
from src.storage import write_json_atomic
from src.final_evaluation import _worker


def locked_inputs():
    matrix=read(BASE/'matrix.json');locked=read(BASE/'test_selections.json')
    if locked['matrix_sha256']!=sha(BASE/'matrix.json') or len(locked['selections'])!=63 or len(locked['initial'])!=9:
        raise ValueError('All selections must be locked before any test access')
    audit=read(BASE/'llm_audit.json')
    if not audit['passed'] or len(audit['sessions'])!=36:raise ValueError('Full LLM audit required')
    for selection in locked['selections']:
        s=selection['session'];path=BASE/'sessions'/s['id']/'state.json'
        if sha(path)!=selection['state_sha256'] or read(path)['status'] not in TERMINAL:
            raise ValueError('Search changed after selection')
        if read(path)['session']!=s or s not in matrix['sessions']:raise ValueError('Session identity mismatch')
    if len({s['session']['id'] for s in locked['selections']})!=63:raise ValueError('Duplicate/missing selected session')
    for contract_path in ('runtime_contract.json','baselines_contract.json','confirmation_contract.json'):
        for name,digest in read(BASE/contract_path)['sources'].items():
            if sha(ROOT/name)!=digest:raise ValueError('Source changed before test: '+name)
    return matrix,locked


def evaluate(case,config,selection_hash):
    identity={k:v for k,v in config.to_dict().items() if k!='experiment_id'}
    key=hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()
    folder=BASE/'test_evaluations'/key;folder.mkdir(parents=True,exist_ok=True)
    dest=folder/'result.json'
    if dest.exists():
        result=read(dest)
        if result['config']!=identity or result['selection_sha256']!=selection_hash:raise ValueError('Test identity changed')
        if result['status']=='success' and sha(folder/'model.joblib')!=result['model_sha256']:raise ValueError('Test model changed')
        return result,str(dest.relative_to(ROOT))
    if (folder/'started.json').exists():raise ValueError('Unfinished test evaluation; inspect before recovery')
    write_json_atomic(folder/'started.json',{'config':identity,'selection_sha256':selection_hash})
    X,y,groups,meta=load_data(case['data_id'])
    if meta!=case['data']:raise ValueError('Test data changed')
    split={k:np.array(case['split'][k]) for k in ('dev_indices','test_indices')}
    if not set(groups[split['dev_indices']]).isdisjoint(groups[split['test_indices']]):raise ValueError('Test group leakage')
    ctx=mp.get_context('spawn');receiver,sender=ctx.Pipe(False)
    process=ctx.Process(target=_worker,args=(sender,(config,X,y,split,{'numeric_columns':list(X.columns),'categorical_columns':[]},folder/'model.joblib')),daemon=True)
    start=time.perf_counter();process.start();sender.close()
    try:result=receiver.recv() if receiver.poll(120) else {'status':'timeout'}
    except EOFError:result={'status':'error','error':'worker exited'}
    finally:
        receiver.close()
        if process.is_alive():process.terminate()
        process.join(2)
        if process.is_alive():process.kill();process.join()
        process.close()
    result.update(config=identity,selection_sha256=selection_hash,elapsed_seconds=time.perf_counter()-start,selection_uses_test=False)
    if result['status']=='success':result['model_sha256']=sha(folder/'model.joblib')
    write_json_atomic(dest,result)
    return result,str(dest.relative_to(ROOT))


def aggregate(rows):
    # No silent drop of failed refits: means are absent unless every row is valid.
    methods=sorted({r['method'] for r in rows});datasets=sorted({r['data_id'] for r in rows})
    per_dataset=[];pairs=[]
    for did in datasets:
        for method in methods:
            group=[r for r in rows if r['data_id']==did and r['method']==method]
            valid=all(r['status']=='success' and r['test_macro_f1'] is not None for r in group)
            per_seed=[]
            for seed in sorted({r['seed'] for r in group}):
                subset=[r for r in group if r['seed']==seed]
                per_seed.append(statistics.mean(r['test_macro_f1'] for r in subset) if valid else None)
            per_dataset.append({'data_id':did,'method':method,'n':len(group),'failed':sum(r['status']!='success' for r in group),
                                'mean_test':statistics.mean(per_seed) if valid else None,
                                'seed_means':per_seed,'seed_stdev':statistics.stdev(per_seed) if valid and len(per_seed)>1 else None})
        for a in [r for r in rows if r['data_id']==did and r['method']=='with_feedback']:
            b=next(r for r in rows if r['data_id']==did and r['seed']==a['seed'] and r['repeat']==a['repeat'] and r['method']=='without_feedback')
            valid=a['status']=='success' and b['status']=='success'
            pairs.append({'data_id':did,'seed':a['seed'],'repeat':a['repeat'],
                          'delta':a['test_macro_f1']-b['test_macro_f1'] if valid else None})
    return {'per_dataset':per_dataset,'paired_deltas':pairs,
            'overall_equal_dataset_means':{method:statistics.mean(r['mean_test'] for r in per_dataset if r['method']==method)
                if all(r['mean_test'] is not None for r in per_dataset if r['method']==method) else None for method in methods}}


def main():
    matrix,locked=locked_inputs()
    cp=BASE/'evaluation_contract.json';contract={'source_sha256':sha(Path(__file__)),'selection_sha256':sha(BASE/'test_selections.json')}
    if cp.exists():
        if read(cp)!=contract:raise ValueError('Evaluation code/selection changed')
    else:write_json_atomic(cp,contract)
    records=[{'session':s['session'],'config':s['selected_config']} for s in locked['selections']]
    records += [{'session':{'case_id':s['case_id'],'method':'initial_lr','repeat':1},'config':s['config']} for s in locked['initial']]
    rows=[]
    for record in records:
        s=record['session'];case=next(c for c in matrix['cases'] if c['case_id']==s['case_id'])
        config=decode_config(record['config'],get_registry())
        if config.dataset!=f"openml_{case['data_id']}" or config.seed!=case['seed']:raise ValueError('Test config has wrong dataset/seed')
        result,path=evaluate(case,config,contract['selection_sha256'])
        rows.append({**s,'data_id':case['data_id'],'seed':case['seed'],'status':result['status'],
                     'test_macro_f1':result.get('test_macro_f1'),'evaluation':path,'config':record['config']})
        print(s['case_id'],s['method'],s['repeat'],result['status'],flush=True)
    report={'complete':len(rows)==72,'rows':rows,**aggregate(rows),'selection_uses_test':False,
            'scope':'New datasets for this revision; three datasets only, dependent splits, no universal claim'}
    write_json_atomic(BASE/'test_comparison.json',report)
    print(json.dumps({k:v for k,v in report.items() if k not in ('rows','paired_deltas')},indent=2))


if __name__=='__main__':main()
