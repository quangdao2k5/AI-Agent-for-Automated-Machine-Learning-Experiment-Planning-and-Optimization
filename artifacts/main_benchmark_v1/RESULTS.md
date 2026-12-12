# Kết quả benchmark chính

45 phiên maximize; 3 dataset × 3 seed × 5 phương pháp. Tất cả run được giữ trong báo cáo, kể cả dừng sớm. Không có ngưỡng điểm cần đạt trong ma trận này; target_met là N/A, không phải thất bại. Sáu nhóm yêu cầu được đánh giá trong nghiên cứu ngân sách riêng.

TPE dùng toàn bộ chín phiên local_tpe_v3 sau sửa feedback cache và giới hạn lấy mẫu trùng; không chọn phiên tốt hơn giữa hai bản. [Biên bản sửa](../../docs/MAIN_BENCHMARK_AMENDMENT_02.md).

## Điểm CV và test theo dataset

| Dataset | Phương pháp | CV mean ± sample std | Test mean ± sample std | Số test có kết quả / 3 |
| --- | --- | ---: | ---: | ---: |
| KC2 | Random Search | 0.745887 ± 0.019060 | 0.644529 ± 0.051331 | 3/3 |
| KC2 | Optuna TPE | 0.747679 ± 0.004612 | 0.698302 ± 0.046741 | 3/3 |
| KC2 | Theo luật | 0.738614 ± 0.003537 | 0.663978 ± 0.037532 | 3/3 |
| KC2 | LLM có feedback | 0.758632 ± 0.013118 | 0.691827 ± 0.028306 | 3/3 |
| KC2 | LLM không feedback | 0.745067 ± 0.015296 | 0.678844 ± 0.034378 | 3/3 |
| Blood Transfusion | Random Search | 0.666240 ± 0.013012 | 0.610456 ± 0.015116 | 3/3 |
| Blood Transfusion | Optuna TPE | 0.671901 ± 0.016878 | 0.619320 ± 0.009411 | 3/3 |
| Blood Transfusion | Theo luật | 0.680000 ± 0.015546 | 0.590957 ± 0.034017 | 3/3 |
| Blood Transfusion | LLM có feedback | 0.671802 ± 0.026305 | 0.571557 ± 0.006409 | 3/3 |
| Blood Transfusion | LLM không feedback | 0.638305 ± 0.097968 | 0.629642 ± 0.035095 | 3/3 |
| QSAR biodegradation | Random Search | 0.856781 ± 0.004418 | 0.846874 ± 0.007825 | 3/3 |
| QSAR biodegradation | Optuna TPE | 0.853817 ± 0.005927 | 0.835801 ± 0.004198 | 3/3 |
| QSAR biodegradation | Theo luật | 0.860134 ± 0.000953 | 0.859808 ± 0.017486 | 3/3 |
| QSAR biodegradation | LLM có feedback | 0.862460 ± 0.006325 | 0.843593 ± 0.027407 | 3/3 |
| QSAR biodegradation | LLM không feedback | 0.855392 ± 0.003301 | 0.839252 ± 0.004549 | 3/3 |

## So sánh ghép cặp với Agent có feedback

| Đối chứng | Chỉ số | Số cặp | Chênh lệch trung bình | Thắng / hòa / thua |
| --- | --- | ---: | ---: | ---: |
| Random Search | best_cv | 9 | +0.007995 | 6 / 0 / 3 |
| Random Search | test_macro_f1 | 9 | +0.001706 | 4 / 0 / 5 |
| Optuna TPE | best_cv | 9 | +0.006499 | 6 / 1 / 2 |
| Optuna TPE | test_macro_f1 | 9 | -0.015482 | 2 / 1 / 6 |
| Theo luật | best_cv | 9 | +0.004715 | 6 / 0 / 3 |
| Theo luật | test_macro_f1 | 9 | -0.002588 | 5 / 0 / 4 |
| LLM không feedback | best_cv | 9 | +0.018043 | 7 / 1 / 1 |
| LLM không feedback | test_macro_f1 | 9 | -0.013587 | 3 / 1 / 5 |

Phiên gián đoạn API vẫn giữ incumbent trong bảng chính, không coi là lỗi reasoning. Bảng độ nhạy dưới đây bỏ cặp nếu một trong hai phiên của cặp đó gián đoạn hạ tầng; không bỏ phiên dừng do output LLM sai.

| Đối chứng | Chỉ số | Cặp không gián đoạn | Delta trung bình | Thắng / hòa / thua |
| --- | --- | ---: | ---: | ---: |
| Random Search | best_cv | 8 | +0.011303 | 6 / 0 / 2 |
| Random Search | test_macro_f1 | 8 | +0.008289 | 4 / 0 / 4 |
| Optuna TPE | best_cv | 8 | +0.009619 | 6 / 1 / 1 |
| Optuna TPE | test_macro_f1 | 8 | -0.011047 | 2 / 1 / 5 |
| Theo luật | best_cv | 8 | +0.007795 | 6 / 0 / 2 |
| Theo luật | test_macro_f1 | 8 | +0.003457 | 5 / 0 / 3 |
| LLM không feedback | best_cv | 7 | +0.001520 | 5 / 1 / 1 |
| LLM không feedback | test_macro_f1 | 7 | -0.016027 | 2 / 1 / 4 |

Chênh lệch = Agent có feedback − đối chứng, ghép cùng dataset/seed. Chín split thuộc ba dataset, không coi là chín bài toán độc lập; không suy ra ý nghĩa thống kê phổ quát.

## Chi phí và trạng thái

| Phương pháp | Phiên dừng sớm / 9 | ML mới thành công / đã chạy | API calls | USD usage / bảo thủ |
| --- | ---: | ---: | ---: | ---: |
| Random Search | 0/9 | 207/207 | 0 | 0.00000000 / 0.00000000 |
| Optuna TPE | 0/9 | 207/207 | 0 | 0.00000000 / 0.00000000 |
| Theo luật | 0/9 | 207/207 | 0 | 0.00000000 / 0.00000000 |
| LLM có feedback | 4/9 | 190/190 | 194 | 0.79047640 / 0.81769000 |
| LLM không feedback | 2/9 | 163/163 | 165 | 0.32790385 / 0.43903825 |

| Biến thể LLM | Đủ 24 kết quả | Dừng do trần | Gián đoạn hạ tầng | Dừng output lỗi |
| --- | ---: | ---: | ---: | ---: |
| LLM có feedback | 5 | 3 | 1 | 0 |
| LLM không feedback | 7 | 0 | 2 | 0 |

TPE dùng lại 22 score cache đã đo; không tính cache là lần train mới. Ngoài primary, có 18 phiên TPE chẩn đoán với 275 lượt ML mới, không gọi API; giữ trong report_data.json và log gốc.

Chi mới: **1.11838025 USD usage / 1.25672825 USD bảo thủ**. Tổng bảo thủ cả đợt: **3.59981980/5 USD**; còn **1.40018020 USD**.

Phí API là quy đổi theo giá khóa, không phải đối soát hóa đơn. Cột thời gian trong CSV ghi tổng thời gian ML mới và tổng latency API có đo; không giả là tổng wall time, không cộng lại thời gian train LR khởi tạo đã tái sử dụng.

## Từng phiên để mở minh chứng

| Case | Phương pháp | Trạng thái | Số kết quả ML | Best CV | Test | Minh chứng |
| --- | --- | --- | ---: | ---: | ---: | --- |
| case_1063_42_maximize | Random Search | completed | 24 | 0.729729 | 0.684158 | [CV](sessions/case_1063_42_maximize/random_search/results.jsonl), [test](sessions/case_1063_42_maximize/random_search/final_evaluation.json), [journal](sessions/case_1063_42_maximize/random_search/local_journal.json) |
| case_1063_42_maximize | Optuna TPE | completed | 24 | 0.743998 | 0.710832 | [CV](local_tpe_v3/sessions/case_1063_42_maximize/optuna_tpe/results.jsonl), [test](local_tpe_v3/sessions/case_1063_42_maximize/optuna_tpe/final_evaluation.json), [journal](local_tpe_v3/sessions/case_1063_42_maximize/optuna_tpe/local_journal.json) |
| case_1063_42_maximize | Theo luật | completed | 24 | 0.738443 | 0.691176 | [CV](sessions/case_1063_42_maximize/rule_based/results.jsonl), [test](sessions/case_1063_42_maximize/rule_based/final_evaluation.json), [journal](sessions/case_1063_42_maximize/rule_based/local_journal.json) |
| case_1063_42_maximize | LLM có feedback | completed | 24 | 0.743998 | 0.710832 | [CV](sessions/case_1063_42_maximize/llm_agent/results.jsonl), [test](sessions/case_1063_42_maximize/llm_agent/final_evaluation.json), [quyết định](sessions/case_1063_42_maximize/llm_agent/decisions.jsonl) |
| case_1063_42_maximize | LLM không feedback | completed | 24 | 0.738443 | 0.691176 | [CV](sessions/case_1063_42_maximize/llm_no_feedback/results.jsonl), [test](sessions/case_1063_42_maximize/llm_no_feedback/final_evaluation.json), [quyết định](sessions/case_1063_42_maximize/llm_no_feedback/decisions.jsonl) |
| case_1063_137_maximize | Random Search | completed | 24 | 0.766907 | 0.586543 | [CV](sessions/case_1063_137_maximize/random_search/results.jsonl), [test](sessions/case_1063_137_maximize/random_search/final_evaluation.json), [journal](sessions/case_1063_137_maximize/random_search/local_journal.json) |
| case_1063_137_maximize | Optuna TPE | completed | 24 | 0.746187 | 0.646573 | [CV](local_tpe_v3/sessions/case_1063_137_maximize/optuna_tpe/results.jsonl), [test](local_tpe_v3/sessions/case_1063_137_maximize/optuna_tpe/final_evaluation.json), [journal](local_tpe_v3/sessions/case_1063_137_maximize/optuna_tpe/local_journal.json) |
| case_1063_137_maximize | Theo luật | completed | 24 | 0.742233 | 0.621157 | [CV](sessions/case_1063_137_maximize/rule_based/results.jsonl), [test](sessions/case_1063_137_maximize/rule_based/final_evaluation.json), [journal](sessions/case_1063_137_maximize/rule_based/local_journal.json) |
| case_1063_137_maximize | LLM có feedback | completed | 24 | 0.769338 | 0.659296 | [CV](sessions/case_1063_137_maximize/llm_agent/results.jsonl), [test](sessions/case_1063_137_maximize/llm_agent/final_evaluation.json), [quyết định](sessions/case_1063_137_maximize/llm_agent/decisions.jsonl) |
| case_1063_137_maximize | LLM không feedback | interrupted | 3 | 0.734200 | 0.640000 | [CV](sessions/case_1063_137_maximize/llm_no_feedback/results.jsonl), [test](sessions/case_1063_137_maximize/llm_no_feedback/final_evaluation.json), [quyết định](sessions/case_1063_137_maximize/llm_no_feedback/decisions.jsonl) |
| case_1063_2026_maximize | Random Search | completed | 24 | 0.741027 | 0.662885 | [CV](sessions/case_1063_2026_maximize/random_search/results.jsonl), [test](sessions/case_1063_2026_maximize/random_search/final_evaluation.json), [journal](sessions/case_1063_2026_maximize/random_search/local_journal.json) |
| case_1063_2026_maximize | Optuna TPE | completed | 24 | 0.752852 | 0.737500 | [CV](local_tpe_v3/sessions/case_1063_2026_maximize/optuna_tpe/results.jsonl), [test](local_tpe_v3/sessions/case_1063_2026_maximize/optuna_tpe/final_evaluation.json), [journal](local_tpe_v3/sessions/case_1063_2026_maximize/optuna_tpe/local_journal.json) |
| case_1063_2026_maximize | Theo luật | completed | 24 | 0.735166 | 0.679599 | [CV](sessions/case_1063_2026_maximize/rule_based/results.jsonl), [test](sessions/case_1063_2026_maximize/rule_based/final_evaluation.json), [journal](sessions/case_1063_2026_maximize/rule_based/local_journal.json) |
| case_1063_2026_maximize | LLM có feedback | completed | 24 | 0.762559 | 0.705354 | [CV](sessions/case_1063_2026_maximize/llm_agent/results.jsonl), [test](sessions/case_1063_2026_maximize/llm_agent/final_evaluation.json), [quyết định](sessions/case_1063_2026_maximize/llm_agent/decisions.jsonl) |
| case_1063_2026_maximize | LLM không feedback | completed | 24 | 0.762559 | 0.705354 | [CV](sessions/case_1063_2026_maximize/llm_no_feedback/results.jsonl), [test](sessions/case_1063_2026_maximize/llm_no_feedback/final_evaluation.json), [quyết định](sessions/case_1063_2026_maximize/llm_no_feedback/decisions.jsonl) |
| case_1464_42_maximize | Random Search | completed | 24 | 0.656895 | 0.605193 | [CV](sessions/case_1464_42_maximize/random_search/results.jsonl), [test](sessions/case_1464_42_maximize/random_search/final_evaluation.json), [journal](sessions/case_1464_42_maximize/random_search/local_journal.json) |
| case_1464_42_maximize | Optuna TPE | completed | 24 | 0.663665 | 0.621424 | [CV](local_tpe_v3/sessions/case_1464_42_maximize/optuna_tpe/results.jsonl), [test](local_tpe_v3/sessions/case_1464_42_maximize/optuna_tpe/final_evaluation.json), [journal](local_tpe_v3/sessions/case_1464_42_maximize/optuna_tpe/local_journal.json) |
| case_1464_42_maximize | Theo luật | completed | 24 | 0.687004 | 0.585157 | [CV](sessions/case_1464_42_maximize/rule_based/results.jsonl), [test](sessions/case_1464_42_maximize/rule_based/final_evaluation.json), [journal](sessions/case_1464_42_maximize/rule_based/local_journal.json) |
| case_1464_42_maximize | LLM có feedback | completed | 24 | 0.692685 | 0.573799 | [CV](sessions/case_1464_42_maximize/llm_agent/results.jsonl), [test](sessions/case_1464_42_maximize/llm_agent/final_evaluation.json), [quyết định](sessions/case_1464_42_maximize/llm_agent/decisions.jsonl) |
| case_1464_42_maximize | LLM không feedback | completed | 24 | 0.685728 | 0.669958 | [CV](sessions/case_1464_42_maximize/llm_no_feedback/results.jsonl), [test](sessions/case_1464_42_maximize/llm_no_feedback/final_evaluation.json), [quyết định](sessions/case_1464_42_maximize/llm_no_feedback/decisions.jsonl) |
| case_1464_137_maximize | Random Search | completed | 24 | 0.681101 | 0.598675 | [CV](sessions/case_1464_137_maximize/random_search/results.jsonl), [test](sessions/case_1464_137_maximize/random_search/final_evaluation.json), [journal](sessions/case_1464_137_maximize/random_search/local_journal.json) |
| case_1464_137_maximize | Optuna TPE | completed | 24 | 0.691315 | 0.609035 | [CV](local_tpe_v3/sessions/case_1464_137_maximize/optuna_tpe/results.jsonl), [test](local_tpe_v3/sessions/case_1464_137_maximize/optuna_tpe/final_evaluation.json), [journal](local_tpe_v3/sessions/case_1464_137_maximize/optuna_tpe/local_journal.json) |
| case_1464_137_maximize | Theo luật | completed | 24 | 0.690812 | 0.560213 | [CV](sessions/case_1464_137_maximize/rule_based/results.jsonl), [test](sessions/case_1464_137_maximize/rule_based/final_evaluation.json), [journal](sessions/case_1464_137_maximize/rule_based/local_journal.json) |
| case_1464_137_maximize | LLM có feedback | completed | 24 | 0.680462 | 0.564327 | [CV](sessions/case_1464_137_maximize/llm_agent/results.jsonl), [test](sessions/case_1464_137_maximize/llm_agent/final_evaluation.json), [quyết định](sessions/case_1464_137_maximize/llm_agent/decisions.jsonl) |
| case_1464_137_maximize | LLM không feedback | completed | 24 | 0.703538 | 0.613040 | [CV](sessions/case_1464_137_maximize/llm_no_feedback/results.jsonl), [test](sessions/case_1464_137_maximize/llm_no_feedback/final_evaluation.json), [quyết định](sessions/case_1464_137_maximize/llm_no_feedback/decisions.jsonl) |
| case_1464_2026_maximize | Random Search | completed | 24 | 0.660723 | 0.627500 | [CV](sessions/case_1464_2026_maximize/random_search/results.jsonl), [test](sessions/case_1464_2026_maximize/random_search/final_evaluation.json), [journal](sessions/case_1464_2026_maximize/random_search/local_journal.json) |
| case_1464_2026_maximize | Optuna TPE | completed | 24 | 0.660723 | 0.627500 | [CV](local_tpe_v3/sessions/case_1464_2026_maximize/optuna_tpe/results.jsonl), [test](local_tpe_v3/sessions/case_1464_2026_maximize/optuna_tpe/final_evaluation.json), [journal](local_tpe_v3/sessions/case_1464_2026_maximize/optuna_tpe/local_journal.json) |
| case_1464_2026_maximize | Theo luật | completed | 24 | 0.662184 | 0.627500 | [CV](sessions/case_1464_2026_maximize/rule_based/results.jsonl), [test](sessions/case_1464_2026_maximize/rule_based/final_evaluation.json), [journal](sessions/case_1464_2026_maximize/rule_based/local_journal.json) |
| case_1464_2026_maximize | LLM có feedback | interrupted | 18 | 0.642259 | 0.576544 | [CV](sessions/case_1464_2026_maximize/llm_agent/results.jsonl), [test](sessions/case_1464_2026_maximize/llm_agent/final_evaluation.json), [quyết định](sessions/case_1464_2026_maximize/llm_agent/decisions.jsonl) |
| case_1464_2026_maximize | LLM không feedback | interrupted | 1 | 0.525650 | 0.605928 | [CV](sessions/case_1464_2026_maximize/llm_no_feedback/results.jsonl), [test](sessions/case_1464_2026_maximize/llm_no_feedback/final_evaluation.json), [quyết định](sessions/case_1464_2026_maximize/llm_no_feedback/decisions.jsonl) |
| case_1494_42_maximize | Random Search | completed | 24 | 0.859196 | 0.839666 | [CV](sessions/case_1494_42_maximize/random_search/results.jsonl), [test](sessions/case_1494_42_maximize/random_search/final_evaluation.json), [journal](sessions/case_1494_42_maximize/random_search/local_journal.json) |
| case_1494_42_maximize | Optuna TPE | completed | 24 | 0.860655 | 0.839666 | [CV](local_tpe_v3/sessions/case_1494_42_maximize/optuna_tpe/results.jsonl), [test](local_tpe_v3/sessions/case_1494_42_maximize/optuna_tpe/final_evaluation.json), [journal](local_tpe_v3/sessions/case_1494_42_maximize/optuna_tpe/local_journal.json) |
| case_1494_42_maximize | Theo luật | completed | 24 | 0.859196 | 0.839666 | [CV](sessions/case_1494_42_maximize/rule_based/results.jsonl), [test](sessions/case_1494_42_maximize/rule_based/final_evaluation.json), [journal](sessions/case_1494_42_maximize/rule_based/local_journal.json) |
| case_1494_42_maximize | LLM có feedback | budget_exhausted | 20 | 0.863237 | 0.825476 | [CV](sessions/case_1494_42_maximize/llm_agent/results.jsonl), [test](sessions/case_1494_42_maximize/llm_agent/final_evaluation.json), [quyết định](sessions/case_1494_42_maximize/llm_agent/decisions.jsonl) |
| case_1494_42_maximize | LLM không feedback | completed | 24 | 0.859196 | 0.839666 | [CV](sessions/case_1494_42_maximize/llm_no_feedback/results.jsonl), [test](sessions/case_1494_42_maximize/llm_no_feedback/final_evaluation.json), [quyết định](sessions/case_1494_42_maximize/llm_no_feedback/decisions.jsonl) |
| case_1494_137_maximize | Random Search | completed | 24 | 0.859465 | 0.855196 | [CV](sessions/case_1494_137_maximize/random_search/results.jsonl), [test](sessions/case_1494_137_maximize/random_search/final_evaluation.json), [journal](sessions/case_1494_137_maximize/random_search/local_journal.json) |
| case_1494_137_maximize | Optuna TPE | completed | 24 | 0.850654 | 0.831335 | [CV](local_tpe_v3/sessions/case_1494_137_maximize/optuna_tpe/results.jsonl), [test](local_tpe_v3/sessions/case_1494_137_maximize/optuna_tpe/final_evaluation.json), [journal](local_tpe_v3/sessions/case_1494_137_maximize/optuna_tpe/local_journal.json) |
| case_1494_137_maximize | Theo luật | completed | 24 | 0.860107 | 0.868667 | [CV](sessions/case_1494_137_maximize/rule_based/results.jsonl), [test](sessions/case_1494_137_maximize/rule_based/final_evaluation.json), [journal](sessions/case_1494_137_maximize/rule_based/local_journal.json) |
| case_1494_137_maximize | LLM có feedback | budget_exhausted | 20 | 0.855782 | 0.830181 | [CV](sessions/case_1494_137_maximize/llm_agent/results.jsonl), [test](sessions/case_1494_137_maximize/llm_agent/final_evaluation.json), [quyết định](sessions/case_1494_137_maximize/llm_agent/decisions.jsonl) |
| case_1494_137_maximize | LLM không feedback | completed | 24 | 0.853283 | 0.834510 | [CV](sessions/case_1494_137_maximize/llm_no_feedback/results.jsonl), [test](sessions/case_1494_137_maximize/llm_no_feedback/final_evaluation.json), [quyết định](sessions/case_1494_137_maximize/llm_no_feedback/decisions.jsonl) |
| case_1494_2026_maximize | Random Search | completed | 24 | 0.851681 | 0.845760 | [CV](sessions/case_1494_2026_maximize/random_search/results.jsonl), [test](sessions/case_1494_2026_maximize/random_search/final_evaluation.json), [journal](sessions/case_1494_2026_maximize/random_search/local_journal.json) |
| case_1494_2026_maximize | Optuna TPE | completed | 24 | 0.850143 | 0.836402 | [CV](local_tpe_v3/sessions/case_1494_2026_maximize/optuna_tpe/results.jsonl), [test](local_tpe_v3/sessions/case_1494_2026_maximize/optuna_tpe/final_evaluation.json), [journal](local_tpe_v3/sessions/case_1494_2026_maximize/optuna_tpe/local_journal.json) |
| case_1494_2026_maximize | Theo luật | completed | 24 | 0.861101 | 0.871093 | [CV](sessions/case_1494_2026_maximize/rule_based/results.jsonl), [test](sessions/case_1494_2026_maximize/rule_based/final_evaluation.json), [journal](sessions/case_1494_2026_maximize/rule_based/local_journal.json) |
| case_1494_2026_maximize | LLM có feedback | budget_exhausted | 21 | 0.868359 | 0.875123 | [CV](sessions/case_1494_2026_maximize/llm_agent/results.jsonl), [test](sessions/case_1494_2026_maximize/llm_agent/final_evaluation.json), [quyết định](sessions/case_1494_2026_maximize/llm_agent/decisions.jsonl) |
| case_1494_2026_maximize | LLM không feedback | completed | 24 | 0.853698 | 0.843580 | [CV](sessions/case_1494_2026_maximize/llm_no_feedback/results.jsonl), [test](sessions/case_1494_2026_maximize/llm_no_feedback/final_evaluation.json), [quyết định](sessions/case_1494_2026_maximize/llm_no_feedback/decisions.jsonl) |

## Đường cong CV

![Best-so-far](cv_curves.png)

Trung bình trên ba seed, vùng mờ là sample std. Run dừng sớm giữ nguyên incumbent ở lượt sau; xem số lượt thực chạy trong bảng. Không tuyên bố các đường đã dùng cùng số fit hoặc cùng thời gian thực tế.

[CSV đầy đủ](results.csv) · [Số liệu và chênh lệch từng cặp](report_data.json) · [Audit](verification.json) · [Mẫu reasoning cố định](reasoning_samples.json)
