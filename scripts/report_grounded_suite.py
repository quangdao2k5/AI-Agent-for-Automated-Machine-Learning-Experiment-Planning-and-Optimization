"""Audit exported requests and report task coverage; never executes ML or an LLM."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.grounded_suite import OUT, PLAN, read, sha, require
from scripts.attainable_target_gate import verify_hashes, check_target
from scripts.request_policy_core import classify
from src.storage import write_json_atomic


def audit_requests(requests, private):
    refs = {r['request_id']: r for r in private}
    require(len(refs) == len(private) == len(requests), 'Missing/duplicate request evidence')
    require(len({r['request_id'] for r in requests}) == len(requests), 'Duplicate request IDs')
    for r in requests:
        require(set(r) <= {'request_id', 'role', 'dataset', 'seed', 'objective', 'metric', 'baseline_cv', 'target_cv'},
                'Unexpected solution-bearing field in public request')
        require(r['request_id'] in refs, 'Missing request reference')
        evidence = refs[r['request_id']]['reference']
        require(r['dataset'] == f"openml_{evidence['data_id']}" and r['seed'] == evidence['seed']
                and r['role'] == evidence['role'] and r['baseline_cv'] == evidence['baseline_cv']
                and r['metric'] == 'mean_cv_macro_f1', 'Request context mismatch')
        if r['objective'] == 'reach_target':
            check_target(r['baseline_cv'], r['target_cv'], evidence['witness_cv'])
            require(r['target_cv'] == evidence['witness_cv'], 'Target must be the full measured value')
        else:
            require(r['objective'] == 'maximize' and 'target_cv' not in r, 'Invented maximize threshold')
            require(refs[r['request_id']]['reference_cv'] == max(r['baseline_cv'], evidence['witness_cv']),
                    'Invalid best-known reference')
    return refs


def main():
    plan = read(PLAN)
    evidence = read(OUT/'evidence.json')
    require(evidence['contract_sha256'] == sha(OUT/'contract.json'), 'Contract changed')
    verify_hashes(ROOT, read(OUT/'contract.json')['files'])
    verify_hashes(ROOT, evidence['result_sha256'])
    requests = read(ROOT/'configs/grounded_requests_v1.json')['requests']
    refs = audit_requests(requests, evidence['evaluator_only'])
    require(len({t['data_id'] for t in plan['datasets']}) == len(plan['datasets']), 'Dataset reused across roles')
    dataset_hashes = {r['data_id']: r['data_sha256'] for r in evidence['rows']}
    require(len(set(dataset_hashes.values())) == len(dataset_hashes), 'Identical data snapshot reused')
    coverage = defaultdict(lambda: {'request_count': 0, 'datasets': set()})
    for r in requests:
        row = refs[r['request_id']]['reference']
        metadata = {**row['metadata'], 'has_categorical': False}
        # Only a diagnostic mapping to the historical classifier, NOT budget routing.
        adapted = {**r, 'metric': 'macro_f1', 'objective': 'target' if r['objective'] == 'reach_target' else 'maximize'}
        try:
            group = classify(adapted, metadata)
        except ValueError:
            group = 'outside_old_pressure_range'
        cell = coverage[(r['role'], group)]
        cell['request_count'] += 1
        cell['datasets'].add(row['dataset'])
    groups = [f'{goal}__{kind}' for goal in ['target_modest', 'target_stretch', 'maximize']
              for kind in ['numeric', 'structured']]
    for role in ('calibration', 'validation'):
        for group in groups:
            coverage[(role, group)]
    coverage_rows = [{'role': role, 'group': group, 'request_count': c['request_count'],
                      'unique_datasets': len(c['datasets']), 'datasets': sorted(c['datasets'])}
                     for (role, group), c in sorted(coverage.items())]
    results = [read(ROOT/p) for p in evidence['result_sha256']
               if Path(p).name == 'baseline.json' or Path(p).name.startswith('run_')]
    expected = len(plan['seeds'])*sum(1+len(t['run_ids']) for t in plan['datasets'])
    require(len(results) == expected, 'Incomplete planned experiment matrix')
    statuses = dict(Counter(r['status'] for r in results))
    target_datasets = {r['dataset'] for r in requests if r['objective'] == 'reach_target'}
    audit = {'api_calls': 0, 'test_evaluated': False, 'datasets': len(plan['datasets']),
             'dataset_roles': dict(Counter(t['role'] for t in plan['datasets'])),
             'planned_ml_experiments': expected, 'observed_ml_experiments': len(results), 'statuses': statuses,
             'request_counts': dict(Counter(r['objective'] for r in requests)),
             'datasets_with_improvement_targets': len(target_datasets),
             'evidence_sha256': sha(OUT/'evidence.json'), 'request_sha256': sha(ROOT/'configs/grounded_requests_v1.json'),
             'audit_source_sha256': {p: sha(ROOT/p) for p in
                                    ['scripts/report_grounded_suite.py', 'scripts/request_policy_core.py',
                                     'tests/test_grounded_suite.py', 'tests/test_attainable_targets.py']},
             'coverage_analysis_only': coverage_rows,
             'all_six_groups_present_in_both_partitions': all(c['unique_datasets'] for c in coverage_rows if c['group'] in groups),
             'new_budget_policy_validated': False,
             'limitations': ['Numeric features only; no categorical coverage', 'Repeated seeds are not independent datasets',
                             'OpenML community runs are not automatically peer-reviewed results',
                             'Madelon is a published synthetic benchmark',
                             'MAGIC is Monte Carlo simulated data',
                             'APS original train/test are pooled and repartitioned; not the official challenge test protocol',
                             'Dataset roles are a proposal; no Agent validation has happened']}
    write_json_atomic(OUT/'audit.json', audit)
    lines = ['# Bảng nguồn → cấu hình → kết quả → target', '',
        'Bộ mới có 11 dataset, chưa gộp Spambase đã đo trước. Điểm là macro-F1 CV đo lại bằng project; bảng làm tròn 6 chữ số, JSON giữ toàn bộ độ chính xác. Đây là kết quả cấu hình tham chiếu, chưa phải kết quả Agent.', '',
        '| Dataset / vai trò | Nguồn run | Seed | LR | Cấu hình tham chiếu | Target cải thiện | Kết quả thô |',
        '| --- | --- | ---: | ---: | ---: | --- | --- |']
    for row in evidence['rows']:
        target = f"{row['witness_cv']:.6f}" if row['eligible_improvement'] else 'Không dùng: chưa hơn LR hoặc lỗi'
        score = f"{row['witness_cv']:.6f}" if row['witness_cv'] is not None else row['witness_status']
        baseline = f"{row['baseline_cv']:.6f}" if row['baseline_cv'] is not None else row['baseline_status']
        result_path = Path(row['result_file']).relative_to(OUT.relative_to(ROOT))
        model = read(ROOT/row['result_file'])['config']['model_id']
        lines.append(f"| {row['dataset']} / {row['role']} | [{model} — {row['source']['run_id']}]({row['source']['url']}) | {row['seed']} | {baseline} | {score} | {target} | [JSON]({result_path}) |")
    lines += ['', '## Độ phủ theo bộ phân nhóm cũ (chỉ để kiểm tra)', '',
              '| Vai trò | Nhóm | Số request | Dataset phân biệt |', '| --- | --- | ---: | --- |']
    for c in coverage_rows:
        lines.append(f"| {c['role']} | {c['group']} | {c['request_count']} | {', '.join(c['datasets']) or 'Chưa có'} |")
    lines += ['', 'Số request không phải số dataset độc lập. Nhóm ngoài miền pressure cũ được giữ nguyên target và báo riêng; không giảm target để vừa nhóm. Trường hợp maximize được đánh giá bằng khoảng cách tới kết quả tốt nhất đã đo trong LR và các cấu hình tham chiếu, không gọi đó là tối ưu toàn cục.', '',
              '[Nguồn, config, metadata, checksum và bằng chứng từng request](evidence.json) · [Audit](audit.json)']
    (OUT/'CATALOG.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps({k: audit[k] for k in ['datasets', 'statuses', 'request_counts', 'datasets_with_improvement_targets',
                                          'all_six_groups_present_in_both_partitions']}))


if __name__ == '__main__':
    main()
