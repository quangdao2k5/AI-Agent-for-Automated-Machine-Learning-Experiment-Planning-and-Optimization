"""Expanded fit on disclosed old data, then locked new-dataset confirmation."""
import argparse
from contextlib import ExitStack
import fcntl
import json
import math
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.grounded_runtime_v4 import runtime
from scripts.grounded_runtime.runner import Bundle
from scripts.budget_v2.transport_isolated import IsolatedConnectionClient
from scripts.grounded_runtime.budget import prior_spend,spend
from scripts.grounded_suite import load_numeric_data,read,sha
from scripts.grounded_groups import data_profile
from scripts.run_budget_calibration import read_rows
from scripts.verify_published_targets import split_fingerprint
from scripts.finalize_grounded_budget_v2 import analyze_folder
from src.schemas import ExperimentConfig,PreprocessingConfig,ExperimentResult
from src.data_manager import create_splits
from src.runner import run_experiment
from src.storage import write_json_atomic
BASE=ROOT/'artifacts/week7/budget_policy_v2_confirmation'
CASES=[(1471,731),(1471,991),(1038,731),(1487,991)]

def freeze_plan():
    source=ROOT/'artifacts/week7/budget_recovery_v2/replay/replay.json';replay=read(source)
    groups={}
    for g in replay['groups']:
        if not g['group'].startswith('maximize'):
            groups[g['group']]={'cap_usd':g['candidate_cap_usd'],'fit_scope':'original target calibration'};continue
        eligible=[c for c in replay['cases'] if c['group']==g['group'] and c['first_quality'] is not None]
        # Former validation trajectories are explicitly development data now.
        cap=math.ceil(max(c['first_quality']['admission_cap_usd'] for c in eligible)*1000-1e-10)/1000
        groups[g['group']]={'cap_usd':cap,'fit_case_ids':[c['case_id'] for c in eligible],
                            'fit_scope':'expanded development including former validation; no independent claim on these cases'}
    recovery=ROOT/'artifacts/week7/budget_recovery_v2'
    config=dict(read(recovery/'contract.json')['config'])
    paths=[recovery/'ledger.jsonl',recovery/'continuation_01/ledger.jsonl',recovery/'continuation_02/ledger.jsonl']
    config['prior_ledgers'] += [{'path':str(p.relative_to(ROOT)),'sha256':sha(p)} for p in paths]
    assert abs(float(prior_spend(ROOT,config))-3.8118493)<1e-9
    config.update(stage_cap_usd=.8,max_stage_api_attempts=120)
    plan={'version':'budget-policy-v2-confirmation','groups':groups,'config':config,'cases':CASES,
          'input_profile':read(recovery/'contract.json')['profile'],'fit_source_sha256':sha(source),
          'collection_cap_per_case':.2,'collection_cap_stage':.8,
          'quality_rule':'>=95% gain of full 24-slot trajectory; no-gain completed cases reported separately as baseline retained',
          'acceptance_rule':'at least 80% evaluable cases in EACH Maximize group; with 2 cases requires 2/2; no population guarantee',
          'failure_rule':'no adjustment using confirmation outcomes; keep failed/censored cases visible',
          'data_caveat':'EEG/Ozone have temporal origins; frozen random group-aware CV evaluates tabular optimization only, not future-time prediction',
          'sources':{**runtime.source_hashes(),str(Path(__file__).relative_to(ROOT)):sha(Path(__file__)),
                     **{str(p.relative_to(ROOT)):sha(p) for p in (ROOT/'scripts/budget_v2').glob('*.py')}},
          'data_sources':{str(p.relative_to(ROOT)):sha(p) for did,_ in CASES for p in [ROOT/f'artifacts/week7/grounded_suite_v1/sources/data_{did}.{ext}' for ext in ['arff','json']]}}
    plan=json.loads(json.dumps(plan))
    p=BASE/'plan.json'
    if p.exists():assert read(p)==plan,'Frozen plan changed'
    else:write_json_atomic(p,plan)
    return plan

def load_new(did,seed,prepare=False):
    X,y,groups,meta=load_numeric_data(did);split=create_splits(X,y,groups,seed)
    ids=split['dev_indices'];X=X.iloc[ids].reset_index(drop=True);y=y.iloc[ids].reset_index(drop=True)
    folder=BASE/'baselines'/f'{did}_{seed}';path=folder/'baseline.json'
    cfg=ExperimentConfig('logistic_regression',{'C':1.0},PreprocessingConfig(),dataset=f'openml_{did}',seed=seed,experiment_id=f'{did}_{seed}_baseline')
    if not path.exists():
        if not prepare:raise ValueError('Prepare baseline before live run')
        folder.mkdir(parents=True,exist_ok=True)
        result=run_experiment(cfg,X,y,split['cv_folds'],list(X.columns),[],timeout=120)
        assert result.status=='success',result.error_message
        write_json_atomic(path,result.to_dict());write_json_atomic(folder/'baseline.sha.json',{'sha256':sha(path)})
        write_json_atomic(folder/'split.json',json.loads(json.dumps(split,default=lambda a:a.tolist())))
    assert sha(path)==read(folder/'baseline.sha.json')['sha256']
    assert split_fingerprint(split)==split_fingerprint(read(folder/'split.json'))
    baseline=ExperimentResult.from_dict(read(path));assert baseline.config==cfg
    md={'n_samples':len(X),'n_features':len(X.columns),'has_categorical':False,
        'minority_fraction':float(y.value_counts(normalize=True).min()),'missing_fraction':float(X.isna().to_numpy().mean())}
    case={'request':{'request_id':f'new_{did}_{seed}_maximize','role':'validation','dataset':f'openml_{did}',
          'seed':seed,'objective':'maximize','metric':'mean_cv_macro_f1','baseline_cv':baseline.mean_cv_macro_f1},
          'metadata':md,'group':'maximize__'+data_profile(md)}
    return Bundle(case,X,y,split['cv_folds'],list(X.columns),baseline,{'data_sha256':meta['data_sha256'],
          'split_sha256':split_fingerprint(split),'baseline_sha256':sha(path),'test_evaluated':False})

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--live',action='store_true');args=parser.parse_args()
    BASE.mkdir(parents=True,exist_ok=True);plan=freeze_plan()
    bundles=[load_new(d,s,prepare=not args.live) for d,s in CASES]
    assert [b.case['group'] for b in bundles]==['maximize__numeric']*2+['maximize__structured']*2
    if not args.live:
        write_json_atomic(BASE/'preflight.json',{'cases':[b.case for b in bundles],'prior_upper_usd':float(prior_spend(ROOT,plan['config']))})
        print('Prepared 4 cases; locked caps', {g:r['cap_usd'] for g,r in plan['groups'].items()});return
    with ExitStack() as stack:
        for p in sorted({(ROOT/r['path']).parent/'.lock' for r in plan['config']['prior_ledgers']}|{BASE/'.lock'}):
            f=stack.enter_context(p.open('a'));fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for name,digest in plan['sources'].items():
            assert sha(ROOT/name)==digest
            target=BASE/'source_archive'/name;target.parent.mkdir(parents=True,exist_ok=True)
            if not target.exists():target.write_bytes((ROOT/name).read_bytes())
            assert sha(target)==digest
        for b in bundles:
            cid=b.case['request']['request_id'];folder=BASE/'live'/cid
            if (folder/'summary.json').exists() and read(folder/'summary.json')['status']=='completed':continue
            if (folder/'session.json').exists():raise ValueError('Review interrupted session before any retry')
            client=IsolatedConnectionClient(ROOT,plan['config'],BASE/'ledger.jsonl',cid,
                profile=plan['input_profile'],case_cap=plan['collection_cap_per_case'])
            print('Starting',cid,flush=True)
            try:result=runtime.run_case(b,client,folder,plan['config'])
            finally:
                rows=read_rows(BASE/'ledger.jsonl')
                write_json_atomic(BASE/'cost.json',{'known_usd':float(spend(rows,False)),'upper_usd':float(spend(rows)),
                    'study_upper_usd':float(prior_spend(ROOT,plan['config'])+spend(rows))})
            write_json_atomic(folder/'analysis.json',analyze_folder(folder,read_rows(BASE/'ledger.jsonl')))
            print(json.dumps(result),flush=True)
            if result['status']!='completed':break

if __name__=='__main__':main()
