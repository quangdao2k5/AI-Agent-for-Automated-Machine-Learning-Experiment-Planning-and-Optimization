# Benchmark lựa chọn LLM — Agent v7, trần v4

**Studio ngày 12/12/2026 dùng GPT‑5.4 nano low cho phiên mới.** Bảng dưới giữ kết quả tại thời điểm lựa chọn. [Quyết định sau khi GPT‑5 mini ngừng phục vụ](../reports/085-feedback-and-stacking.md) · [Phiên thật trên Studio](../reports/087-studio-release.md)

**Lựa chọn sau kiểm chứng trên Raisin.** Chọn **GPT‑5 mini low** với macro-F1 test trung bình **0,860781**. Chênh lệch so với GPT‑5.4 nano low là **0,005 điểm phần trăm**. [Báo cáo 061](../reports/061-llm-selection-holdout-raisin.md).

**Cập nhật 29/11/2026.** Đã đánh giá ba LLM trên cùng 8 dataset × 3 seed. Dùng lại 24 phiên GPT-5 mini và bổ sung 48 phiên cho hai đối chứng.

**Kết quả:** GPT-5.4 nano low đứng đầu với **74.33/100**, được chọn trong phạm vi screening development này. Chưa phải chứng minh tốt nhất trên dữ liệu mới hoặc tốt nhất về reasoning.

## 1. Tiêu chí và kết quả

| Tiêu chí | Điểm | Cách tính |
| --- | ---: | --- |
| T — Đạt target | 50 | Trung bình target trong seed → seed trong dataset → dataset trong nhóm → bốn nhóm target, nhân 50 |
| G — Cải thiện Maximize | 30 | `(best_trong_trần−LR)/(1−LR)` chặn [0,1], trung bình seed → dataset → hai nhóm A/B, nhân 30 |
| V — Proposal thực thi | 20 | Tổng proposal thực thi / tổng API attempt được phép trong các mục tiêu, nhân 20; request dùng chung chỉ tính một lần |
| Ngân sách | Điều kiện | Không cộng điểm vì rẻ, không dùng tiền phá hòa |

| Hạng | Model | Target đạt /39 | T /50 | G /30 | V /20 | Tổng /100 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | GPT-5.4 nano low | 33/39 | 43.06 | 11.83 | 19.44 | **74.33** |
| 2 | GPT-5 mini low | 34/39 | 44.44 | 11.59 | 17.69 | **73.73** |
| 3 | GPT-4.1 mini | 32/39 | 43.75 | 11.38 | 17.40 | **72.53** |

Điểm tổng dùng các giá trị chưa làm tròn. Cột target là số đếm trực tiếp. T tính theo tỷ lệ đã cân bằng bốn nhóm, dataset và seed. V đo tỷ lệ đề xuất đi đến thực thi, kể cả lượt ML trả lỗi. T và G đo hiệu quả tối ưu.

GPT-5.4 nano low hơn GPT-5 mini low 0.60 điểm. Chênh lệch theo tiêu chí là T -1.39, G +0.25 và V +1.74. Điểm dẫn đầu thuộc bộ development đã dùng để hiệu chỉnh trần. Cần kiểm chứng trên dataset khác để đánh giá mức độ ổn định.

## 2. Kết quả theo sáu nhóm

| Nhóm | Trần USD | GPT-5 mini | GPT-4.1 mini | GPT-5.4 nano |
| --- | ---: | ---: | ---: | ---: |
| Target thấp A | 0.011 | 91.67% | 83.33% | 100.00% |
| Target cao A | 0.051 | 88.89% | 83.33% | 77.78% |
| Target thấp B | 0.012 | 83.33% | 100.00% | 100.00% |
| Target cao B | 0.027 | 91.67% | 83.33% | 66.67% |
| Maximize A | 0.036 | 42.13% | 43.13% | 43.41% |
| Maximize B | 0.066 | 35.11% | 32.75% | 35.48% |

Bốn hàng Target ghi tỷ lệ đạt đã cân bằng dataset, seed và target. Hai hàng Maximize ghi phần trăm khoảng cách từ LR đến macro-F1 bằng 1 mà model thu hẹp được.

## 3. Cách thực hiện và phần dùng lại

- Dùng toàn bộ 24 dataset–seed đã khóa: Breast-w, Madelon, QSAR, MAGIC, Phoneme, Blood Transfusion, Sonar, Spambase × seed 42/137/2026. Cùng baseline, registry, 9-fold, Agent v7/repair, tối đa 24 lượt ML gồm LR và 46 request.
- 39 target có witness đo trên đúng 9-fold và 24 yêu cầu Maximize. Các target/cap chỉ nằm ở bộ dừng bên ngoài, không gửi LLM. Một quỹ đạo phục vụ nhiều mục tiêu; 63 mục tiêu không phải 63 phiên độc lập.
- Mỗi mục tiêu dừng tại target đầu tiên hoặc request đầu tiên không đủ tiền. Không lấy kết quả sau điểm dừng. Chỉ thu thập tiếp khi còn ít nhất một mục tiêu đủ tiền; không cộng các cap với nhau.
- Giữ toàn bộ 24 chuỗi GPT-5 mini đã có, chỉ tính tiền tố hợp lệ dưới trần. Hai model đối chứng chạy mới với cùng hệ thống; cache ML dùng lại theo cấu hình/fold/receipt. Giữ output bị từ chối và các kết quả không cải thiện.
- Không dùng bảng 18 cặp 3-fold cũ làm kết quả mới. Bảng đó giữ ở [benchmark v2 lịch sử](LLM_SELECTION_BENCHMARK_V2.md). Không so trực tiếp điểm tổng v2 và v4 vì ma trận và phép đo khác nhau.

## 4. Chi phí, kiểm tra và giới hạn

Đợt bổ sung tiêu thụ **2.08343857 USD theo usage** và **2.21043105 USD tính vào ngân sách**, dưới giới hạn **2.778 USD**.

| Model | Lượt ML đề xuất được tính điểm | Lời gọi được tính điểm | Usage mới (USD) | Chi phí mới tính vào ngân sách (USD) |
| --- | ---: | ---: | ---: | ---: |
| GPT-5.4 nano low | 518 | 533 | 1.00418177 | 1.04546545 |
| GPT-5 mini low | 376 | 425 | 0 (dùng lại) | 0 (dùng lại) |
| GPT-4.1 mini | 421 | 484 | 1.07925680 | 1.16496560 |

Audit 72 phiên, 1662 response đã nhận, 3 request chưa rõ usage, 1491 action và 4473 khối 3-fold. Kiểm tra context, schema, cấu hình thực thi, kết quả 9-fold, chi phí và điểm dừng. Toàn bộ log lưu 171 output bị từ chối, gồm cả đoạn GPT-5 mini dùng cho hiệu chỉnh trần trước đây.

Nano trên MAGIC seed 2026 gặp timeout ở request thứ 17. Phiên giữ 17 lượt ML đã chạy, gồm LR. Khoản 0.00643460 USD được tính vào ngân sách khi usage chưa rõ. Phần còn lại 0.00210135 USD không đủ cho request tiếp theo với cùng giới hạn output. Request timeout đi vào mẫu số V.

GPT-5.4 nano low trên Spambase seed 137 tiếp tục từ kết quả đã lưu sau timeout. Giữ 0.00666960 USD trong trần và tính cả request này khi chấm V. Phiên kết thúc với 24 lượt ML gồm LR.

GPT-5.4 nano low trên Spambase seed 2026 tiếp tục từ kết quả đã lưu sau timeout. Giữ 0.00555420 USD trong trần và tính cả request này khi chấm V. Phiên kết thúc với 24 lượt ML gồm LR.

- Trần đã fit bằng GPT-5 mini và bộ dữ liệu này đã dùng phát triển policy: đây là screening development, có thể thuận lợi cho model hiệu chỉnh. Không tuyên bố khác biệt có ý nghĩa thống kê hoặc thay thế kiểm chứng trên dữ liệu chưa dùng phát triển.
- Giá/usage là ước tính theo giá chuẩn công bố, không phải hóa đơn endpoint. Nguồn: [GPT-5 mini](https://developers.openai.com/api/docs/models/gpt-5-mini), [GPT-4.1 mini](https://developers.openai.com/api/docs/models/gpt-4.1-mini), [GPT-5.4 nano](https://developers.openai.com/api/docs/models/gpt-5.4-nano).
- Mỗi model có một quỹ đạo cho mỗi dataset–seed; ba seed thay đổi phép chia dữ liệu, không phải ba lần lặp LLM trên cùng context. Chưa đo riêng độ biến thiên do sinh ngẫu nhiên của API.
- Chưa đổi runner mặc định hoặc chạy lại năm phương pháp; cấu hình chọn mới được lưu riêng. Rubric reasoning/feedback là đầu việc riêng.

## 5. Minh chứng và việc tiếp theo

- [Protocol trước API](LLM_SELECTION_V4_PROTOCOL.md), [contract](../artifacts/model_selection_v4/contract.json), [từng mục tiêu và bảng điểm](../artifacts/model_selection_v4/analysis.json), [audit](../artifacts/model_selection_v4/all_audit.json).
- [Cấu hình LLM được chọn](../configs/selected_llm_v4.json), [báo cáo đầu việc 060](../reports/060-matched-llm-selection-v4.md).
- Bước tiếp theo: khóa hệ thống sử dụng model đã chọn, hoàn thiện đánh giá feedback/rubric và xác nhận trên dữ liệu chưa dùng phát triển; không mặc định chạy lại cả roadmap.
