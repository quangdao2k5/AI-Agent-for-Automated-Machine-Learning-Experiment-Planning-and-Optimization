"""Render conclusions from frozen policy and completed pilot artifacts, without API calls."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts import finalize_grounded_budget_v3 as f
from scripts.resolve_grounded_budget import resolve
from src.storage import write_json_atomic

LABELS={
 'target_lower_gap__numeric':'Đạt ngưỡng, khoảng cải thiện thấp hơn — A',
 'target_higher_gap__numeric':'Đạt ngưỡng, khoảng cải thiện cao hơn — A',
 'target_lower_gap__structured':'Đạt ngưỡng, khoảng cải thiện thấp hơn — B',
 'target_higher_gap__structured':'Đạt ngưỡng, khoảng cải thiện cao hơn — B',
 'maximize__numeric':'Maximize — A','maximize__structured':'Maximize — B'}


def main():
    plan=f.read(f.PLAN);policy=f.read(f.POLICY)
    if f.read(f.BASE/'validation/live_contract.json')['policy_sha256']!=f.sha(f.POLICY):raise ValueError('Policy changed after validation started')
    if policy['model']!=plan['execution']['model']:raise ValueError('Model or price changed')
    cal=f.read(f.BASE/'calibration_cases.json')
    tail=ROOT/'artifacts/week7/grounded_budget_final_tail/validation'
    if f.read(tail/'live_contract.json')['policy_sha256']!=f.sha(f.POLICY):raise ValueError('Tail policy changed')
    val=f.audit_stage(f.BASE/'validation')['cases']+f.audit_stage(tail)['cases']
    for row in val:
        if row['status']=='interrupted':
            if row['case_id']!='case_1494_42_maximize' or f.amount(row['upper_usd'])+f.reservation(plan['execution'])<=f.amount(policy['groups'][row['group']]['cap_usd']):raise ValueError('Unresolved interruption')
            row['disposition']='API timeout; no budget for another reserved request; retained in validation denominator'
    if set(r['case_id'] for r in val)!=set(plan['validation_ids']):raise ValueError('Incomplete validation')
    if any(r['status'] not in f.TERMINAL and not r.get('disposition') for r in val):raise ValueError('Validation still running')
    if f.derive_policy(cal,plan)!=policy['groups']:raise ValueError('Policy is not derived from calibration')
    for name,digest in policy['calibration_artifact_hashes'].items():
        if f.sha(ROOT/name)!=digest:raise ValueError('Calibration changed')
    catalog={c['request']['request_id']:c for c in f.read(ROOT/'configs/grounded_requests_v2.json')['cases']}
    for r in val:
        cap=policy['groups'][r['group']]['cap_usd']
        if f.amount(r['upper_usd'])>f.amount(cap):raise ValueError('Case cap exceeded')
        c=catalog[r['case_id']]
        if resolve(c['request'],c['metadata'])['api_cap_usd']!=cap:raise ValueError('Routing mismatch')
    cfg=f.stage_config('validation')
    ledgers=[ROOT/e['path'] for e in cfg['prior_ledgers']]+[f.BASE/'validation/ledger.jsonl',tail/'ledger.jsonl']
    if len(set(ledgers))!=len(ledgers):raise ValueError('Duplicate ledger')
    known=sum((f.spend(f.read_rows(p),False) for p in ledgers),f.amount(0))
    upper=sum((f.spend(f.read_rows(p)) for p in ledgers),f.amount(0))
    if upper>f.amount(5):raise ValueError('Study cap exceeded')
    groups=[]
    for g,label in LABELS.items():
        cr=[r for r in cal if r['group']==g];vr=[r for r in val if r['group']==g]
        evidence=policy['groups'][g]['evidence'];basis=max(e['needed_upper_usd'] for e in evidence)
        groups.append({'group':g,'label':label,'cap_usd':policy['groups'][g]['cap_usd'],
            'basis_max_upper_usd':basis,'reserve_usd':float(f.reservation(plan['execution'])),
            'calibration_n':len(cr),'calibration_datasets':len(set(r['dataset'] for r in cr)),
            'calibration_targets_met':sum(r['target_met'] for r in cr),
            'validation_n':len(vr),'validation_datasets':len(set(r['dataset'] for r in vr)),
            'validation_targets_met':sum(r['target_met'] for r in vr),
            'validation_improved':sum(r['gain_cv']>0 for r in vr),
            'all_validation_within_cap':True,'validation_cases':[r['case_id'] for r in vr]})
    result={'status':'pilot_operating_caps_finalized_and_heldout_evaluated','policy_sha256':f.sha(f.POLICY),
        'groups':groups,'calibration':cal,'validation':val,
        'maximize_sensitivity':{str(q):{g:v['cap_usd'] for g,v in f.derive_policy(cal,{**plan,'maximize_gain_retained':q}).items() if g.startswith('maximize')} for q in (.90,.95,1.0)},
        'study_known_usd':float(known),
        'study_conservative_usd':float(upper),'study_remaining_usd':float(f.amount(5)-upper),
        'new_this_completion_known_usd':float(f.spend(f.read_rows(tail/'ledger.jsonl'),False)+sum((f.spend(f.read_rows(f.BASE/s/'ledger.jsonl'),False) for s in ('calibration','validation')),f.spend(f.read_rows(ROOT/plan['reuse_interrupted_calibration']/'ledger.jsonl'),False)+f.spend(f.read_rows(ROOT/plan['reuse_second_calibration']/'ledger.jsonl'),False))),
        'validation_new_ml_runs':sum(r['new_ml_runs'] for r in val),'validation_successful_ml_runs':sum(r['successful_ml_runs'] for r in val),
        'validation_target_hits':sum(r['target_met'] for r in val),'validation_target_n':sum(r['objective']=='reach_target' for r in val),
        'validation_maximize_improved':sum(r['objective']=='maximize' and r['gain_cv']>0 for r in val),
        'validation_maximize_n':sum(r['objective']=='maximize' for r in val),
        'unknown_api_attempts':sum(r['status']=='unknown' for p in ledgers for r in f.read_rows(p)),
        'all_validation_within_cap':True,'full_reasoning_semantics_verified':False,
        'validation_policy_hash_verified':True,'general_target_success_guaranteed':False,'heldout_95pct_gain_retention_verified':False,
        'ledger_sha256':{str(p.relative_to(ROOT)):f.sha(p) for p in ledgers}}
    write_json_atomic(f.BASE/'conclusions.json',result)
    lines=['# Trần đã chốt và kết quả xác nhận của pilot','','Policy được khóa trước các phiên xác nhận; không chỉnh trần theo kết quả xác nhận.','',
           '| Nhóm | Trần API/phiên | Chi phí căn cứ lớn nhất | Hiệu chỉnh (case/dataset) | Xác nhận |',
           '| --- | ---: | ---: | ---: | --- |']
    for g in groups:
        quality=(f"{g['validation_targets_met']}/{g['validation_n']} đạt target" if g['group'].startswith('target') else
                 f"{g['validation_improved']}/{g['validation_n']} cải thiện LR")
        lines.append(f"| {g['label']} | ${g['cap_usd']:.2f} | ${g['basis_max_upper_usd']:.8f} | {g['calibration_n']}/{g['calibration_datasets']} | {quality}; {g['validation_datasets']} dataset |")
    lines += ['',f"Tổng đợt mới: **{known:.8f} USD theo usage / {upper:.8f} USD bảo thủ**, còn **{f.amount(5)-upper:.8f} USD**.",
        'Trần = làm tròn lên cent (căn cứ lớn nhất + 0,022548 USD dự phòng request). Căn cứ target là phí lần đầu đạt; phiên chưa đạt giữ chi phí toàn phiên và ghi bị giới hạn. Căn cứ maximize là phí lần đầu giữ 95% phần cải thiện của quỹ đạo hiệu chỉnh; riêng MAGIC gián đoạn lấy toàn bộ phí bảo thủ (gồm reservation timeout), không giả định đã quan sát đầy đủ 24 kết quả.',
        '', '## Từng phiên xác nhận','',
        '| Case | Nhóm | LR | Target | Best CV | Gain | API | ML đạt/tổng | USD thực | USD bảo thủ | Trần | Kết thúc |',
        '| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |']
    for r in val:
        target='maximize' if r['target_cv'] is None else f"{r['target_cv']:.6f}"
        import os
        path=os.path.relpath(ROOT/r['folder'],f.BASE)
        lines.append(f"| [{r['case_id']}]({path}/decisions.jsonl) | {r['group']} | {r['baseline_cv']:.6f} | {target} | {r['best_cv']:.6f} | {r['gain_cv']:.6f} | {r['api_calls']} | {r['successful_ml_runs']}/{r['new_ml_runs']} | {r['known_usd']:.8f} | {r['upper_usd']:.8f} | {policy['groups'][r['group']]['cap_usd']:.2f} | {r['status']} |")
    lines += ['', '## Độ nhạy với phần lợi ích giữ lại (chỉ hiệu chỉnh)','',
        '| Phần gain giữ lại | Maximize A | Maximize B |', '| --- | ---: | ---: |']
    for q,caps in result['maximize_sensitivity'].items():
        lines.append(f"| {float(q)*100:.0f}% | ${caps['maximize__numeric']:.2f} | ${caps['maximize__structured']:.2f} |")
    lines += ['', 'Đây là phân tích offline từ cùng log; tiêu chí chọn vẫn là 95% đã khóa, không thay sau xác nhận.', '', '## Phạm vi kết luận','',
        '- Chốt được sáu **trần vận hành** và thực thi chúng trên dataset riêng. Không gọi trần là bảo đảm chất lượng; tỷ lệ đạt/không đạt được giữ đầy đủ trong bảng.',
        '- Maximize xác nhận chỉ đo gain trong ngân sách, chưa có quỹ đạo dài hơn cùng phiên để xác nhận giữ 95% lợi ích ngoài mẫu.',
        '- Model/prompt/registry/splits/giá đã khóa; mẫu pilot còn nhỏ, seed trên cùng dataset phụ thuộc. Không khẳng định tối ưu toàn cục hoặc tổng quát hóa trên test.',
        '- Ngân sách chỉ gồm API, không phải giá thuê CPU hoặc toàn bộ chi phí nghiên cứu. Các phiên cũ có lỗi vẫn có trong ledger tổng, không dùng để fit policy.',
        '', '[Kết luận máy đọc được](conclusions.json) · [Policy](../../../configs/grounded_cost_policy_v1.json) · [Quy tắc và căn cứ](../../../docs/GROUNDED_CAP_METHOD.md)']
    (f.BASE/'RESULTS.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('groups','calibration','validation','ledger_sha256')},indent=2))

if __name__=='__main__':main()
