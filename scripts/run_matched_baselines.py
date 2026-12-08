"""CPU comparators, with journal replay and cached TPE observations on duplicates."""
import sys
import argparse
import fcntl
from pathlib import Path
from dataclasses import replace
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.matched_v1.data import BASE,bundle
from scripts.grounded_suite import read,sha
from scripts.planning_v5.runtime import effective_signature
from src.storage import write_json_atomic,get_best_so_far
from src.registry import get_registry
from src.validator import normalize_config,validate_config
from src.schemas import ExperimentResult
from src.runner import run_experiment
from src.proposers.random_search import RandomSearchProposer
from src.proposers.optuna_search import OptunaSearchProposer
from src.proposers.rule_based import RuleBasedProposer


def run(session,case,b,initial,folder,*,recover_cpu=False):
    reg=get_registry()
    factory={'random_search':RandomSearchProposer,'optuna_tpe':OptunaSearchProposer,'rule_based':RuleBasedProposer}
    prop=factory[session['method']](f"openml_{case['data_id']}",case['seed'])
    key=lambda c:effective_signature(c,b['X'].shape[1],not bool(b['X'].isna().any().any()),reg)
    path=folder/'state.json';folder.mkdir(parents=True,exist_ok=True)
    state=read(path) if path.exists() else {'session':session,'results':[initial.to_dict()],'events':[],'status':'running'}
    if state['session']!=session or state['results'][0]!=initial.to_dict():raise ValueError('Baseline resume changed')
    if state['status'] in ('completed','invalid_output_stop'):return
    generated=prop.propose([],24)
    if key(generated)!=key(initial.config):raise ValueError('Initial proposal differs')
    prop.observe(replace(initial,config=generated,experiment_id=generated.experiment_id))
    history=[initial];cache={key(initial.config):initial}
    result_by_id={r['experiment_id']:ExperimentResult.from_dict(r) for r in state['results']}
    replay=0;attempts=0
    while len(history)<24:
        generated=normalize_config(prop.propose(history,24-len(history)),reg)
        signature=key(generated)
        if replay<len(state['events']):
            event=state['events'][replay];replay+=1
            if event['turn']!=len(history)+1 or event['signature']!=signature:raise ValueError('Deterministic replay diverged')
            if event['status']=='executed':
                result=result_by_id[event['config']['experiment_id']]
                prop.observe(replace(result,config=generated,experiment_id=generated.experiment_id))
                history.append(result);cache[signature]=result;attempts=0;continue
            if event['status']=='cached':
                prop.observe(replace(cache[signature],config=generated,experiment_id=generated.experiment_id));attempts+=1;continue
            if event['status']=='rejected':
                prop.reject(generated,event['reason']);attempts+=1;continue
            if event['status']=='executing' and not recover_cpu:raise ValueError('Inspect interrupted baseline CPU trial before recovery')
        else:
            event={'turn':len(history)+1,'signature':signature,'status':'proposed'}
            state['events'].append(event);replay+=1
        if signature in cache:
            if session['method']=='optuna_tpe':
                prop.observe(replace(cache[signature],config=generated,experiment_id=generated.experiment_id))
                event['status']='cached';event['cached_from']=cache[signature].experiment_id
            else:
                prop.reject(generated,'Equivalent configuration already attempted')
                event.update(status='rejected',reason='Equivalent configuration already attempted')
            attempts+=1
        else:
            valid=validate_config(generated,reg,min(len(tr) for tr,_ in b['folds']))
            if not valid.is_valid:
                reason='; '.join(valid.errors);prop.reject(generated,reason)
                event.update(status='rejected',reason=reason);attempts+=1
            else:
                config=replace(generated,experiment_id=f'turn_{len(history)+1:02d}')
                if event['status']=='executing':event['cpu_recoveries']=event.get('cpu_recoveries',0)+1
                event.update(status='executing',config=config.to_dict());write_json_atomic(path,state)
                result=run_experiment(config,b['X'],b['y'],b['folds'],list(b['X'].columns),[],timeout=120)
                if result.config!=config:raise ValueError('Baseline execution binding mismatch')
                prop.observe(replace(result,config=generated,experiment_id=generated.experiment_id))
                history.append(result);cache[signature]=result;state['results'].append(result.to_dict())
                event['status']='executed';attempts=0
                print(session['id'],len(history),config.model_id,result.status,flush=True)
        write_json_atomic(path,state)
        if attempts>=100:state['status']='invalid_output_stop';break
    if len(history)==24:state['status']='completed'
    state['best_cv']=get_best_so_far(history).mean_cv_macro_f1
    write_json_atomic(path,state)


def main():
    p=argparse.ArgumentParser();p.add_argument('--run',action='store_true');p.add_argument('--limit',type=int,default=27);p.add_argument('--recover-cpu',action='store_true');args=p.parse_args()
    if not 1<=args.limit<=27:raise ValueError('Invalid prefix')
    matrix=read(BASE/'matrix.json')
    sources=[Path(__file__),ROOT/'scripts/matched_v1/data.py',ROOT/'scripts/planning_v5/runtime.py',*sorted((ROOT/'src').rglob('*.py'))]
    contract={'matrix_sha256':sha(BASE/'matrix.json'),'sources':{str(p.relative_to(ROOT)):sha(p) for p in sources}}
    cp=BASE/'baselines_contract.json'
    if cp.exists():
        if read(cp)!=contract:raise ValueError('Baseline source changed')
    else:
        write_json_atomic(cp,contract)
        for name in contract['sources']:
            dest=BASE/'source_archive'/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes((ROOT/name).read_bytes())
    if not args.run:return
    with (BASE/'.cpu.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for s in [s for s in matrix['sessions'] if s['cap_usd']==0][:args.limit]:
            case=next(c for c in matrix['cases'] if c['case_id']==s['case_id'])
            b=bundle(case['data_id'],case['seed'])
            if b['data']!=case['data'] or b['split']!=case['split']:raise ValueError('Baseline data changed')
            initial=ExperimentResult.from_dict(read(BASE/'initial'/case['case_id']/'result.json'))
            run(s,case,b,initial,BASE/'sessions'/s['id'],recover_cpu=args.recover_cpu)


if __name__=='__main__':main()
