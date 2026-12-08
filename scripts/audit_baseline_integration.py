"""Replay frozen baseline proposals against recorded results; never fit or call API."""
import sys
import inspect
from collections import Counter
from dataclasses import replace
from pathlib import Path
import optuna

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.grounded_suite import read, sha
from scripts.planning_v6.decision import key
from src.schemas import ExperimentResult
from src.registry import get_registry
from src.validator import normalize_config, validate_config
from src.proposers.random_search import RandomSearchProposer
from src.proposers.optuna_search import OptunaSearchProposer
from src.proposers.rule_based import RuleBasedProposer
from src.storage import write_json_atomic


def audit():
    base = ROOT/'artifacts/quality_study_v1'
    c = read(base/'contract.json'); output=[]
    factories={'random_search':RandomSearchProposer,'optuna_tpe':OptunaSearchProposer,'rule_based':RuleBasedProposer}
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    for s in c['sessions']:
        if s['method'] not in factories: continue
        path=base/'sessions'/s['id']/'state.json'; state=read(path)
        results=[ExperimentResult.from_dict(r) for r in state['results']]
        metadata=read(base/'sessions'/s['case_id']/'with_feedback/repeat_1/state.json')['events'][0]['supplied']['dataset']
        prop=factories[s['method']](results[0].config.dataset, results[0].config.seed)
        initial=normalize_config(prop.propose([],24),get_registry())
        assert key(initial,metadata)==key(results[0].config,metadata)
        prop.observe(replace(results[0],config=initial,experiment_id=initial.experiment_id))
        history=[results[0]]; known={key(results[0].config,metadata):results[0]}; by_id={r.experiment_id:r for r in results}
        for e in state['events']:
            cfg=normalize_config(prop.propose(history,24-len(history)),get_registry())
            assert key(cfg,metadata)==e['signature']
            assert validate_config(cfg,get_registry()).is_valid
            if e['status']=='executed':
                r=by_id[e['config']['experiment_id']]
                assert key(cfg,metadata)==key(r.config,metadata)
                prop.observe(replace(r,config=cfg,experiment_id=cfg.experiment_id))
                history.append(r);known[key(cfg,metadata)]=r
            elif e['status']=='cached':
                r=known[key(cfg,metadata)]
                assert r.experiment_id==e['cached_from']
                prop.observe(replace(r,config=cfg,experiment_id=cfg.experiment_id))
            elif e['status']=='rejected': prop.reject(cfg,e['reason'])
            else: raise AssertionError('Unfinished baseline event')
        assert len(history)==len(results)==24
        output.append({'session':s['id'],'state_sha256':sha(path),'events':dict(Counter(e['status'] for e in state['events'])),
                       'ml_results':len(history),'replay':'pass',
                       'optuna_trials':len(prop._study.trials) if s['method']=='optuna_tpe' else None})
    # Official random sampler can use the identical conditional adapter.
    official=OptunaSearchProposer('probe',42)
    official._study=optuna.create_study(direction='maximize',sampler=optuna.samplers.RandomSampler(seed=42))
    h=[];counts=Counter()
    for i in range(512):
        cfg=official.propose(h,24)
        assert validate_config(cfg,get_registry()).is_valid
        counts[cfg.model_id]+=1
        r=ExperimentResult(cfg.experiment_id,cfg,'success',mean_cv_macro_f1=.5)
        official.observe(r);h=[r]
    result={'scope':'integration and deterministic replay only; no performance comparison or new fits',
            'optuna_version':optuna.__version__, 'default_startup_trials':inspect.signature(optuna.samplers.TPESampler).parameters['n_startup_trials'].default,
            'configured_startup_trials':5, 'sessions':output,
            'official_random_adapter':{'valid_samples':512,'model_counts':dict(counts),'no_training':True},
            'source_sha256':{str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'src/proposers/optuna_search.py',ROOT/'src/proposers/random_search.py',ROOT/'scripts/run_matched_baselines.py']}}
    write_json_atomic(ROOT/'artifacts/quality_diagnosis_v1/baseline_integration_audit.json',result)
    print('PASS',len(output),'baseline replays; 512 valid official RandomSampler configurations; no ML/API')


if __name__=='__main__': audit()
