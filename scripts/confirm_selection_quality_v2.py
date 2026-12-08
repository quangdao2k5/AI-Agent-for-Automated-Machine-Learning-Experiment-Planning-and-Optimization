"""Compare fixed shortlist sizes on development, then audit on two new CV seeds.

No API; every method receives the same selection rule. Original outputs immutable.
"""
import sys,argparse,hashlib,json,fcntl
from pathlib import Path
from dataclasses import replace
import numpy as np
from sklearn.model_selection import StratifiedGroupKFold
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_planning_v6 import BASE as V6,OLD,freeze as freeze_v6
from scripts.matched_v1.data import bundle
from scripts.selection_quality_v2.policy import shortlist
from scripts.quality_v1.selection import confirmation_winner
from scripts.planning_v6.decision import key
from scripts.grounded_suite import read,sha,validate_result_context
from src.data_manager import validate_cv_folds
from src.schemas import ExperimentResult
from src.runner import run_experiment
from src.storage import write_json_atomic
BASE=ROOT/'artifacts/selection_quality_v2_development'
AUDIT_SEEDS=(1103,2207)


def freeze():
    v6=freeze_v6();old=read(OLD/'matrix.json');sessions=[]
    for case in v6['cases']:
        for s in old['sessions']:
            if s['case_id']!=case['case_id'] or s['repeat']!=1:continue
            sessions.append({'version':'v1','session':s,'source':str((OLD/'sessions'/s['id']).relative_to(ROOT))})
        for s in v6['sessions']:
            if s['case_id']==case['case_id']:sessions.append({'version':'v6','session':s,'source':str((V6/'sessions'/s['id']).relative_to(ROOT))})
    assert len(sessions)==21
    contract={'scope':'development retrospective selection comparison','cases':v6['cases'],'sessions':sessions,
              'audit_seeds':list(AUDIT_SEEDS),'shortlist_size':6,'test_access':False,'api_calls':0,
              'confirmation_contracts':{str(p.relative_to(ROOT)):sha(p) for p in (OLD/'confirmation_contract.json',V6/'confirmation_contract.json')},
              'states':{s['source']+'/state.json':sha(ROOT/s['source']/'state.json') for s in sessions},
              'sources':{str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'scripts/selection_quality_v2/policy.py',ROOT/'scripts/quality_v1/selection.py',ROOT/'scripts/matched_v1/data.py',*sorted((ROOT/'src').rglob('*.py'))]}}
    path=BASE/'contract.json'
    if path.exists():
        if read(path)!=contract:raise ValueError('Selection study changed')
    else:write_json_atomic(path,contract)
    return contract


def measured(config,case,b,folds,tag,*,allow_prior=True):
    digest=hashlib.sha256(key(config,b['metadata']).encode()).hexdigest()
    path=BASE/'measurements'/case['case_id']/f'{digest}_{tag}.json'
    if not path.exists():
        reused=False
        if allow_prior:
            for origin in (V6,OLD):
                oldpath=origin/'confirmation'/case['case_id']/f'{digest}_{tag}.json'
                if oldpath.exists():
                    raw=read(oldpath)
                    if key(ExperimentResult.from_dict(raw).config,b['metadata'])!=key(config,b['metadata']):raise ValueError('Cache configuration mismatch')
                    validate_result_context(raw,case['data_id'],case['seed'],{'cv_folds':folds})
                    write_json_atomic(path,raw);write_json_atomic(path.with_suffix('.source.json'),{'path':str(oldpath.relative_to(ROOT)),'sha256':sha(oldpath)});reused=True;break
        if not reused:
            marker=path.with_suffix('.started')
            if marker.exists():raise ValueError('Unfinished CPU trial; inspect before recovery')
            marker.parent.mkdir(parents=True,exist_ok=True);marker.write_text('CPU started')
            cfg=replace(config,experiment_id=f'select_{digest[:12]}_{tag}')
            raw=run_experiment(cfg,b['X'],b['y'],[(np.array(tr),np.array(va)) for tr,va in folds],list(b['X'].columns),[],timeout=120).to_dict()
            write_json_atomic(path,raw)
    raw=read(path);validate_result_context(raw,case['data_id'],case['seed'],{'cv_folds':folds})
    return {'score':raw['mean_cv_macro_f1'] if raw['status']=='success' else None,'path':str(path.relative_to(ROOT)),'sha256':sha(path)}


def select(case,b,item,contract):
    dest=BASE/'selections'/item['version']/item['session']['id']/'selection.json'
    if dest.exists():return read(dest)
    state=read(ROOT/item['source']/'state.json');h=[ExperimentResult.from_dict(r) for r in state['results']]
    picked=shortlist(h);details=[];scores={}
    for r in picked:
        ms=[measured(r.config,case,b,folds,tag) for tag,folds in case['confirmation_folds'].items()]
        scores[r.experiment_id]=[m['score'] for m in ms]
        details.append({'result':r.to_dict(),'measurements':ms})
    winner=confirmation_winner(picked,scores)
    old=read(ROOT/item['source']/'selection.json')
    out={'item':item,'candidates':details,'selected_config':(winner or picked[0]).config.to_dict(),
         'original_selected_config':old['selected_config'],'confirmation_failed':winner is None,
         'contract_sha256':sha(BASE/'contract.json')}
    write_json_atomic(dest,out);print('Selected',item['version'],item['session']['id'],out['selected_config']['model_id'],flush=True);return out


def audit_selected(case,b,contract):
    # All decisions for this case locked before even constructing audit folds.
    items=[s for s in contract['sessions'] if s['session']['case_id']==case['case_id']]
    paths=[BASE/'selections'/s['version']/s['session']['id']/'selection.json' for s in items]
    if not all(p.exists() for p in paths):raise ValueError('Missing selection lock')
    locks={str(p.relative_to(ROOT)):sha(p) for p in paths}
    cp=BASE/'audit_locks'/f"{case['case_id']}.json"
    if cp.exists():
        if read(cp)!=locks:raise ValueError('Selections changed after audit')
    else:write_json_atomic(cp,locks)
    groups=b['X'].groupby(list(b['X'].columns),dropna=False,sort=False).ngroup().to_numpy()
    folds={}
    for seed in AUDIT_SEEDS:
        f=list(StratifiedGroupKFold(n_splits=3,shuffle=True,random_state=seed).split(b['X'],b['y'],groups))
        validate_cv_folds(f,len(b['X']),b['y'].to_numpy(),groups);folds[str(seed)]=[[tr.tolist(),va.tolist()] for tr,va in f]
    rows=[]
    for item,path in zip(items,paths):
        selection=read(path)
        for label,field in (('original_3','original_selected_config'),('expanded_6','selected_config')):
            cfg=ExperimentResult.from_dict({'experiment_id':selection[field]['experiment_id'],'config':selection[field],'status':'success'}).config
            ms=[measured(cfg,case,b,f,'audit_'+tag,allow_prior=False) for tag,f in folds.items()]
            values=[m['score'] for m in ms]
            rows.append({'dataset':case['data']['name'],'case_id':case['case_id'],'method':item['session']['method'],
                 'version':item['version'],'selection':label,'config':cfg.to_dict(),'audit_cv':sum(values)/2 if all(x is not None for x in values) else None,'measurements':ms})
    write_json_atomic(BASE/'audit'/f"{case['case_id']}.json",{'rows':rows,'folds':folds,'lock_sha256':sha(cp),'test_access':False})


def main():
    p=argparse.ArgumentParser();p.add_argument('--case',type=int,choices=(43,1068,1467));p.add_argument('--run',action='store_true');args=p.parse_args()
    contract=freeze()
    if not args.run:print('21 selections; 0 API; 6-candidate policy and audit seeds frozen');return
    if args.case is None:raise ValueError('Choose exactly one case')
    case=next(c for c in contract['cases'] if c['data_id']==args.case);b=bundle(args.case,42)
    folder=BASE/'case_locks';folder.mkdir(parents=True,exist_ok=True)
    with (folder/str(args.case)).open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for item in [s for s in contract['sessions'] if s['session']['case_id']==case['case_id']]:select(case,b,item,contract)
        audit_selected(case,b,contract)
    print('Done',args.case,flush=True)

if __name__=='__main__':main()
