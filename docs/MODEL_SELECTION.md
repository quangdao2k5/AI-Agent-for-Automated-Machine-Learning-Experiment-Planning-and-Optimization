# Chọn LLM trong trần chi phí đã chốt

Ngày đăng ký giao thức: 13/11/2026. Chọn LLM cho Agent; không thay tám mô hình ML.

## Kết luận ngày 14/11/2026

**Chọn GPT-5 mini (`gpt-5-mini-2025-08-07`, `low`) cho benchmark tiếp theo.** Giữ nguyên sáu trần; [cấu hình đã chọn](../configs/selected_llm_v1.json).

| Model | Target đạt | Diabetes maximize | Breast-w maximize | Phí bảo thủ / sáu case |
| --- | ---: | ---: | ---: | ---: |
| GPT-5 mini | 4/4 | 0,740763 | 0,978457 | 0,266552 USD — replay lịch sử |
| GPT-4.1 mini | 4/4 | 0,737168 | 0,976533 | 0,169409 USD — chạy mới |
| GPT-5.4 nano | 3/4 | 0,742292 | 0,972544 | 0,182630 USD — chạy mới |

Hai cột maximize là best CV macro-F1. GPT-5 mini cùng đạt 4/4 target như GPT-4.1 mini, nhưng cao hơn ở cả hai maximize. Nano tốt nhất trên Diabetes nhưng hụt target Madelon. Chọn theo chất lượng trong trần, không theo model rẻ nhất.

Chi phí mới toàn bộ: **0,34500392 USD theo usage / 0,35203880 USD bảo thủ**. Tổng bảo thủ đợt đã duyệt: **2,34309155/5 USD**, còn **2,65690845 USD**. 12 phiên mới, 127 API response, 120/120 ML mới chạy thành công; không có request mới chưa rõ usage. Sáu replay không gọi API/train lại.

Đây là sàng lọc ba cấu hình trên sáu case hiệu chỉnh, không phải xếp hạng phổ quát: chưa lặp sampling LLM; trần ban đầu được hiệu chỉnh bằng GPT-5 mini. Hai phiên ứng viên dừng do nhãn hành động không khớp mốc incumbent; cấu hình ML không nhất thiết sai. [Minh họa cụ thể](../artifacts/week7/model_selection_v1/reasoning_examples.md) phân biệt lỗi protocol với reasoning và giới hạn của validator. Nếu thay prompt/quy ước thì cần kiểm tra lại kết quả chọn model.

[Bảng 18 trường hợp và đồ thị](../artifacts/week7/model_selection_v1/RESULTS.md) · [Báo cáo 029](../reports/029-llm-selection-under-caps.md).

## Giao thức trước khi đo

So sánh GPT-5 mini (low, bản đang dùng), GPT-5.4 nano (low) và GPT-4.1 mini (không có reasoning_effort). Hai ứng viên mới đại diện model reasoning nhỏ thế hệ mới và model mini theo chỉ dẫn. Đây là sàng lọc ba cấu hình, không phải tuyên bố tốt nhất trong mọi LLM. Tài khoản liệt kê được các snapshot; hai ứng viên mới đã trả lời schema trong phiên thật.

Giữ nguyên prompt v4, schema, validator, dữ liệu/fold/seed, tám model ML, 24 kết quả ML tối đa và sáu trần. Một case/nhóm trên năm dataset hiệu chỉnh; không dùng dataset xác nhận ngân sách để chọn model. Target đã có witness hợp lệ nhưng witness không gửi LLM.

Xếp hạng theo thứ tự: số target đạt (4 case) → trung bình tỷ lệ giảm phần lỗi còn lại `(best - baseline)/(1 - baseline)` ở 2 case maximize → tỷ lệ đề xuất được thực thi trên số response → chi phí bảo thủ thấp hơn. Kiểm tra claim số, tham chiếu và cấu hình bằng code; đọc thêm mẫu lập luận, không coi validator là chứng minh toàn bộ reasoning đúng. Không gộp macro-F1 thô giữa dataset làm điểm chính.

GPT-5 mini dùng lại tiền tố lịch sử có thể được nhận theo đúng quy tắc trần mới: trước từng call phải còn đủ mức dự phòng 0,022548 USD. Dừng tiền tố trước call không đủ tiền; không chọn các bước tốt ở cuối quỹ đạo. Đây là replay offline, không giả là API mới. Context ngân sách ML ở tiền tố vẫn là 24 lượt như hai ứng viên mới. Giá, thời điểm gọi và tính ngẫu nhiên là giới hạn phép so sánh.

Mỗi ứng viên mới chạy trước một bước ở case MAGIC để kiểm tra transport/schema, sau đó tiếp tục chính phiên đó; không bỏ chi phí probe. Không sửa prompt theo kết quả ứng viên. Hai lỗi đề xuất liên tiếp kết thúc phiên và tính là thất bại của cấu hình trong bộ chạy hiện tại.

## Trần và nguồn giá

Sáu trần giữ nguyên [chính sách](BUDGET_POLICY.md). Tổng giai đoạn này tối đa 1 USD; tổng đợt cũ và mới không vượt 5 USD đã duyệt. Trước giai đoạn này tổng bảo thủ là 1,99105275 USD. Mỗi request được ghi reservation trước khi gửi; request không rõ kết quả giữ nguyên toàn bộ reservation và dừng, không tự gọi lại.

| Snapshot | Input / cached / output (USD / triệu token) | Dự phòng mỗi request tối đa |
| --- | --- | --- |
| gpt-5-mini-2025-08-07 | 0,25 / 0,025 / 2 | 0,022548 USD |
| gpt-5.4-nano-2026-03-17 | 0,20 / 0,02 / 1,25 | 0,0166384 USD |
| gpt-4.1-mini-2025-04-14 | 0,40 / 0,10 / 1,60 | 0,0296768 USD |

Giá Standard lấy từ [OpenAI Pricing](https://developers.openai.com/api/docs/pricing), không dùng Batch/Flex. Khả năng model: [GPT-5.4 nano](https://developers.openai.com/api/docs/models/gpt-5.4-nano), [GPT-4.1 mini](https://developers.openai.com/api/docs/models/gpt-4.1-mini). Dự phòng = 58.192 token input × giá input + 4.000 token output × giá output. 58.192 là giới hạn admission của ứng dụng, không phải context window của model. Chi phí là ước tính theo usage và bảng giá, chưa đối soát hóa đơn nhà cung cấp API.

## Bằng chứng

- [Cấu hình khóa trước chạy](../configs/model_selection_v1.json).
- [Danh sách model tài khoản trả về](../artifacts/week7/model_selection_v1/availability.json).
- [Số liệu đã đối soát](../artifacts/week7/model_selection_v1/analysis.json), [kiểm chứng](../artifacts/week7/model_selection_v1/verification.json) và [nhật ký API mới](../artifacts/week7/model_selection_v1/ledger.jsonl).
