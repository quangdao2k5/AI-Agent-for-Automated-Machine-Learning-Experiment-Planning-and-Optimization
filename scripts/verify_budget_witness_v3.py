"""Verify all CPU receipts, rebuild nine-fold scores and export evaluator-only pairs."""
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.prepare_budget_witness_v3 import BASE,signature,verify_measurement_contract
from scripts.grounded_suite import read,sha,require,validate_result_context
from scripts.attainable_target_gate import verify_hashes
from scripts.quality_study_v1.repeated import aggregate
from scripts.verify_published_targets import split_fingerprint
from src.schemas import ExperimentResult
from src.storage import write_json_atomic


def score_pair(baseline, candidates, cut):
    """Use measured, successful public references only. Do not invent thresholds."""
    values=sorted({c['score'] for c in candidates if c['status']=='success' and c['score']>baseline})
    if len(values)<2:
        return None
    low,high=values[0],values[-1]
    p_low,p_high=(low-baseline)/(1-baseline),(high-baseline)/(1-baseline)
    return {'low_target':low,'high_target':high,'p_low':p_low,'p_high':p_high,
            'crosses_old_boundary':p_low<=cut<p_high,
            'low_witness_run':min(c['run_id'] for c in candidates if c['score']==low and c['status']=='success'),
            'high_witness_run':min(c['run_id'] for c in candidates if c['score']==high and c['status']=='success')}


def verify():
    contract=read(BASE/'contract.json');evidence=read(BASE/'evidence.json')
    verify_measurement_contract(contract);verify_hashes(ROOT,evidence['result_sha256'])
    require(evidence['contract_sha256']==sha(BASE/'contract.json'),'Contract changed')
    require(not evidence['missing'] and len(evidence['rows'])==len(contract['cases']),'Incomplete measurement matrix')
    pairs=[];verified=0
    cuts=read(ROOT/'configs/grounded_partition_v1.json')['boundaries']
    for case in contract['cases']:
        did,seed=case['data_id'],case['seed'];folder=BASE/f'cases/{did}/seed_{seed}'
        folds=read(folder/'foldsets.json')
        require(split_fingerprint(folds)==case['foldsets_sha256'],'Foldsets changed')
        cs=[c for c in contract['candidates'] if c['data_id']==did]
        labels=['baseline']+[str(c['run_id']) for c in cs]
        results={}
        for label in labels:
            final=read(folder/f'{label}.json');cfg=ExperimentResult.from_dict(final).config
            if label=='baseline':
                require(cfg.model_id=='logistic_regression' and cfg.hyperparameters=={'C':1.0},'Wrong baseline')
            else:
                expected=next(c['config'] for c in cs if str(c['run_id'])==label)
                require(signature(cfg)==signature(expected),'Reference configuration changed')
            parts=[]
            # Preserve the declared repetition order explicitly.
            for tag in ('primary','731','991'):
                ff=folds[tag]
                path=folder/'parts'/f'{label}_{tag}.json';receipt=read(path.with_suffix('.receipt.json'))
                require(receipt['sha256']==sha(path) and receipt['folds_sha256']==split_fingerprint(ff),'Receipt changed')
                if 'reused_from' in receipt:
                    require(sha(ROOT/receipt['reused_from'])==receipt['sha256'],'Reused original changed')
                raw=read(path);validate_result_context(raw,did,seed,{'cv_folds':ff})
                require(signature(ExperimentResult.from_dict(raw).config)==signature(cfg),'Wrong fold config')
                parts.append(ExperimentResult.from_dict(raw));verified+=1
            recomputed=aggregate(cfg,parts,final['elapsed_seconds']).to_dict()
            require(all(final[k]==recomputed[k] for k in final if k!='timestamp'),
                    'Nine-fold aggregate mismatch')
            results[label]=final
        baseline=results['baseline']['mean_cv_macro_f1']
        rr=[{'run_id':c['run_id'],'status':results[str(c['run_id'])]['status'],
             'score':results[str(c['run_id'])]['mean_cv_macro_f1']} for c in cs]
        pair=score_pair(baseline,rr,cuts[case['profile']]) if baseline is not None else None
        pairs.append({'data_id':did,'dataset':case['name'],'seed':seed,'profile':case['profile'],
                      'baseline':baseline,'pair':pair,
                      'eligible_targets':sum(r['status']=='success' and baseline is not None and r['score']>baseline for r in rr)})
    coverage=[]
    for profile in ('numeric','structured'):
        datasets=sorted({p['data_id'] for p in pairs if p['profile']==profile})
        all_three=[d for d in datasets if all(p['pair'] and p['pair']['crosses_old_boundary'] for p in pairs if p['data_id']==d)]
        any_pair=[d for d in datasets if any(p['pair'] for p in pairs if p['data_id']==d)]
        coverage.append({'profile':profile,'screened_datasets':datasets,'datasets_with_any_pair':any_pair,
                         'datasets_crossing_boundary_all_three_seeds':all_three,
                         'minimum_three_matched_datasets_met':len(all_three)>=3})
    verification={'status':'verified_offline_reference_measurements','three_fold_results_verified':verified,
                  'nine_fold_results_verified':verified//3,'pairs':pairs,'coverage':coverage,
                  'api_calls':0,'test_evaluated':False,'live_matrix_ready':False,
                  'reason':'Matched multi-dataset target coverage and fresh confirmation set are not complete',
                  'evidence_sha256':sha(BASE/'evidence.json'),'verifier_sha256':sha(Path(__file__))}
    write_json_atomic(BASE/'verification.json',verification)
    lines=['# Witness trên giao thức 9 fold — sàng lọc 25/11/2026','',
           'Target là macro-F1 đo lại từ cấu hình công khai trong registry; không phải accuracy công bố. Cùng 3 seed × (3 fold chính + 3 fold seed 731 + 3 fold seed 991). Không mở test.', '',
           '| Dataset | Seed | LR | Target thấp | Target cao | Qua ngưỡng cũ? |',
           '| --- | ---: | ---: | ---: | ---: | --- |']
    for r in pairs:
        p=r['pair'];low=f"{p['low_target']:.6f}" if p else '—';high=f"{p['high_target']:.6f}" if p else '—'
        status=('Có' if p['crosses_old_boundary'] else 'Không') if p else f"Chỉ {r['eligible_targets']} target cải thiện"
        lines.append(f"| {r['dataset']} | {r['seed']} | {r['baseline']:.6f} | {low} | {high} | {status} |")
    lines+=['','Ngưỡng cũ chỉ dùng chẩn đoán: nó được fit bằng score 3 fold trước đây, chưa trở thành partition v3 đã xác nhận. Không đổi tên hai target cùng phía thành hai nhóm khác nhau.', '',
            f"Đã kiểm tra {verified} kết quả 3 fold, tổng hợp thành {verified//3} kết quả 9 fold. {evidence['new_cpu_three_fold_measurements']} khối 3 fold đo mới, {evidence['reused_primary_measurements']} khối dùng lại. API LLM: 0 USD.", '',
            'Chưa mở hiệu chỉnh USD: phải bổ sung nguồn/cặp hợp lệ hoặc sửa cách phân tầng trên development trước, đồng thời tách dataset xác nhận mới. Không bỏ QSAR hay đổi LR để biến nguồn yếu thành target hợp lệ.', '',
            '[Toàn bộ nguồn/cấu hình/loại trừ khóa trước khi đo](contract.json) · [Kết quả và hash](evidence.json) · [Kiểm tra và coverage](verification.json)']
    (BASE/'RESULTS.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps({k:v for k,v in verification.items() if k!='pairs'},indent=2))


if __name__=='__main__':verify()
