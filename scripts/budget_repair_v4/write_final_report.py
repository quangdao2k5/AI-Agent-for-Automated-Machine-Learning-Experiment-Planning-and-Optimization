"""Render the task report only from completed, audited results and policy."""
from scripts.budget_repair_v4 import final_validation as f,analysis
from scripts.grounded_suite import read,sha,require

LABELS={
    'target_lower_gap__numeric':'Target thấp hơn — A',
    'target_higher_gap__numeric':'Target cao hơn — A',
    'target_lower_gap__structured':'Target thấp hơn — B',
    'target_higher_gap__structured':'Target cao hơn — B',
    'maximize__numeric':'Maximize — A','maximize__structured':'Maximize — B'}


def number(v,d=3):return f'{v:.{d}f}'.replace('.',',')
def percent(v):return 'Không có mẫu' if v is None else number(v*100,2)+'%'


def main():
    policy=read(f.ROOT/'configs/grounded_cost_policy_v4.json');release=read(f.BASE/'release.json')
    require(release['policy_sha256']==sha(f.ROOT/'configs/grounded_cost_policy_v4.json'),'Policy differs')
    old=read(f.OLD/'confirmation.json');new=read(f.BASE/'confirmation.json');revision=read(f.BASE/'revised_caps.json')
    oldaudit=read(f.OLD/'audit_all.json');newaudit=read(f.BASE/'audit_all.json');reference=read(f.BASE/'reference_verification.json')
    require(oldaudit['status']==newaudit['status']==reference['status']=='verified','Unverified evidence')
    total=policy['totals'];passed=sum(g['status']=='pilot_pass' for g in policy['groups'].values())
    counts={k:oldaudit['counts'].get(k,0)+newaudit['counts'].get(k,0) for k in set(oldaudit['counts'])|set(newaudit['counts'])}
    slots=counts['executed_actions']+counts['baseline_results']
    calibration=read(f.OLD/'frozen_caps.json')
    why=['**Vì sao đúng các số này?** Bảng dưới kiểm tra cả mức đã chọn và mức thấp hơn 0,001 USD. Đây là số liệu dùng chốt trần, tách khỏi kết quả kiểm tra riêng ở đầu báo cáo.','',
         '| Nhóm | Tập dữ liệu quyết định mức chốt | Giảm 0,001 USD: tỷ lệ đạt | Tại mức đã chọn: tỷ lệ đạt |',
         '| --- | --- | ---: | ---: |']
    for g,label in LABELS.items():
        revised=revision['groups'][g]['revised'];part=old if revised else calibration
        subset=[row for row in part['rows'] if row['group']==g];cap=policy['groups'][g]['cap_usd']
        low=analysis.weighted_rate(subset,cap-.001)['rate'];high=analysis.weighted_rate(subset,cap)['rate']
        why.append(f'| {label} | '+('Kiểm tra cũ, đã dùng sửa' if revised else 'Hiệu chỉnh ban đầu')+f' | {number(cap-.001)}: {percent(low)} | {number(cap)}: {percent(high)} |')
    lines=['# 058 — Sáu trần chi phí: kết quả kiểm chứng và phạm vi áp dụng','',
        '**Ngày:** 28/11/2026  ',f'**Trạng thái:** hoàn tất {total["sessions"]} phiên kiểm chứng; {passed}/6 nhóm đạt tiêu chí pilot. Không sửa benchmark lịch sử.','',
        '## Kết quả chính','',
        f'Đã có số tiền cụ thể và kết quả kiểm tra cho **đủ sáu nhóm**. Đã chạy {slots} lượt ML, gồm LR khởi tạo; đối soát {total["requests"]} lời gọi API. Các mức dưới đây là USD API cho cả một yêu cầu tối ưu, không gồm CPU và không phải số tiền bắt buộc phải tiêu hết.','',
        '| Nhóm | Trần USD/phiên | Tỷ lệ đạt kiểm tra riêng¹ | Đạt / yêu cầu | Dataset kiểm tra | Kết luận |',
        '| --- | ---: | ---: | ---: | ---: | --- |']
    for g,label in LABELS.items():
        v=policy['groups'][g]
        lines.append(f'| {label} | **{number(v["cap_usd"])}** | {percent(v["independent_of_cap_fit_rate"])} | {v["hits"]}/{v["requests"]} | {v["datasets"]} | '+('Đạt pilot' if v['status']=='pilot_pass' else '**Chưa đạt**')+' |')
    lines+=['','¹ Tỷ lệ cân bằng dataset → seed → target; không nhất thiết bằng số đạt chia tổng yêu cầu. Với ba trần giữ nguyên, dùng kiểm tra riêng lần đầu; với ba trần đã chỉnh, dùng đợt mới chạy **sau khi khóa mức chỉnh**. Không gộp dữ liệu đã dùng chỉnh trần vào cột này.', '',
        ('**Chốt:** dùng bộ trần v4 làm mức giới hạn pilot cho các phiên mới có đúng phạm vi đã kiểm tra. Đây không phải bảo đảm thành công trên mọi dữ liệu.' if passed==6 else '**Chốt:** sáu mức đã được đo và kiểm tra, nhưng chưa đủ điều kiện phát hành toàn bộ như một policy đã xác nhận. Những nhóm ghi “Chưa đạt” giữ nguyên số và kết quả bất lợi; không tăng tiếp tiền để biến lần kiểm tra này thành thành công.'), '',
        'Target thấp A mới có **một target trên Banknote** trong đợt cuối: 100% ở đây chỉ có nghĩa 1/1. Đây là bằng chứng pilot còn mỏng, không thể diễn giải thành độ tin cậy 100%.', '',
        '## Công việc và quyết định','',
        '### 1. Giữ đúng sáu nhóm, không gọi A/B là dễ/khó','',
        '- Ba mục tiêu: đạt target có khoảng cải thiện thấp hơn; đạt target có khoảng cải thiện cao hơn; Maximize.',
        '- A: dữ liệu số, không thiếu, không quá 30 feature, tỷ lệ lớp nhỏ ít nhất 20%. B: có ít nhất một điều kiện ngược lại. Phạm vi vẫn là dữ liệu số, phân loại hai lớp.',
        '- Với target: `p = (target − LR)/(1 − LR)`. Điểm chia A là 0,4096382899; B là 0,2486928141. Đây là thiết kế nội bộ từ pilot cũ, không phải sáu nhóm chuẩn do một bài báo đặt ra.', '',
        'Trên cùng dataset/seed/quỹ đạo, target cao không thể đạt trước target thấp. Bộ phân tích kiểm tra điều này. Chi phí giữa hai dataset khác nhau vẫn có thể đảo thứ tự; không dùng việc đó để chứng minh mức target cao gây tốn tiền hơn.', '',
        '### 2. Target phải có lời giải; Maximize có mốc tham chiếu riêng','',
        'Kiểm tra pipeline công khai nằm trong registry, rồi đo lại macro-F1 trên đúng dữ liệu và 9 fold development. Cấu hình witness chỉ nằm ở evaluator. Không đổi accuracy công bố thành macro-F1; không tự bịa mục tiêu cải thiện.', '',
        'Maximize dùng `LR + 0,95 × (best của 24 lượt − LR)` làm mốc kiểm tra sau khi thu đủ quỹ đạo. Đây là giữ 95% phần cải thiện quan sát, không phải tìm được tối ưu toàn cục. Vì vậy trần Maximize A có thể thấp hơn trần target cao A: một target có witness có thể cao hơn kết quả tốt nhất mà Agent tìm được trong 24 lượt.', '',
        '### 3. Đo chi phí tới mốc đạt, không cộng khoản dự phòng cố định','',
        'Chạy cùng Agent v7 có feedback, GPT-5 mini snapshot 2025-08-07, reasoning low; 24 lượt tính cả LR, 9 fold CV, tối đa 46 request. Nhánh sửa sau đề xuất không hợp lệ giữ nguyên. Target và số tiền không nằm trong prompt; bộ điều khiển bên ngoài áp ngân sách/dừng khi đạt target. Vì vậy có thể kiểm tra các trần bằng phần đầu của cùng quỹ đạo.', '',
        'Lấy lần đầu incumbent đạt mốc, tính mọi lời gọi trước đó, kể cả bị validator từ chối. Trần thực thi cần đủ để gửi từng request: `max(chi phí đã tính trước request + giữ chỗ của request đó)`. Giữ chỗ dựa trên payload thực tế và giới hạn output. Đây không phải cộng một call giả vào cuối phiên. Case không đạt vẫn nằm trong mẫu.', '',
        'Chọn mức nhỏ nhất đạt **80% tỷ lệ đáp ứng cân bằng dataset** trên hiệu chỉnh, làm tròn lên 0,001 USD. Tư tưởng first-hit và tỷ lệ đạt theo ngân sách tham khảo [COCO](https://numbbo.github.io/coco-doc/perf-assessment/); 80%, 95%, 24 lượt, sáu nhóm và các số USD là lựa chọn/đo đạc của dự án, không phải con số lấy từ COCO.', '',
        '### 4. Kiểm tra độc lập, giữ cả ba kết quả không đạt lần đầu','',
        'Hiệu chỉnh: 8 dataset × 3 seed = 24 phiên. Khóa sáu mức rồi xác nhận trên 7 dataset khác × 3 seed = 21 phiên. Cả 45 phiên đã đủ 24 lượt; ba phiên dừng ở lượt 23 được nối tiếp đúng ba request, không chạy lại prefix đã trả tiền.', '',
        '| Nhóm | Trần khóa lần đầu | Tỷ lệ xác nhận lần đầu | Trần sau xử lý |',
        '| --- | ---: | ---: | ---: |']
    for g,label in LABELS.items():
        lines.append(f'| {label} | {number(old["groups"][g]["cap_usd"])} | {percent(old["groups"][g]["rate"])} | {number(policy["groups"][g]["cap_usd"])} |')
    lines+=['',
        'Ba nhóm đã đạt giữ nguyên. Với ba nhóm chưa đạt, chọn mức nhỏ nhất đạt 80% trong **cả hai tập cũ**, vẫn làm tròn 0,001 USD. Tập xác nhận cũ từ đây trở thành dữ liệu phát triển cho ba mức chỉnh, không còn là bằng chứng độc lập cho chúng.', '',
        '- Target thấp A: Parkinsons seed 137 cần trần 0,010121 USD để tới lần đầu đạt; 0,009 chặn trước đó. Điểm nhỏ nhất đáp ứng hai tập cũ là **0,011**.',
        '- Maximize A: **0,036** giữ được 83,33% tỷ lệ cân bằng trên tập kiểm tra cũ và 88,89% trên hiệu chỉnh. Không tăng tới chi phí lớn nhất của mọi case.',
        '- Maximize B: **0,066** giữ được 88,89% trên tập kiểm tra cũ và 93,33% trên hiệu chỉnh. Ionosphere seed 2026 cần khoảng 0,065355; KC1 seed 2026 cần khoảng 0,068433 vẫn nằm ngoài trần. Không cố làm 100% case thành công.', '',
        *why, '',
        '### 5. Khóa mức chỉnh rồi kiểm tra bổ sung','',
        'Chạy Banknote, Heart Statlog và Climate, mỗi dataset ba seed, tổng chín phiên. Chúng không thuộc 15 dataset của nghiên cứu vừa rồi; **Banknote đã xuất hiện trong pilot lịch sử của dự án**, nên không gọi cả bộ là hoàn toàn chưa từng dùng. Không thay mức trần theo kết quả của chín phiên này.', '',
        'Pima ban đầu không có witness vượt LR sau khi đo RF và GaussianNB công khai; KC2 cũng không có target phù hợp. Giữ các kết quả này. Trước API, chọn Banknote theo thứ tự sàng lọc đã khóa vì có target thấp A hợp lệ ở seed 2026. Target 0,9809276281 đến từ [cấu hình Decision Tree công khai](https://www.openml.org/search?type=run&id=10592153), đo lại trên fold của dự án; LR cùng fold là 0,9797664977.', '',
        'Heart và Climate kiểm tra Maximize; không tạo target cải thiện giả khi chưa có cấu hình công khai đạt. Mỗi quỹ đạo Banknote cũng kiểm tra Maximize. Bộ xác nhận bổ sung chỉ có một target thấp A, sáu yêu cầu Maximize A và ba yêu cầu Maximize B.', '',
        'Ba phiên Heart gặp API timeout giữa phiên. Nối tiếp trong thư mục riêng từ toàn bộ kết quả đã lưu, giữ tiền cho request chưa rõ usage và giữ nguyên trần 0,104 USD/phiên; tăng thời gian chờ từ 180 lên 300 giây, không đổi model/prompt/output/target/fold. Không chạy lại thí nghiệm ML cũ.', '',
        '## Chi phí và kiểm tra','',
        f'- Cả đợt v4 và bổ sung: **{number(total["usage_usd"],8)} USD theo usage**, **{number(total["budget_usd"],8)} USD tính vào ngân sách**, dưới tổng 4,680 USD đã duyệt. Không cộng các ledger của đợt nghiên cứu cũ; không tính hai lần prefix của phiên nối tiếp.',
        f'- Usage có giảm giá cache; ngân sách không dựa vào giảm giá cache. Có {total["unknown_requests"]} request timeout giữ **{number(total["unknown_hold_usd"],8)} USD**, không gọi đó là usage đã xác nhận. Usage ở trên là phần đã biết. Đây là phép tính từ token và bảng giá đã khóa, không phải đối soát hóa đơn nhà cung cấp.',
        f'- Dựng lại {counts["request_contexts_rebuilt"]} context; kiểm tra {counts["executed_actions"]} action, {counts["three_fold_blocks"]} khối CV và toàn bộ ledger. Mọi response ID được đếm đúng một lần. Audit không gọi API, không fit lại, không mở test.',
        f'- Có {counts.get("ml_error",0)} lượt ML lỗi trong toàn đợt; giữ nguyên kết quả lỗi trong lịch sử và phép tính. Chín phiên bổ sung có 207 action ML thành công cùng 9 LR khởi tạo, đủ 216 lượt.',
        '- Kiểm thử bổ sung: 14/14 đạt; thêm 2/2 test xác nhận giữ tiền cho request timeout nhưng không bịa usage. Kiểm tra mức chỉnh nhỏ nhất, giữ nguyên kết quả kiểm tra cũ, ngân sách tổng và nối tiếp/điều phối. Tham chiếu bổ sung: kiểm tra 30 bản tổng hợp/90 khối CV lưu trên đĩa; 27 tổ hợp dữ liệu–seed–cấu hình khác nhau, không tính baseline đo lặp thành cấu hình mới.', '',
        '## Đầu ra và minh chứng','',
        '- [Policy v4: sáu số tiền, trạng thái từng nhóm, model và phạm vi](../configs/grounded_cost_policy_v4.json). Chưa tự chuyển cấu hình benchmark cũ sang v4.',
        '- [Xác nhận lần đầu — giữ nguyên ba nhóm không đạt](../artifacts/budget_repair_v4/study/cap_completion/confirmation.json).',
        '- [Phép tính ba mức điều chỉnh](../artifacts/budget_repair_v4/final_validation/revised_caps.json).',
        '- [Ma trận/target/nguồn và thay đổi sàng lọc trước API](../artifacts/budget_repair_v4/final_validation/contract.json).',
        '- [Kết quả chín phiên bổ sung, từng first-hit và replay](../artifacts/budget_repair_v4/final_validation/confirmation.json).',
        '- [Audit chín phiên](../artifacts/budget_repair_v4/final_validation/audit_all.json), [audit tham chiếu](../artifacts/budget_repair_v4/final_validation/reference_verification.json), [đối soát ngân sách toàn đợt](../artifacts/budget_repair_v4/final_validation/release.json).',
        '- [Giao thức hiện hành](../docs/BUDGET_REPAIR_V4.md), [mã xuất policy từ bằng chứng](../scripts/budget_repair_v4/publish_caps.py).', '',
        '## Hạn chế và bước tiếp theo','',
        '- Số dataset/target kiểm tra còn nhỏ; seed trên cùng dataset không phải những dataset độc lập. Mức 80% là tiêu chí pilot, không phải cam kết thống kê cho mọi yêu cầu mới. Giữ rõ kết quả flat-baseline nếu có; không gọi đạt mốc sẵn có là cải thiện.',
        '- Số tiền được đo với phiên bản Agent/LLM/giao thức đã khóa. Đổi prompt, chiến lược feedback, model, giới hạn output hoặc cách đánh giá có thể đổi phân bố chi phí; không tự chuyển kết luận chất lượng sang phiên bản khác.',
        '- Bước tiếp theo: kiểm tra khả năng dùng lại benchmark chọn model dưới trần mới bằng replay trước khi gọi API thêm; sau đó mới chạy phần thiếu. Rubric feedback và kiểm chứng trên dữ liệu chưa dùng phát triển là đầu việc riêng, chưa triển khai thêm trong đợt này.', '']
    (f.ROOT/'reports/058-six-group-cap-validation-results.md').write_text('\n'.join(lines))
    print('reports/058-six-group-cap-validation-results.md',passed,'of 6 pilot passes')


if __name__=='__main__':main()
