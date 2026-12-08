"""Confirm completed sessions on development only; lock all choices before test."""
import sys,json,hashlib,argparse
from pathlib import Path
from dataclasses import replace
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.matched_v1.data import BASE,bundle
from scripts.matched_v1.runner import TERMINAL
from scripts.quality_v1.selection import shortlist,confirmation_winner
from scripts.planning_v5.runtime import effective_signature
from scripts.grounded_suite import read,sha
from src.schemas import ExperimentResult
from src.registry import get_registry
from src.runner import run_experiment
from src.storage import write_json_atomic


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--run',action='store_true');args=parser.parse_args()
    matrix=read(BASE/'matrix.json')
    paths=[Path(__file__),ROOT/'scripts/quality_v1/selection.py',ROOT/'scripts/matched_v1/data.py',ROOT/'scripts/planning_v5/runtime.py',*sorted((ROOT/'src').rglob('*.py'))]
    contract={'matrix_sha256':sha(BASE/'matrix.json'),'sources':{str(p.relative_to(ROOT)):sha(p) for p in paths},'test_access':False}
    cp=BASE/'confirmation_contract.json'
    if cp.exists():
        if read(cp)!=contract:raise ValueError('Confirmation source changed')
    else:write_json_atomic(cp,contract)
    if not args.run:return
    selections=[];reg=get_registry()
    for case in matrix['cases']:
        b=bundle(case['data_id'],case['seed'])
        if b['split']!=case['split'] or b['data']!=case['data']:raise ValueError('Confirmation data changed')
        for session in [s for s in matrix['sessions'] if s['case_id']==case['case_id']]:
            folder=BASE/'sessions'/session['id'];state_path=folder/'state.json'
            if not state_path.exists():continue
            state=read(state_path)
            if state['status'] not in TERMINAL:continue
            dest=folder/'selection.json'
            if dest.exists():
                selected=read(dest)
                if selected['state_sha256']!=sha(state_path) or selected['contract_sha256']!=sha(cp):raise ValueError('Locked selection source changed')
                selections.append(selected);continue
            candidates=shortlist([ExperimentResult.from_dict(r) for r in state['results']])
            lock={'candidates':[r.to_dict() for r in candidates],'state_sha256':sha(state_path),'contract_sha256':sha(cp)}
            shortlist_path=folder/'shortlist.json'
            if shortlist_path.exists():
                if read(shortlist_path)!=lock:raise ValueError('Shortlist changed')
            else:write_json_atomic(shortlist_path,lock)
            scores={};detail=[]
            for candidate in candidates:
                key=hashlib.sha256(effective_signature(candidate.config,b['X'].shape[1],not bool(b['X'].isna().any().any()),reg).encode()).hexdigest()
                metrics=[]
                for repeat,fold in case['confirmation_folds'].items():
                    path=BASE/'confirmation'/case['case_id']/f'{key}_{repeat}.json'
                    if not path.exists():
                        marker=path.with_suffix('.started')
                        if marker.exists():raise ValueError('Unfinished confirmation trial; inspect before recovery')
                        marker.parent.mkdir(parents=True,exist_ok=True);marker.write_text('CPU trial started')
                        cfg=replace(candidate.config,experiment_id=f'confirm_{key[:12]}_{repeat}')
                        result=run_experiment(cfg,b['X'],b['y'],[(np.array(tr),np.array(va)) for tr,va in fold],list(b['X'].columns),[],timeout=120)
                        write_json_atomic(path,result.to_dict())
                    result=read(path)
                    metrics.append(result['mean_cv_macro_f1'] if result['status']=='success' else None)
                scores[candidate.experiment_id]=metrics
                detail.append({'experiment_id':candidate.experiment_id,'config':candidate.config.to_dict(),'scores':metrics,'cache_key':key})
            winner=confirmation_winner(candidates,scores)
            selected={'session':session,'state_sha256':sha(state_path),'contract_sha256':sha(cp),
                      'selected_config':(winner or candidates[0]).config.to_dict(),
                      'search_incumbent':candidates[0].config.to_dict(),'confirmation_candidates':detail,
                      'confirmation_failed':winner is None,'test_access':False}
            write_json_atomic(dest,selected);selections.append(selected)
            print('Locked',session['id'],selected['selected_config']['model_id'],flush=True)
    write_json_atomic(BASE/'confirmation_progress.json',{'locked_sessions':len(selections),'expected_sessions':63,'test_access':False})
    if len(selections)==63:
        final={'matrix_sha256':sha(BASE/'matrix.json'),'confirmation_contract_sha256':sha(cp),'selections':selections,'initial':[], 'selection_uses_test':False}
        for case in matrix['cases']:
            path=BASE/'initial'/case['case_id']/'result.json'
            final['initial'].append({'case_id':case['case_id'],'config':read(path)['config'],'result_sha256':sha(path)})
        dest=BASE/'test_selections.json'
        if dest.exists():
            if read(dest)!=final:raise ValueError('Global selection lock changed')
        else:write_json_atomic(dest,final)
        print('All 63 search choices and 9 initial LR configurations locked; test gate ready')
    else:print('Locked',len(selections),'of 63; test gate remains closed')


if __name__=='__main__':main()
