"""Generate tables only from the completed, locked development comparison."""
import sys,statistics
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.grounded_suite import read,sha
from scripts.quality_study_v1.repeated import BASE
from scripts.evaluate_quality_study import session_inputs
from scripts.grounded_runtime.budget import spend
from src.storage import write_json_atomic
LABELS={'with_feedback':'LLM có feedback','without_feedback':'LLM không feedback','random_search':'Random Search','optuna_tpe':'Optuna TPE','rule_based':'Theo luật','initial_lr':'LR khởi tạo'}

def counts(deltas):
    return {'wins':sum(x>1e-12 for x in deltas),'ties':sum(abs(x)<=1e-12 for x in deltas),'losses':sum(x< -1e-12 for x in deltas),'mean_delta':statistics.mean(deltas)}

def main():
    c=read(BASE/'contract.json');result=read(BASE/'comparison.json')
    if not result['complete'] or len(result['rows'])!=72 or not all(a['passed'] for a in result['audits']):raise ValueError('Need completed verified study')
    rows=result['rows'];per_case=[]
    for case in c['cases']:
        scores={m:statistics.mean(r['audit_cv'] for r in rows if r['case_id']==case['case_id'] and r['method']==m) for m in LABELS}
        per_case.append({'case_id':case['case_id'],'dataset':case['data']['name'],'seed':case['seed'],'means':scores})
    contrasts={m:counts([r['means']['with_feedback']-r['means'][m] for r in per_case]) for m in LABELS if m!='with_feedback'}
    selection_gap={m:statistics.mean(r['search_cv']-r['audit_cv'] for r in rows if r['method']==m) for m in LABELS}
    session_rows=[];gains={'with_feedback':[],'without_feedback':[]};mechanics={m:{'responses':0,'executed':0,'rejected':0,'rejected_usage_usd':0.,'errors':Counter(),'prompt_tokens':0,'completion_tokens':0} for m in gains}
    for s in c['sessions']:
        folder,receipts,unknown=session_inputs(s);state=read(folder/'state.json');h=state['results']
        successful=[r for r in h if r['status']=='success']
        if s['method'] in gains:
            first=max(r['mean_cv_macro_f1'] for r in h[:8] if r['status']=='success')
            final=max(r['mean_cv_macro_f1'] for r in successful)
            gains[s['method']].append(final-first)
            paid=[r for r in receipts if r['status']=='response']
            events=[e for e in state['events'] if e['status']!='budget_exhausted']
            if len(events)!=len(paid):raise ValueError('Cannot assign API cost to events')
            stats=mechanics[s['method']]
            for e,r in zip(events,paid):
                stats['responses']+=1;stats['prompt_tokens']+=r['prompt_tokens'];stats['completion_tokens']+=r['completion_tokens']
                if e['status']=='executed':stats['executed']+=1
                elif e['status']=='rejected':
                    stats['rejected']+=1;stats['rejected_usage_usd']+=r['cost_usd'];stats['errors'][e['error']]+=1
                else:raise ValueError('Unexpected finalized event')
        session_rows.append({'session':s['id'],'method':s['method'],'trials':len(h),'status':state['status'],
            'ml_failures':len(h)-len(successful),'usage_usd':float(spend(receipts,False)),
            'budget_usd':float(spend(receipts)),'cap_usd':s['cap_usd'],'unknown_requests':len(unknown),
            'rejected_outputs':sum(e['status']=='rejected' for e in state['events']),
            'selection_path':str((folder/'selection.json').relative_to(ROOT))})
    gain_summary={m:{'sessions':len(v),'improved_sessions':sum(x>1e-12 for x in v),'mean_search_cv_gain_after_first_8':statistics.mean(v)} for m,v in gains.items()}
    snapshot=read(BASE/'quota_interruption_snapshot.json')
    for name,digest in snapshot['ledger_sources'].items():
        if sha(ROOT/name)!=digest:raise ValueError('Original interruption receipt changed')
    analysis={'scope':'Development audit only; pairs and folds are correlated','comparison_sha256':sha(BASE/'comparison.json'),
        'per_case':per_case,'paired_case_contrasts':contrasts,'search_gain_after_initial_coverage':gain_summary,'output_mechanics':mechanics,'search_minus_audit_mean':selection_gap,
        'sessions':session_rows,'usage_since_credit_resume_usd':round(result['usage_usd']-snapshot['known_usage_usd'],10)}
    write_json_atomic(BASE/'analysis.json',analysis)
    names={43:'Haberman',1068:'PC1',1467:'Climate'};datasets={case['data_id']:case['data']['name'] for case in c['cases']}
    lines=['# Kết quả kiểm chứng development — 19/11/2026','',
        'Đủ 36 phiên LLM + 27 baseline CPU. Điểm dưới đây là CV kiểm tra sau khóa cấu hình; không phải test độc lập. Giữ cả phiên dừng sớm.','',
        '| Phương pháp | Haberman | PC1 | Climate | Trung bình |','|---|---:|---:|---:|---:|']
    for method,label in LABELS.items():
        vals=[next(r['mean_audit_cv'] for r in result['per_dataset'] if r['dataset']==datasets[d] and r['method']==method) for d in names]
        lines.append('| '+label+' | '+' | '.join(f'{x:.6f}' for x in vals+[result['means'][method]])+' |')
    lines+=['','Mỗi dataset lấy trung bình ba seed; mỗi seed LLM lấy trung bình hai lần lặp. Điểm toàn bộ đặt trọng số bằng nhau cho ba dataset.','',
        '## So sánh trên chín cặp dataset/seed','',
        'Lấy trung bình hai lần lặp LLM trước khi so sánh. Thắng/hòa/thua là mô tả số cặp, không phải kiểm định ý nghĩa thống kê.','',
        '| Đối chứng | Chênh có feedback − đối chứng | Thắng | Hòa | Thua |','|---|---:|---:|---:|---:|']
    for method,d in contrasts.items():lines.append(f'| {LABELS[method]} | {d["mean_delta"]:+.6f} | {d["wins"]} | {d["ties"]} | {d["losses"]} |')
    p=result['paired_counts'];lines += ['',f'Ở cấp case/lần lặp: có feedback thắng/hòa/thua không feedback **{p["wins"]}/{p["ties"]}/{p["losses"]} trên 18 cặp**. Các cặp dùng chung dataset, không độc lập.','',
        '## Từng dataset/seed','', '| Dataset | Seed | Feedback | Không feedback | Random | TPE | Luật | LR |','|---|---:|---:|---:|---:|---:|---:|---:|']
    for row in per_case:lines.append(f'| {row["dataset"]} | {row["seed"]} | '+' | '.join(f'{row["means"][m]:.6f}' for m in LABELS)+' |')
    lines += ['','## Mức cải thiện trong tìm kiếm','',
        'So sánh best-CV chín fold sau tám cấu hình đầu với best-CV cuối phiên. Đây là điểm dùng để tìm kiếm, không thay cho audit chất lượng.','',
        '| Nhánh | Số phiên cải thiện thêm | Tăng best-CV trung bình |','|---|---:|---:|']
    for m,g in gain_summary.items():lines.append(f'| {LABELS[m]} | {g["improved_sessions"]}/{g["sessions"]} | {g["mean_search_cv_gain_after_first_8"]:.6f} |')
    lines+=['','## Đầu ra thực thi được','',
        'Tách lỗi schema/cấu hình khỏi chất lượng lời giải thích. Request lỗi hạ tầng chưa nhận phản hồi không được tính thành lỗi đề xuất của LLM.','',
        '| Nhánh | Response | Đề xuất đã chạy ML | Bị từ chối | Usage của đề xuất bị từ chối (USD) |','|---|---:|---:|---:|---:|']
    for m,a in mechanics.items():lines.append(f'| {LABELS[m]} | {a["responses"]} | {a["executed"]} | {a["rejected"]} | {a["rejected_usage_usd"]:.8f} |')
    lines += ['','## Chi phí và trạng thái','',
        f'- Usage phát sinh từ lúc nối tiếp sau nạp credit: **{analysis["usage_since_credit_resume_usd"]:.8f} USD**.',
        f'- Usage toàn ma trận, gồm pilot được tận dụng: **{result["usage_usd"]:.8f} USD**. Phần thực chạy thêm ngoài pilot: **{result["new_usage_usd"]:.8f} USD**.',
        f'- Tổng tính vào ngân sách: **{result["budget_usd"]:.8f} USD**, gồm {result["retained_unknown_requests"]} request cũ giữ nguyên khoản tiền vì chưa có usage. Không coi đó là chi phí đã được nhà cung cấp xác nhận.',
        '- Chi phí tính theo usage và bảng giá đã khóa trong contract, chưa đối soát hóa đơn. Không so tốc độ CPU từ các lượt cache với lượt refit.',
        '', '| Phiên | Lượt ML | Trạng thái | Usage USD | Tính vào ngân sách USD | Trần USD |','|---|---:|---|---:|---:|---:|']
    for s in session_rows:
        if not s['cap_usd']:continue
        path=Path(s['selection_path']);relative=Path(__import__('os').path.relpath(ROOT/path,BASE))
        lines.append(f'| [{s["session"]}]({relative}) | {s["trials"]} | {s["status"]} | {s["usage_usd"]:.8f} | {s["budget_usd"]:.8f} | {s["cap_usd"]:.3f} |')
    lines += ['', '## Bằng chứng', '', '- [Kết quả và kiểm tra](comparison.json), [phân tích từng case](analysis.json), [khóa cấu hình trước audit](audit_selection_lock.json).',
        '- [Sáu ví dụ quyết định cố định](fixed_decision_examples.json): minh họa lý do/hành động và lỗi diễn giải; không phải điểm rubric đại diện toàn bộ ma trận.',
        '- [Protocol](../../docs/QUALITY_REPLICATION_STUDY.md).']
    (BASE/'RESULTS.md').write_text('\n'.join(lines)+'\n')
    print({'case_contrasts':contrasts,'search_gains':gain_summary,'usage_since_resume':analysis['usage_since_credit_resume_usd']})
if __name__=='__main__':main()
