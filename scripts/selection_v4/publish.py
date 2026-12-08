"""Publish only after the entire matched matrix and independent audit finish."""
from scripts.selection_v4 import study as s
from scripts.grounded_suite import read,sha,require
from scripts.attainable_target_gate import verify_hashes
from src.storage import write_json_atomic
from scripts.selection_v4 import timeout_close
from scripts.selection_v4.continue_timeout import BASE as CONTINUATIONS

NAMES={'reference':'GPT-5 mini low','mini41':'GPT-4.1 mini','nano':'GPT-5.4 nano low'}
GROUPS={'target_lower_gap__numeric':'Target thấp A','target_higher_gap__numeric':'Target cao A',
        'target_lower_gap__structured':'Target thấp B','target_higher_gap__structured':'Target cao B',
        'maximize__numeric':'Maximize A','maximize__structured':'Maximize B'}


def main():
    c=s.contract();a=read(s.BASE/'analysis.json');audit=read(s.BASE/'all_audit.json')
    require(a['complete'] and len(a['ranking'])==3 and audit['passed'],'Incomplete comparison')
    require(a['contract_sha256']==audit['contract_sha256']==sha(s.BASE/'contract.json'),'Contract mismatch')
    verify_hashes(s.ROOT,a['source_sha256']);verify_hashes(s.ROOT,audit['source_sha256'])
    winner=a['ranking'][0];ties=[r['model'] for r in a['ranking'] if r['total']==winner['total']]
    require(len(ties)==1,'Exact tie: publish shared ranking, do not arbitrarily select')
    selected={'version':'selected-llm-v4','date':'2026-11-29','status':'selected_on_development_matrix_not_independent_test',
              'model':c['models'][winner['model']],'runtime':'planning_v7_with_four_rejection_repair','max_ml_slots':24,
              'normal_output_tokens':4000,'repair_output_tokens':2000,'max_requests':46,'cv_protocol':'three repeated three-fold development partitions',
              'policy_path':'configs/grounded_cost_policy_v4.json','policy_sha256':sha(s.ROOT/'configs/grounded_cost_policy_v4.json'),
              'input_profile':c['profiles'][winner['model']],'scores':c['scores'],'points':winner['points'],'total':winner['total'],
              'active_by_default':False,'evidence':'artifacts/model_selection_v4/analysis.json','evidence_sha256':sha(s.BASE/'analysis.json'),
              'audit_sha256':sha(s.BASE/'all_audit.json'),'limitations':c['scope']}
    counts=audit['counts']
    held=read(timeout_close.CLOSED_FOLDER/'complete.json')
    recovered=[read(p) for p in sorted(CONTINUATIONS.glob('*/*/combined/complete.json'))]
    require(counts.get('unknown_requests')==1+len(recovered) and held['new_api_calls']==0,'Timeout audit missing')
    require(counts['sessions']==72 and len(a['rows'])==189,'Unexpected matrix size')
    write_json_atomic(s.ROOT/'configs/selected_llm_v4.json',selected)
    runner_up=a['ranking'][1]
    point_difference=winner['total']-runner_up['total']
    comparison=(f"{NAMES[winner['model']]} hơn {NAMES[runner_up['model']]} {point_difference:.2f} điểm. "
                f"Chênh lệch theo tiêu chí là T {winner['points']['T']-runner_up['points']['T']:+.2f}, "
                f"G {winner['points']['G']-runner_up['points']['G']:+.2f} và V {winner['points']['V']-runner_up['points']['V']:+.2f}. "
                "Điểm dẫn đầu thuộc bộ development đã dùng để hiệu chỉnh trần. Cần kiểm chứng trên dataset khác để đánh giá mức độ ổn định.")
    recovery_notes=[
        f"{NAMES[r['model']]} trên Spambase seed {r['case_id'].split('_')[1]} tiếp tục từ kết quả đã lưu sau timeout. Giữ {r['held_usd']:.8f} USD trong trần và tính cả request này khi chấm V. Phiên kết thúc với {r['slots']} lượt ML gồm LR."
        for r in recovered]
    lines=['# Benchmark lựa chọn LLM — Agent v7, trần v4','', '**Cập nhật 29/11/2026.** Đã đánh giá ba LLM trên cùng 8 dataset × 3 seed. Dùng lại 24 phiên GPT-5 mini và bổ sung 48 phiên cho hai đối chứng.','',
           f"**Kết quả:** {NAMES[winner['model']]} đứng đầu với **{winner['total']:.2f}/100**, được chọn trong phạm vi screening development này. Chưa phải chứng minh tốt nhất trên dữ liệu mới hoặc tốt nhất về reasoning.", '',
           '## 1. Tiêu chí và kết quả','',
           '| Tiêu chí | Điểm | Cách tính |','| --- | ---: | --- |',
           '| T — Đạt target | 50 | Trung bình target trong seed → seed trong dataset → dataset trong nhóm → bốn nhóm target, nhân 50 |',
           '| G — Cải thiện Maximize | 30 | `(best_trong_trần−LR)/(1−LR)` chặn [0,1], trung bình seed → dataset → hai nhóm A/B, nhân 30 |',
           '| V — Proposal thực thi | 20 | Tổng proposal thực thi / tổng API attempt được phép trong các mục tiêu, nhân 20; request dùng chung chỉ tính một lần |',
           '| Ngân sách | Điều kiện | Không cộng điểm vì rẻ, không dùng tiền phá hòa |','',
           '| Hạng | Model | Target đạt /39 | T /50 | G /30 | V /20 | Tổng /100 |',
           '| --- | --- | ---: | ---: | ---: | ---: | ---: |']
    for i,r in enumerate(a['ranking'],1):
        lines.append(f"| {i} | {NAMES[r['model']]} | {r['flat_target_hits']}/39 | {r['points']['T']:.2f} | {r['points']['G']:.2f} | {r['points']['V']:.2f} | **{r['total']:.2f}** |")
    lines+=['','Điểm tổng dùng các giá trị chưa làm tròn. Cột target là số đếm trực tiếp. T tính theo tỷ lệ đã cân bằng bốn nhóm, dataset và seed. V đo tỷ lệ đề xuất đi đến thực thi, kể cả lượt ML trả lỗi. T và G đo hiệu quả tối ưu.','',comparison,'',
            '## 2. Kết quả theo sáu nhóm','',
            '| Nhóm | Trần USD | GPT-5 mini | GPT-4.1 mini | GPT-5.4 nano |',
            '| --- | ---: | ---: | ---: | ---: |']
    by={r['model']:r for r in a['ranking']}
    for group,label in GROUPS.items():
        field='target_group_rates' if group.startswith('target') else 'maximize_group_gains'
        vals=[f"{100*by[m][field][group]:.2f}%" for m in ('reference','mini41','nano')]
        lines.append(f"| {label} | {c['policy'][group]['cap_usd']:.3f} | "+' | '.join(vals)+' |')
    lines+=['','Bốn hàng Target ghi tỷ lệ đạt đã cân bằng dataset, seed và target. Hai hàng Maximize ghi phần trăm khoảng cách từ LR đến macro-F1 bằng 1 mà model thu hẹp được.','',
            '## 3. Cách thực hiện và phần dùng lại','',
            '- Dùng toàn bộ 24 dataset–seed đã khóa: Breast-w, Madelon, QSAR, MAGIC, Phoneme, Blood Transfusion, Sonar, Spambase × seed 42/137/2026. Cùng baseline, registry, 9-fold, Agent v7/repair, tối đa 24 lượt ML gồm LR và 46 request.',
            '- 39 target có witness đo trên đúng 9-fold và 24 yêu cầu Maximize. Các target/cap chỉ nằm ở bộ dừng bên ngoài, không gửi LLM. Một quỹ đạo phục vụ nhiều mục tiêu; 63 mục tiêu không phải 63 phiên độc lập.',
            '- Mỗi mục tiêu dừng tại target đầu tiên hoặc request đầu tiên không đủ tiền. Không lấy kết quả sau điểm dừng. Chỉ thu thập tiếp khi còn ít nhất một mục tiêu đủ tiền; không cộng các cap với nhau.',
            '- Giữ toàn bộ 24 chuỗi GPT-5 mini đã có, chỉ tính tiền tố hợp lệ dưới trần. Hai model đối chứng chạy mới với cùng hệ thống; cache ML dùng lại theo cấu hình/fold/receipt. Giữ output bị từ chối và các kết quả không cải thiện.',
            '- Không dùng bảng 18 cặp 3-fold cũ làm kết quả mới. Bảng đó giữ ở [benchmark v2 lịch sử](LLM_SELECTION_BENCHMARK_V2.md). Không so trực tiếp điểm tổng v2 và v4 vì ma trận và phép đo khác nhau.','',
            '## 4. Chi phí, kiểm tra và giới hạn','',
            f"Đợt bổ sung tiêu thụ **{a['new_usage_usd']:.8f} USD theo usage** và **{a['new_budget_usd']:.8f} USD tính vào ngân sách**, dưới giới hạn **{c['new_api_ceiling_usd']:.3f} USD**.", '',
            '| Model | Lượt ML đề xuất được tính điểm | Lời gọi được tính điểm | Usage mới (USD) | Chi phí mới tính vào ngân sách (USD) |',
            '| --- | ---: | ---: | ---: | ---: |']
    for rank in a['ranking']:
        model=rank['model']
        totals=a['totals'][model]
        usage=f"{totals['full_source_usage_usd']:.8f}" if totals['new_money'] else '0 (dùng lại)'
        budget=f"{totals['full_source_budget_usd']:.8f}" if totals['new_money'] else '0 (dùng lại)'
        lines.append(f"| {NAMES[model]} | {totals['executed_scored_once']} | {totals['api_attempts_scored_once']} | {usage} | {budget} |")
    lines+=['',
            f"Audit {counts['sessions']} phiên, {counts['responses']} response đã nhận, {counts['unknown_requests']} request chưa rõ usage, {counts['executed']} action và {counts['three_fold_blocks']} khối 3-fold. Kiểm tra context, schema, cấu hình thực thi, kết quả 9-fold, chi phí và điểm dừng. Toàn bộ log lưu {counts.get('rejected',0)} output bị từ chối, gồm cả đoạn GPT-5 mini dùng cho hiệu chỉnh trần trước đây.", '',
            f"Nano trên MAGIC seed 2026 gặp timeout ở request thứ {held['hold_index']+1}. Phiên giữ {held['slots']} lượt ML đã chạy, gồm LR. Khoản {held['held_usd']:.8f} USD được tính vào ngân sách khi usage chưa rõ. Phần còn lại {held['remaining_usd']:.8f} USD không đủ cho request tiếp theo với cùng giới hạn output. Request timeout đi vào mẫu số V.", '',
            *[line for note in recovery_notes for line in (note,'')],
            '- Trần đã fit bằng GPT-5 mini và bộ dữ liệu này đã dùng phát triển policy: đây là screening development, có thể thuận lợi cho model hiệu chỉnh. Không tuyên bố khác biệt có ý nghĩa thống kê hoặc thay thế kiểm chứng trên dữ liệu chưa dùng phát triển.',
            '- Giá/usage là ước tính theo giá chuẩn công bố, không phải hóa đơn endpoint. Nguồn: [GPT-5 mini](https://developers.openai.com/api/docs/models/gpt-5-mini), [GPT-4.1 mini](https://developers.openai.com/api/docs/models/gpt-4.1-mini), [GPT-5.4 nano](https://developers.openai.com/api/docs/models/gpt-5.4-nano).',
            '- Mỗi model có một quỹ đạo cho mỗi dataset–seed; ba seed thay đổi phép chia dữ liệu, không phải ba lần lặp LLM trên cùng context. Chưa đo riêng độ biến thiên do sinh ngẫu nhiên của API.',
            '- Chưa đổi runner mặc định hoặc chạy lại năm phương pháp; cấu hình chọn mới được lưu riêng. Rubric reasoning/feedback là đầu việc riêng.','',
            '## 5. Minh chứng và việc tiếp theo','',
            '- [Protocol trước API](LLM_SELECTION_V4_PROTOCOL.md), [contract](../artifacts/model_selection_v4/contract.json), [từng mục tiêu và bảng điểm](../artifacts/model_selection_v4/analysis.json), [audit](../artifacts/model_selection_v4/all_audit.json).',
            '- [Cấu hình LLM được chọn](../configs/selected_llm_v4.json), [báo cáo đầu việc 060](../reports/060-matched-llm-selection-v4.md).',
            '- Bước tiếp theo: khóa hệ thống sử dụng model đã chọn, hoàn thiện đánh giá feedback/rubric và xác nhận trên dữ liệu chưa dùng phát triển; không mặc định chạy lại cả roadmap.', '']
    doc=s.ROOT/'docs/LLM_SELECTION_BENCHMARK.md';archive=s.ROOT/'docs/LLM_SELECTION_BENCHMARK_V2.md'
    if not archive.exists():archive.write_text(doc.read_text())
    doc.write_text('\n'.join(lines))
    report=['# 060 — Bổ sung benchmark chọn LLM cùng Agent v7 và trần v4','', '**Ngày:** 2026-11-29  ', '**Liên quan roadmap:** lựa chọn LLM sau xác định sáu trần  ', '**Trạng thái:** hoàn tất ma trận và audit.','',
            '## Kết quả chính','',f"**{NAMES[winner['model']]} đạt {winner['total']:.2f}/100, đứng đầu trên ma trận development đã khóa.** Hoàn tất 48 phiên đối chứng và dùng lại 24 phiên GPT-5 mini. [Bảng điểm và số liệu theo sáu nhóm](../docs/LLM_SELECTION_BENCHMARK.md).",'',comparison,'',
            '## Công việc và quyết định','',
            '- Dùng toàn bộ 8 dataset × 3 seed trong danh mục 059, không chọn case theo thắng/thua. Khóa T50/G30/V20 và cách cân bằng bốn nhóm Target/hai profile Maximize trước API.',
            '- Cùng Agent v7/repair và 9-fold cho ba model. Dùng lại các tiền tố GPT-5 mini; chạy mới hai đối chứng theo ba giai đoạn, giữ lỗi và request bị từ chối.',
            '- Mỗi mục tiêu áp trần riêng, dừng trước request không đủ tiền; dùng chung quỹ đạo giúp tránh gọi lại cùng phần đầu. Không cộng tiền dự phòng cố định hoặc nâng cap sau khi thấy kết quả.', '',
            '## Kiểm tra và kết quả thực tế','',
            f"- 7 kiểm thử dừng và cân bằng điểm đạt. Audit kiểm tra {counts['sessions']} phiên, {counts['responses']} response, {counts['unknown_requests']} request chưa rõ usage, {counts['executed']} action và {counts['three_fold_blocks']} khối CV.",
            f"- Nano trên MAGIC seed 2026 có một timeout sau {held['slots']} lượt ML gồm LR. Giữ {held['held_usd']:.8f} USD cho request chưa rõ usage và đóng phiên theo trần vì chỉ còn {held['remaining_usd']:.8f} USD. Tính request này là một attempt chưa thực thi trong V. [Biên nhận đóng phiên](../artifacts/model_selection_v4/timeout_close/nano/1120_2026/complete.json).",
            *['- '+note for note in recovery_notes],
            '- Bộ audit ban đầu so cả timestamp tự sinh khi dựng lại ExperimentResult nên báo khác dù số đo khớp. Bản audit_checked chỉ bỏ timestamp khỏi phép so, vẫn đối chiếu tất cả metric/cấu hình/lỗi/thời gian đo; không đổi runtime, contract hoặc kết quả thực nghiệm.',
            f"- Chi phí mới {a['new_usage_usd']:.8f} USD usage; {a['new_budget_usd']:.8f}/{c['new_api_ceiling_usd']:.3f} USD ngân sách. Chi phí GPT-5 mini lịch sử không cộng lần hai.", '',
            '## Đầu ra','',
            '- [Benchmark đầy đủ](../docs/LLM_SELECTION_BENCHMARK.md), [protocol](../docs/LLM_SELECTION_V4_PROTOCOL.md), [cấu hình chọn model v4](../configs/selected_llm_v4.json).',
            '- [Số liệu](../artifacts/model_selection_v4/analysis.json), [audit](../artifacts/model_selection_v4/all_audit.json), [kiểm tra bốn phiên đầu](../artifacts/model_selection_v4/pilot_audit.json), [sửa bộ audit](../artifacts/model_selection_v4/auditor_correction.json).','',
            '## Hạn chế và bước tiếp theo','',
            '- Đây là screening development; cap đã fit bằng GPT-5 mini trên dữ liệu này. Chưa chứng minh ưu thế tổng quát/ý nghĩa thống kê hoặc reasoning tốt nhất. Không gọi nhiều target chung quỹ đạo là nhiều phiên độc lập.',
            '- Giữ runner và kết quả năm phương pháp lịch sử; chỉ lưu cấu hình lựa chọn mới. Sau đó khóa hệ thống, chấm feedback bằng rubric và xác nhận trên dữ liệu chưa dùng phát triển.', '']
    (s.ROOT/'reports/060-matched-llm-selection-v4.md').write_text('\n'.join(report))
    index=s.ROOT/'reports/README.md'
    if '060-matched-llm-selection-v4.md' not in index.read_text():
        index.write_text(index.read_text()+f"\n- [060 — Benchmark LLM cùng v7 và cap v4](060-matched-llm-selection-v4.md): 24 phiên dùng lại + 48 đối chứng mới; {NAMES[winner['model']]} {winner['total']:.2f}/100; audit hoàn tất, ngân sách mới {a['new_budget_usd']:.8f}/{c['new_api_ceiling_usd']:.3f} USD. Screening development, chưa chạy năm phương pháp tiếp theo.\n")
    roadmap=s.ROOT/'ROADMAP.md'
    if '060-matched-llm-selection-v4.md' not in roadmap.read_text():
        prior_text=roadmap.read_text().replace('- [ ] Khóa ma trận screening và cách cân bằng mục tiêu trước khi chạy đối chứng;', '- [x] Khóa ma trận screening và cách cân bằng mục tiêu trước khi chạy đối chứng;')
        roadmap.write_text(prior_text+f"\n### 29/11/2026 — hoàn tất bổ sung chọn LLM v4\n\n- [x] Khóa ma trận 8 dataset × 3 seed, dùng lại 24 phiên GPT-5 mini và hoàn tất 48 đối chứng cùng v7/9-fold dưới trần v4. Giữ T50/G30/V20, cân bằng nhóm, dataset và seed.\n- [x] Audit {counts['sessions']} phiên, {counts['responses']} response và {counts['unknown_requests']} request chưa rõ usage. Chọn {NAMES[winner['model']]} với {winner['total']:.2f}/100 trên development. Chi phí mới {a['new_budget_usd']:.8f}/{c['new_api_ceiling_usd']:.3f} USD. [Báo cáo 060](reports/060-matched-llm-selection-v4.md).\n- [ ] Khóa hệ thống, đánh giá feedback theo rubric và xác nhận trên dataset chưa dùng phát triển.\n")
    print({'selected':winner['model'],'score':winner['total'],'report':'reports/060-matched-llm-selection-v4.md'})


if __name__=='__main__':main()
