"""Screen public pipelines and measure witnessed targets on frozen 9-fold dev CV.

No LLM/network calls. Downloaded OpenML JSON is data, never executable code.
Old witnesses/policies remain unchanged. Whole candidate list is locked before fit.
"""
import argparse
from collections import defaultdict
from dataclasses import replace
from importlib.metadata import version
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from sklearn.model_selection import StratifiedGroupKFold
from scripts import grounded_suite as suite, grounded_extension as extension
from scripts.grounded_suite import read, sha, require
from scripts.verify_published_targets import split_fingerprint
from scripts.attainable_target_gate import verified_score, verify_hashes
from scripts.freeze_grounded_cases import collect_rows
from scripts.grounded_groups import data_profile
from scripts.quality_study_v1.repeated import aggregate
from src.data_manager import create_splits, validate_cv_folds
from src.schemas import ExperimentConfig, ExperimentResult, PreprocessingConfig
from src.runner import run_experiment
from src.storage import write_json_atomic

BASE = ROOT / 'artifacts/budget_witness_v3'
SOURCES = BASE / 'sources'
DATASETS = (15, 1485, 1494, 1120, 1489, 1464)
SEEDS = (42, 137, 2026)
EXTRA_RUNS = (10592242, 10592102, 10592172, 10592360, 10592381,
              10593664, 10592311, 2088499, 2088400, 10450578, 10439035)


def verify_measurement_contract(contract):
    """Preserve measured-source hashes; allow only a declared verification-only repair."""
    name='scripts/prepare_budget_witness_v3.py'
    verify_hashes(ROOT,{k:v for k,v in contract['files'].items() if k!=name})
    expected=contract['files'][name]
    if sha(ROOT/name)==expected:
        return
    repair=read(BASE/'verification_only_repair.json')
    require(repair['measured_source_sha256']==expected and
            repair['runtime_sha256']==sha(ROOT/name) and
            sha(BASE/'source_archive'/name)==expected,'Unregistered source change')
    # A verification repair must never silently generate new measurements under
    # the original contract. A new/incomplete matrix needs a new version.
    for c in contract['cases']:
        labels=['baseline']+[str(r['run_id']) for r in contract['candidates'] if r['data_id']==c['data_id']]
        folder=BASE/f"cases/{c['data_id']}/seed_{c['seed']}"
        require(all((folder/f'{label}.json').exists() and
                    all((folder/'parts'/f'{label}_{tag}.json').exists() for tag in ('primary','731','991'))
                    for label in labels),'Verification-only repair cannot fill missing results')


def signature(config):
    d = dict(config) if isinstance(config, dict) else config.to_dict()
    for k in ('dataset', 'seed', 'experiment_id'):
        d.pop(k, None)
    return json.dumps(d, sort_keys=True)


def compile_public(rid, did, columns, seed):
    flow = read(SOURCES / f"flow_{read(SOURCES/f'run_{rid}.json')['run']['flow_id']}.json")['flow']['name']
    old_suite, old_extension = suite.SOURCES, extension.SOURCES
    try:
        suite.SOURCES = extension.SOURCES = SOURCES
        if 'RandomForestClassifier' in flow or 'DecisionTreeClassifier' in flow:
            return suite.compile_reference(rid, did, columns, seed)
        return extension.compile_reference(rid, did, columns, seed)
    finally:
        suite.SOURCES, extension.SOURCES = old_suite, old_extension


def bundle(did, seed):
    X, y, groups, meta = suite.load_numeric_data(did)
    split = create_splits(X, y, groups, seed)
    dx = X.iloc[split['dev_indices']].reset_index(drop=True)
    dy = y.iloc[split['dev_indices']].reset_index(drop=True)
    dg = groups[split['dev_indices']]
    foldsets = {'primary': split['cv_folds']}
    for repeat in (731, 991):
        foldsets[str(repeat)] = list(StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=repeat).split(dx, dy, dg))
    for folds in foldsets.values():
        validate_cv_folds(folds, len(dx), dy.to_numpy(), dg)
        require(all(not dx.iloc[tr].isna().all().any() for tr, _ in folds), 'All-missing training column')
    metadata = {'n_samples': len(dx), 'n_features': len(dx.columns),
                'minority_fraction': float(dy.value_counts(normalize=True).min()),
                'missing_fraction': float(dx.isna().to_numpy().mean()), 'has_categorical': False}
    return dx, dy, split, foldsets, meta, metadata


def staged_sources():
    """Copy only public JSON; preserve and hash every original source file."""
    roots = (suite.SOURCES, extension.SOURCES)
    for rid in EXTRA_RUNS:
        require((SOURCES / f'run_{rid}.json').exists(), f'Missing downloaded run {rid}')
    plans = [read(suite.PLAN), read(extension.PLAN)]
    ids = set(EXTRA_RUNS)
    for plan in plans:
        for task in plan['datasets']:
            if task['data_id'] in DATASETS:
                ids.update(task['run_ids'])
    for rid in sorted(ids):
        name = f'run_{rid}.json'
        if not (SOURCES/name).exists():
            origin = next(p/name for p in roots if (p/name).exists())
            (SOURCES/name).write_bytes(origin.read_bytes())
        fid = read(SOURCES/name)['run']['flow_id']
        name = f'flow_{fid}.json'
        if not (SOURCES/name).exists():
            origin = next(p/name for p in roots if (p/name).exists())
            (SOURCES/name).write_bytes(origin.read_bytes())
    return sorted(ids)


def prepare():
    require(not (BASE/'contract.json').exists(), 'Already frozen; use run/verify, not prepare again')
    collect_rows()  # verify original witnesses before importing any primary fold
    candidates, excluded, datasets = [], [], []
    ids = staged_sources()
    for did in DATASETS:
        X, _, _, _, meta, _ = bundle(did, 42)
        seen = {}
        for rid in ids:
            run = read(SOURCES/f'run_{rid}.json')['run']
            if int(run['input_data']['dataset']['did']) != did:
                continue
            try:
                cfg, source = compile_public(rid, did, list(X.columns), 42)
            except (ValueError, KeyError, StopIteration, TypeError) as exc:
                excluded.append({'data_id': did, 'run_id': rid, 'reason': str(exc),
                                 'url': f'https://www.openml.org/search?type=run&id={rid}'})
                continue
            key = signature(cfg)
            if key in seen:
                excluded.append({'data_id': did, 'run_id': rid, 'reason': 'Equivalent after project seed/n_jobs',
                                 'same_config_as': seen[key]})
                continue
            seen[key] = rid
            candidates.append({'data_id': did, 'run_id': rid, 'config': cfg.to_dict(), 'source': source})
        for seed in SEEDS:
            _, _, split, folds, _, metadata = bundle(did, seed)
            info = {'data_id': did, 'name': meta['dataset'], 'seed': seed, 'role': 'development',
                    'data_sha256': meta['data_sha256'], 'split_sha256': split_fingerprint(split),
                    'foldsets_sha256': split_fingerprint(folds), 'metadata': metadata,
                    'profile': data_profile(metadata), 'test_evaluated': False}
            folder = BASE/f'cases/{did}/seed_{seed}'
            write_json_atomic(folder/'split.json', json.loads(json.dumps(split, default=lambda a:a.tolist())))
            write_json_atomic(folder/'foldsets.json', json.loads(json.dumps(folds, default=lambda a:a.tolist())))
            datasets.append(info)
    sources = [Path(__file__), ROOT/'configs/experiment_space.json', ROOT/'uv.lock',
               ROOT/'scripts/grounded_suite.py', ROOT/'scripts/grounded_extension.py',
               ROOT/'scripts/quality_study_v1/repeated.py', ROOT/'scripts/verify_published_targets.py',
               ROOT/'scripts/attainable_target_gate.py', *sorted((ROOT/'src').rglob('*.py')),
               *sorted(SOURCES.glob('*.json'))]
    sources += [suite.SOURCES/f'data_{did}{suffix}' for did in DATASETS for suffix in ('.arff', '.json')]
    sources += list((BASE/'cases').rglob('*.json'))
    # Bind any old result used for reuse, including its original provenance.
    for folder in (suite.OUT, extension.OUT):
        sources += [folder/'evidence.json', folder/'contract.json']
    contract = {'version': 'budget-witness-v3', 'date': '2026-11-25', 'stage': 'offline_witness_screen',
                'selection': 'Existing six datasets plus explicitly listed public runs; no selection on new local scores',
                'seeds': list(SEEDS), 'candidates': candidates, 'excluded': excluded, 'cases': datasets,
                'score_protocol': '9 dev folds: primary split plus grouped repeats 731/991; same as quality study v7',
                'old_partition_diagnostic_only': True, 'test_access': False, 'llm_api_calls': 0,
                'versions': {p: version(p) for p in ('numpy','pandas','scipy','scikit-learn')},
                'files': {str(p.relative_to(ROOT)):sha(p) for p in sources}}
    write_json_atomic(BASE/'contract.json', contract)
    print(json.dumps({'candidates':len(candidates),'excluded':len(excluded),'cases':len(datasets)}), flush=True)


def reusable_primary(did, seed, cfg, baseline):
    folders = (suite.OUT/f'cases/{did}/seed_{seed}', extension.OUT/f'cases/{did}/seed_{seed}')
    for folder in folders:
        paths = [folder/'baseline.json'] if baseline else sorted(folder.glob('run_*.json'))
        for path in paths:
            if not path.exists() or path.name.endswith('.sha.json'):
                continue
            raw = read(path)
            if raw['status'] != 'success' or signature(ExperimentResult.from_dict(raw).config) != signature(cfg):
                continue
            require(raw['config']['seed']==seed and raw['config']['dataset']==cfg.dataset, 'Reuse context mismatch')
            require(read(path.with_suffix('.sha.json'))['sha256']==sha(path), 'Reuse result changed')
            verified_score(raw)
            return raw, {'reused_from':str(path.relative_to(ROOT)), 'sha256':sha(path)}
    return None


def measure(did):
    contract = read(BASE/'contract.json')
    verify_measurement_contract(contract)
    require(contract['versions'] == {p:version(p) for p in contract['versions']}, 'Library versions changed')
    for case in [c for c in contract['cases'] if c['data_id']==did]:
        seed = case['seed']
        X,y,split,folds,meta,_ = bundle(did,seed)
        require(meta['data_sha256']==case['data_sha256'] and split_fingerprint(split)==case['split_sha256']
                and split_fingerprint(folds)==case['foldsets_sha256'], 'Data/folds changed')
        baseline = ExperimentConfig('logistic_regression', {'C':1.}, PreprocessingConfig(),
                                    dataset=f'openml_{did}', seed=seed, experiment_id='baseline')
        configs = [('baseline', baseline)]
        for c in contract['candidates']:
            if c['data_id']==did:
                cfg, _ = compile_public(c['run_id'], did, list(X.columns), seed)
                require(signature(cfg)==signature(c['config']), 'Source config changed')
                configs.append((str(c['run_id']),cfg))
        for label,cfg in configs:
            folder = BASE/f'cases/{did}/seed_{seed}'
            final = folder/f'{label}.json'
            parts=[];start=time.perf_counter()
            for tag,ff in folds.items():
                path = folder/'parts'/f'{label}_{tag}.json'
                stamp=path.with_suffix('.receipt.json')
                if path.exists():
                    require(read(stamp)['sha256']==sha(path), 'Saved result changed')
                    raw=read(path)
                else:
                    reuse = reusable_primary(did,seed,cfg,label=='baseline') if tag=='primary' else None
                    if reuse:
                        raw,provenance=reuse
                    else:
                        raw=run_experiment(cfg,X,y,ff,list(X.columns),[],timeout=120).to_dict()
                        provenance={'new_cpu_measurement':True}
                    write_json_atomic(path,raw)
                    write_json_atomic(stamp,{'sha256':sha(path), 'folds_sha256':split_fingerprint(ff), **provenance})
                suite.validate_result_context(raw,did,seed,{'cv_folds':ff})
                require(signature(ExperimentResult.from_dict(raw).config)==signature(cfg), 'Part config differs')
                require(read(stamp)['folds_sha256']==split_fingerprint(ff), 'Receipt folds differ')
                parts.append(ExperimentResult.from_dict(raw))
            result=aggregate(cfg,parts,time.perf_counter()-start).to_dict()
            if final.exists():
                # Duration is not recomputed evidence: verify numerical/config identity.
                saved=read(final)
                require(all(saved[k]==result[k] for k in result if k not in ('elapsed_seconds','timestamp')), 'Aggregate changed')
            else:
                write_json_atomic(final,result)
            print(json.dumps({'dataset':did,'seed':seed,'source':label,'status':result['status'],
                              'nine_fold_f1':result['mean_cv_macro_f1']}),flush=True)


def summarize():
    contract=read(BASE/'contract.json');verify_measurement_contract(contract)
    old=read(ROOT/'configs/grounded_partition_v1.json')['boundaries']
    rows=[];missing=[]
    for case in contract['cases']:
        did,seed=case['data_id'],case['seed'];folder=BASE/f'cases/{did}/seed_{seed}'
        labels=['baseline']+[str(c['run_id']) for c in contract['candidates'] if c['data_id']==did]
        if any(not (folder/f'{label}.json').exists() for label in labels):
            missing.append({'data_id':did,'seed':seed});continue
        baseline=read(folder/'baseline.json');base=baseline['mean_cv_macro_f1']
        values=[]
        for c in contract['candidates']:
            if c['data_id']!=did:continue
            r=read(folder/f"{c['run_id']}.json")
            values.append({'run_id':c['run_id'],'score':r['mean_cv_macro_f1'],'status':r['status'],
                           'eligible':r['status']=='success' and base is not None and r['mean_cv_macro_f1']>base,
                           'source_url':c['source']['url'], 'result':str((folder/f"{c['run_id']}.json").relative_to(ROOT))})
        targets=sorted({v['score'] for v in values if v['eligible']})
        p=[(v-base)/(1-base) for v in targets] if base is not None and base<1 else []
        rows.append({**case,'baseline':base,'references':values,'targets':targets,
                     'has_pair':len(targets)>=2,
                     'crosses_old_boundary':bool(p and min(p)<=old[case['profile']]<max(p))})
    receipts=[read(p) for p in (BASE/'cases').rglob('*.receipt.json')]
    summary={'status':'complete_offline_screen' if not missing else 'partial', 'rows':rows,'missing':missing,
             'new_cpu_three_fold_measurements':sum(r.get('new_cpu_measurement',False) for r in receipts),
             'reused_primary_measurements':sum('reused_from' in r for r in receipts),
             'api_calls':0,'new_api_cost_usd':0,'test_evaluated':False,'live_matrix_ready':False,
             'contract_sha256':sha(BASE/'contract.json'),
             'result_sha256':{str(p.relative_to(ROOT)):sha(p) for p in (BASE/'cases').rglob('*.json')},
             'limitations':['Old partition is diagnostic only; nine-fold score does not refit its old three-fold boundaries',
                            'Six development datasets, no new untouched confirmation datasets in this screen']}
    write_json_atomic(BASE/'evidence.json',summary)
    print(json.dumps({k:v for k,v in summary.items() if k not in ('rows','result_sha256')},indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('stage',choices=['prepare','run','summarize'])
    parser.add_argument('--dataset',type=int,choices=DATASETS)
    args=parser.parse_args()
    if args.stage=='prepare':prepare()
    elif args.stage=='run':
        require(args.dataset is not None,'Specify dataset');measure(args.dataset)
    else:summarize()
