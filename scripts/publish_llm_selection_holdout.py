"""Record the completed Raisin model selection and its provenance."""
from scripts.verify_llm_selection_holdout import BASE, ROOT, MODELS, runtime, study
from scripts.attainable_target_gate import verify_hashes
from scripts.grounded_suite import read, require, sha
from src.storage import write_json_atomic

NAMES={'nano':'GPT‑5.4 nano low','mini':'GPT‑5 mini low'}
REPORT='061-llm-selection-holdout-raisin.md'


def decimal(value, digits=4):
    return f'{value:.{digits}f}'.replace('.',',')


def main():
    with runtime():
        contract=study.contract()
    analysis=read(BASE/'analysis.json')
    audit=read(BASE/'all_audit.json')
    lock=read(BASE/'locked_configs.json')
    require(analysis['contract_sha256']==audit['contract_sha256']==sha(BASE/'contract.json'),
            'Contract mismatch')
    require(audit['passed'] and audit['counts']['sessions']==len(analysis['results'])==4,'Incomplete audit')
    require(lock['audit_sha256']==sha(BASE/'all_audit.json') and
            analysis['locked_configs_sha256']==sha(BASE/'locked_configs.json'),'Selection lock changed')
    verify_hashes(ROOT,audit['source_sha256'])
    selected=analysis['selected']
    other=next(m for m in MODELS if m!=selected)
    gap=analysis['models'][selected]['test_macro_f1']-analysis['models'][other]['test_macro_f1']
    chosen={'version':'selected-llm-holdout-v1','date':'2026-11-29',
            'model':contract['models'][selected],'input_profile':contract['profiles'][selected],
            'selection_rule':contract['llm_selection'],'runtime':'planning_v7_with_four_rejection_repair',
            'scope':'one new numeric binary classification dataset, Maximize A',
            'policy_path':'configs/grounded_cost_policy_v4.json',
            'policy_sha256':sha(ROOT/'configs/grounded_cost_policy_v4.json'),
            'normal_output_tokens':contract['normal_output_tokens'],'repair_output_tokens':contract['repair_output_tokens'],
            'max_ml_slots':contract['max_slots'],'max_requests':contract['max_requests'],
            'active_by_default':False,
            'evidence':'artifacts/model_selection_holdout/analysis.json',
            'evidence_sha256':sha(BASE/'analysis.json')}
    write_json_atomic(ROOT/'configs/selected_llm_holdout_v1.json',chosen)
    peak=analysis['models'][selected]['test_macro_f1']
    conclusion=(f'Chọn **{NAMES[selected]}** với macro-F1 test trung bình **{decimal(peak,6)}**. '
                f'Chênh lệch so với {NAMES[other]} là **{decimal(100*gap,3)} điểm phần trăm**.')
    rows=[
        '# 061 — Kiểm chứng hai LLM đứng đầu trên Raisin','',
        '**Ngày:** 29/11/2026  ',
        '**Trạng thái:** đã hoàn tất bốn phiên và chốt model.','',
        '## Kết quả chính','',conclusion,'',
        '| Seed | Model | Pipeline chọn theo CV | CV macro-F1 | Test macro-F1 | Lượt ML gồm LR | Chi phí tính vào ngân sách (USD) |',
        '| --- | --- | --- | ---: | ---: | ---: | ---: |']
    for r in analysis['results']:
        rows.append(f"| {r['seed']} | {NAMES[r['model']]} | {r['selected_config']['model_id']} | "
                    f"{decimal(r['cv_macro_f1'],6)} | {decimal(r['test_macro_f1'],6)} | {r['slots']} | "
                    f"{decimal(r['budget_usd'],8)} |")
    rows.extend(['','| Model | CV trung bình | Test trung bình | Tổng lượt ML gồm LR | Chi phí tính vào ngân sách (USD) |','| --- | ---: | ---: | ---: | ---: |'])
    for model in MODELS:
        result=analysis['models'][model]
        sessions=[r for r in analysis['results'] if r['model']==model]
        rows.append(f"| {NAMES[model]} | {decimal(result['cv_macro_f1'],6)} | {decimal(result['test_macro_f1'],6)} | "
                    f"{sum(r['slots'] for r in sessions)} | {decimal(sum(r['budget_usd'] for r in sessions),8)} |")
    seed_winners=[]
    for seed in sorted({r['seed'] for r in analysis['results']}):
        pair=sorted((r for r in analysis['results'] if r['seed']==seed),key=lambda r:r['test_macro_f1'],reverse=True)
        if pair[0]['test_macro_f1']>pair[1]['test_macro_f1']:
            seed_winners.append(f"{NAMES[pair[0]['model']]} dẫn ở seed {seed}")
        else:
            seed_winners.append(f"hai model bằng điểm ở seed {seed}")
    rows.extend(['', 'Kết quả theo seed cho thấy '+ ' và '.join(seed_winners)+
                 '. Chênh lệch trung bình rất nhỏ. Lựa chọn áp dụng đúng quy tắc đã khóa từ trước, với bằng chứng về độ ổn định còn hạn chế.'])
    rows.extend([
        '',
        '## Cách làm','',
        '- Chọn Raisin từ UCI vì phù hợp phân loại nhị phân dạng bảng và chưa tìm thấy trong lịch sử thực nghiệm của dự án. Dữ liệu có 900 mẫu, 7 thuộc tính số, hai lớp cân bằng và không thiếu giá trị. [Nguồn UCI](https://archive.ics.uci.edu/dataset/850/raisin+dataset).',
        '- Khóa hai seed 42 và 137. Mỗi seed chia 720 dòng development và 180 dòng test cho cả hai LLM. Gom các dòng có cùng đặc trưng vào cùng nhóm khi chia. Agent v7 chỉ nhận thống kê development và kết quả CV trên 9 fold. Mỗi phiên dùng cùng registry, LR khởi tạo, tối đa 24 lượt ML và trần Maximize A 0,036 USD.',
        '- Sau khi đối soát cả bốn phiên, khóa cấu hình có macro-F1 CV cao nhất của từng phiên. Refit cấu hình đó trên development và chấm một lần trên test của seed tương ứng. Chốt LLM theo test trung bình. Khi bằng nhau, dùng CV trung bình rồi thứ hạng development ở báo cáo 060. [Contract đã khóa trước API](../artifacts/model_selection_holdout/contract.json).',
        '',
        '## Kiểm tra và chi phí','',
        f"- Đã kiểm tra {audit['counts']['sessions']} phiên, {audit['counts']['responses']} response, "
        f"{audit['counts']['executed']} hành động và {audit['counts']['three_fold_blocks']} khối 3-fold. "
        "Audit dựng lại context và kiểm tra cấu hình, kết quả CV, token cùng điểm dừng ngân sách. [Log audit](../artifacts/model_selection_holdout/all_audit.json).",
        f"- Chi phí mới **{decimal(analysis['new_usage_usd'],8)} USD theo usage** và "
        f"**{decimal(analysis['new_budget_usd'],8)} USD tính vào ngân sách**, dưới giới hạn **0,144 USD**. "
        "[Kết quả từng phiên](../artifacts/model_selection_holdout/analysis.json).",
        '',
        '## Phạm vi kết luận','',
        f"- Hai tập test có {analysis['test_overlap_rows']} dòng trùng nhau. Đây là hai phép so ghép cặp trên cùng một dataset thuộc nhóm Maximize A. Raisin đã được dùng để chốt LLM, nên kết quả này là bằng chứng cho quyết định chọn model.",
        '- Kết thúc đợt chọn model sau bốn phiên. Cấu hình lưu snapshot, phiên bản Agent và policy đã kiểm chứng. [Cấu hình đã chốt](../configs/selected_llm_holdout_v1.json).',''])
    (ROOT/'reports'/REPORT).write_text('\n'.join(rows))
    index=ROOT/'reports/README.md'
    if REPORT not in index.read_text():
        with index.open('a') as fh:
            fh.write(f'\n- [061 — Kiểm chứng hai LLM đứng đầu trên Raisin]({REPORT}): bốn phiên trong trần 0,144 USD. {NAMES[selected]} được chọn với test macro-F1 trung bình {decimal(peak,6)}.\n')
    roadmap=ROOT/'ROADMAP.md'
    if REPORT not in roadmap.read_text():
        with roadmap.open('a') as fh:
            fh.write(f'\n### 29/11/2026 — chốt LLM qua kiểm chứng trên Raisin\n\n'
                     f'- [x] Kiểm chứng hai LLM đứng đầu cùng hai seed trên Raisin và chọn {NAMES[selected]} theo test macro-F1 trung bình {decimal(peak,6)}. '
                     f'Chi phí tính vào ngân sách {decimal(analysis["new_budget_usd"],8)}/0,144 USD. [Báo cáo 061](reports/{REPORT}).\n')
    benchmark=ROOT/'docs/LLM_SELECTION_BENCHMARK.md'
    text=benchmark.read_text()
    if REPORT not in text:
        heading,remainder=text.split('\n\n',1)
        benchmark.write_text(heading+'\n\n'+f'**Lựa chọn sau kiểm chứng trên Raisin.** {conclusion} '
                             f'[Báo cáo 061](../reports/{REPORT}).\n\n'+remainder)
    print(conclusion)


if __name__=='__main__':
    main()
