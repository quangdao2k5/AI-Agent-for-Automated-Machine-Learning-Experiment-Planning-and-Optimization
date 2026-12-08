"""Merge independently verified references; freeze input-only groups and case membership. No API."""
import json
import sys
from collections import defaultdict, Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.grounded_suite import read,sha,require,OUT as BASE
from scripts.grounded_extension import OUT as EXT
from scripts.attainable_target_gate import verify_hashes,verified_score,check_target
from scripts.grounded_groups import fit_boundaries,classify,GROUPS,VERSION
from src.storage import write_json_atomic

OUT=ROOT/'artifacts/week7/grounded_partition_v1'


def collect_rows():
    rows=[]; manifests={}
    for folder in (BASE,EXT):
        evidence=read(folder/'evidence.json');contract=read(folder/'contract.json')
        require(evidence['contract_sha256']==sha(folder/'contract.json'),'Evidence contract mismatch')
        verify_hashes(ROOT,contract['files']);verify_hashes(ROOT,evidence['result_sha256'])
        manifests[str((folder/'evidence.json').relative_to(ROOT))]=sha(folder/'evidence.json')
        for r in evidence['rows']:
            result=read(ROOT/r['result_file']);score=verified_score(result) if result['status']=='success' else None
            baseline_path=BASE/f"cases/{r['data_id']}/seed_{r['seed']}/baseline.json"
            baseline=verified_score(read(baseline_path))
            require(score==r['witness_cv'] and baseline==r['baseline_cv'],'Wrong evidence score')
            require(result['config']['dataset']==f"openml_{r['data_id']}" and result['config']['seed']==r['seed'],
                    'Result context mismatch')
            require(r['eligible_improvement']==(score is not None and score>baseline),'Wrong target eligibility')
            rows.append(r)
    return rows,manifests


def make_entries(rows):
    by_case=defaultdict(list)
    for r in rows:by_case[r['data_id'],r['seed']].append(r)
    entries=[];private=[]
    for (did,seed),rs in sorted(by_case.items()):
        require(len({r['role'] for r in rs})==1 and len({r['baseline_cv'] for r in rs})==1
                and len({r['split_sha256'] for r in rs})==1,'Incompatible reference context')
        seen_targets=set()
        for r in sorted(rs,key=lambda r:r['source']['run_id']):
            if not r['eligible_improvement'] or r['witness_cv'] in seen_targets:continue
            seen_targets.add(r['witness_cv'])
            req={'request_id':f'case_{did}_{seed}_target_{len(seen_targets)}','role':r['role'],
                 'dataset':f'openml_{did}','seed':seed,'objective':'reach_target','metric':'mean_cv_macro_f1',
                 'baseline_cv':r['baseline_cv'],'target_cv':r['witness_cv']}
            check_target(req['baseline_cv'],req['target_cv'],r['witness_cv'])
            entries.append({'request':req,'metadata':{**r['metadata'],'has_categorical':False}})
            private.append({'request_id':req['request_id'],'reference':r,'reference_cv':r['witness_cv']})
        best=max((r for r in rs if r['witness_cv'] is not None),key=lambda r:r['witness_cv'])
        req={'request_id':f'case_{did}_{seed}_maximize','role':best['role'],'dataset':f'openml_{did}',
             'seed':seed,'objective':'maximize','metric':'mean_cv_macro_f1','baseline_cv':best['baseline_cv']}
        entries.append({'request':req,'metadata':{**best['metadata'],'has_categorical':False}})
        private.append({'request_id':req['request_id'],'reference':best,
                        'reference_cv':max(best['baseline_cv'],best['witness_cv'])})
    return entries,private


def build():
    rows,manifests=collect_rows();entries,private=make_entries(rows)
    calibration=[e for e in entries if e['request']['role']=='calibration']
    partition=fit_boundaries(calibration)
    coverage=defaultdict(list)
    for e in entries:
        group=classify(e['request'],e['metadata'],partition)
        e['group']=group;coverage[e['request']['role'],group].append(e)
    role_datasets={role:{e['request']['dataset'] for e in entries if e['request']['role']==role}
                   for role in ('calibration','validation')}
    require(not role_datasets['calibration'] & role_datasets['validation'],'Dataset role leakage')
    summary=[]
    for role in ('calibration','validation'):
        for group in GROUPS:
            es=coverage[role,group]
            summary.append({'role':role,'group':group,'requests':len(es),
                'datasets':sorted({e['request']['dataset'] for e in es}),
                'unique_datasets':len({e['request']['dataset'] for e in es})})
    partition.update({'status':'partition_frozen_caps_unset','cost_caps_usd':{g:None for g in GROUPS},
         'source_manifests':manifests,'fit_request_ids':[e['request']['request_id'] for e in calibration],
         'numeric_only':True,'classification_is_not_cost_prediction':True})
    policy_path=ROOT/'configs/grounded_partition_v1.json'
    request_path=ROOT/'configs/grounded_requests_v2.json'
    public={'version':'grounded-requests-v2','status':'offline_cases_frozen_no_budget_runs',
            'partition_version':VERSION,'cases':entries}
    # A second invocation verifies reproducibility, never silently changes a frozen file.
    for path,data in [(policy_path,partition),(request_path,public)]:
        if path.exists():require(read(path)==data,'Frozen partition/requests changed; use a new version')
        else:write_json_atomic(path,data)
    evidence={'evaluator_only':private,'source_manifests':manifests,'api_calls':0,'test_evaluated':False}
    write_json_atomic(OUT/'evidence.json',evidence)
    experiment_paths={r['result_file'] for r in rows} | {str((BASE/f"cases/{r['data_id']}/seed_{r['seed']}/baseline.json").relative_to(ROOT)) for r in rows}
    audit={'api_calls':0,'new_api_cost_usd':0,'datasets':len(role_datasets['calibration']|role_datasets['validation']),
           'observed_ml_experiments':len(experiment_paths),
           'ml_statuses':dict(Counter(read(ROOT/p)['status'] for p in experiment_paths)),
           'request_counts':dict(Counter(e['request']['objective'] for e in entries)),
           'coverage':summary,'all_six_groups_present_both_roles':all(c['requests'] for c in summary),
           'all_groups_have_two_datasets_both_roles':all(c['unique_datasets']>=2 for c in summary),
           'cost_policy_validated':False,'partition_sha256':sha(policy_path),'requests_sha256':sha(request_path),
           'audit_sources':{p:sha(ROOT/p) for p in ['scripts/grounded_groups.py','scripts/freeze_grounded_cases.py']}}
    write_json_atomic(OUT/'audit.json',audit)
    lines=['# Phân nhóm yêu cầu đã khóa', '', 'Chưa gán trần USD. Mỗi target có witness; các seed không là dataset độc lập.', '',
           '| Vai trò | Nhóm | Request | Dataset |','| --- | --- | ---: | --- |']
    lines += [f"| {c['role']} | {c['group']} | {c['requests']} | {', '.join(c['datasets'])} |" for c in summary]
    lines += ['', '## Các ngưỡng đạt được', '',
              '| Case | Nhóm | LR | Target | Nguồn | Kết quả |','| --- | --- | ---: | ---: | --- | --- |']
    refs={r['request_id']:r['reference'] for r in private}
    for e in entries:
        r=e['request']
        if r['objective']!='reach_target':continue
        witness=refs[r['request_id']]
        import os
        link=os.path.relpath(ROOT/witness['result_file'],OUT)
        lines.append(f"| {r['request_id']} | {e['group']} | {r['baseline_cv']:.6f} | {r['target_cv']:.6f} | [OpenML]({witness['source']['url']}) | [JSON]({link}) |")
    (OUT/'CATALOG.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps({'boundaries':partition['boundaries'],**{k:audit[k] for k in ['request_counts','all_six_groups_present_both_roles','all_groups_have_two_datasets_both_roles']}}))


if __name__=='__main__':build()
