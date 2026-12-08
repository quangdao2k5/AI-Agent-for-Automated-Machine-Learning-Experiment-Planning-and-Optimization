"""CPU-only development resplit diagnostic. Does not read any final test result."""
import json,sys,argparse,hashlib,statistics
from dataclasses import replace
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from sklearn.model_selection import StratifiedGroupKFold
from scripts.grounded_runtime_v4 import runtime
from scripts.grounded_suite import read,sha
from scripts.run_budget_calibration import read_rows
from scripts.main_benchmark_tpe_cached import primary_folder
from scripts.quality_v1.selection import shortlist,confirmation_winner
from src.schemas import ExperimentResult
from src.data_manager import validate_cv_folds
from src.storage import write_json_atomic
from src.runner import run_experiment
from src.registry import get_registry
from scripts.planning_v5.runtime import effective_signature
BASE=ROOT/'artifacts/quality_confirmation_v1'
CASES=['case_1464_42_maximize','case_1464_137_maximize','case_1464_2026_maximize','case_1063_42_maximize','case_1494_42_maximize']
METHODS=['random_search','optuna_tpe','rule_based','llm_agent','llm_no_feedback','planning_v5']

def inputs():
    # This file contains CV prefix selection, not held-out test scores.
    selected=read(ROOT/'artifacts/main_benchmark_v2/contract.json')['selections']
    sessions=[]
    for cid in CASES:
        for method in METHODS:
            if method=='planning_v5':folder=ROOT/'artifacts/planning_v5/sessions'/cid;ids=None
            else:
                r=next(r for r in selected if r['case_id']==cid and r['method']==method)
                ids=set(r['retained_result_ids'])
                ext=ROOT/'artifacts/main_benchmark_v2/recovery_01/extensions'/cid/method
                folder=ext if (ext/'results.jsonl').exists() else primary_folder(cid,method)
            history=[ExperimentResult.from_dict(r) for r in read_rows(folder/'results.jsonl') if ids is None or r['experiment_id'] in ids]
            candidates=shortlist(history)
            sessions.append({'case_id':cid,'method':method,'folder':str(folder.relative_to(ROOT)),
                'results_sha256':sha(folder/'results.jsonl'),'candidates':[r.to_dict() for r in candidates]})
    return sessions


def prepare():
    BASE.mkdir(exist_ok=True);sessions=inputs();folds={}
    for cid in CASES:
        bundle=runtime.load_case(cid)
        groups=bundle.X.groupby(list(bundle.X.columns),dropna=False,sort=False).ngroup().to_numpy()
        folds[cid]={}
        for seed in [731,991]:
            cv=list(StratifiedGroupKFold(n_splits=3,shuffle=True,random_state=seed).split(bundle.X,bundle.y,groups))
            validate_cv_folds(cv,len(bundle.X),bundle.y.to_numpy(),groups)
            folds[cid][str(seed)]=[[tr.tolist(),va.tolist()] for tr,va in cv]
    contract={'sessions':sessions,'folds':folds,'max_candidates':3,'repeat_seeds':[731,991],
        'rule':'incumbent + LR initialization + best unused family, fill by search CV; select by mean of two new 3-fold development CV runs; complete pairs only',
        'api_calls':0,'test_access':False,'scope':'development diagnostic; overlapping training data, not independent external validation',
        'sources':{**runtime.source_hashes(),**{str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'scripts/quality_v1/selection.py']}}}
    cp=BASE/'contract.json'
    if cp.exists():assert read(cp)==contract
    else:
        write_json_atomic(cp,contract)
        for name in contract['sources']:
            p=BASE/'source_archive'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/name).read_bytes())
    return contract


def main():
    p=argparse.ArgumentParser();p.add_argument('--run',action='store_true');args=p.parse_args();contract=prepare()
    if not args.run:print('Frozen',len(contract['sessions']),'shortlists');return
    rows=[];reg=get_registry()
    for cid in CASES:
        bundle=runtime.load_case(cid);no_missing=not bool(bundle.X.isna().any().any())
        for s in [s for s in contract['sessions'] if s['case_id']==cid]:
            candidates=[ExperimentResult.from_dict(r) for r in s['candidates']];scores={};detail=[]
            for candidate in candidates:
                key=hashlib.sha256(effective_signature(candidate.config,len(bundle.columns),no_missing,reg).encode()).hexdigest()[:24]
                measurements=[]
                for seed in contract['repeat_seeds']:
                    dest=BASE/'measurements'/cid/f'{key}_{seed}.json';intent=dest.with_suffix('.started')
                    if not dest.exists():
                        if intent.exists():raise ValueError('Unresolved interrupted CPU trial: '+str(dest))
                        dest.parent.mkdir(parents=True,exist_ok=True);intent.write_text('CPU experiment started; no automatic repeat on interruption')
                        config=replace(candidate.config,experiment_id=f'confirm_{key}_{seed}')
                        import numpy as np
                        folds=[(np.array(tr),np.array(va)) for tr,va in contract['folds'][cid][str(seed)]]
                        result=run_experiment(config,bundle.X,bundle.y,folds,bundle.columns,[],timeout=120)
                        write_json_atomic(dest,result.to_dict())
                        print(cid,s['method'],candidate.config.model_id,seed,result.status,flush=True)
                    result=read(dest);assert result['config']['dataset']==candidate.config.dataset and result['config']['seed']==candidate.config.seed
                    measurements.append(result['mean_cv_macro_f1'] if result['status']=='success' else None)
                scores[candidate.experiment_id]=measurements
                detail.append({'experiment_id':candidate.experiment_id,'model':candidate.config.model_id,'search_cv':candidate.mean_cv_macro_f1,
                    'confirmation_cv':measurements,'measurement_key':key})
            winner=confirmation_winner(candidates,scores)
            means=[sum(x)/2 for x in scores.values() if all(v is not None for v in x)]
            rows.append({'case_id':cid,'method':s['method'],'candidates':detail,'search_incumbent':candidates[0].experiment_id,
                'confirmation_incumbent':winner.experiment_id if winner else None,
                'changed':winner is not None and winner.experiment_id!=candidates[0].experiment_id,
                'confirmed_best_cv':max(means) if means else None,
                'search_incumbent_confirmation_cv':sum(scores[candidates[0].experiment_id])/2 if all(x is not None for x in scores[candidates[0].experiment_id]) else None})
    out={'complete':len(rows)==30,'sessions':rows,'changed_incumbents':sum(r['changed'] for r in rows),
         'unique_cv_runs':len(list((BASE/'measurements').glob('*/*.json'))),'api_calls':0,'test_access':False,
         'caveat':'Changing incumbent is not evidence of improved hold-out test. Reused development data; no confidence interval based on independent folds claimed.'}
    write_json_atomic(BASE/'summary.json',out)
    print(json.dumps({k:v for k,v in out.items() if k!='sessions'},indent=2))

if __name__=='__main__':main()
