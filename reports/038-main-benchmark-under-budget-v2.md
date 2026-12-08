# 038 — Cập nhật so sánh 5 phương pháp theo trần v2

**Ngày:** 2026-11-16  
**Liên quan roadmap:** tuần 7–8  
**Trạng thái:** hoàn tất ma trận 45 kết quả bằng replay có kiểm chứng và phần bổ sung cần thiết.

## Kết quả chính

Dùng lại 42 test, refit/test 3 cấu hình đổi incumbent; đủ 45 kết quả. GPT-5 mini low vẫn là LLM đã chọn. Bảng dưới dùng trần A/B 0,089/0,104 USD.

| Phương pháp | KC2 | Blood Transfusion | QSAR |
| --- | ---: | ---: | ---: |
| Random Search | 0,644529 | 0,610456 | 0,846874 |
| Optuna TPE | 0,698302 | 0,619320 | 0,835801 |
| Theo luật | 0,663978 | 0,590957 | 0,859808 |
| LLM có feedback | 0,691827 | 0,557601 | 0,849917 |
| LLM không feedback | 0,678844 | 0,629642 | 0,839252 |

Agent chưa chứng minh hơn TPE hay bản không feedback: chênh lệch test lần lượt −0,018026 và −0,016131. Không bỏ các seed kém hoặc phiên lỗi.

## Công việc và quyết định

1. Kiểm tra source archive, kết quả đã commit, split, cấu hình cuối và model artifact cũ; dùng đúng TPE revision 3 đã sửa trước benchmark v1.
2. Áp guard v2 lên từng request theo đúng thứ tự, dùng token profile GPT-5 mini đã khóa từ bước chọn model. Giữ prefix liên tục đến request đầu không đủ tiền; không dùng test để chọn điểm dừng. Năm phiên ML rút ngắn; 37 phiên giữ số kết quả, ba phiên tăng số kết quả.
3. Giữ nguyên ba ca hạ tầng cũ. Riêng Blood seed 2026 có 18 ML; khoản giữ cho request unknown cũ không vừa cap mới nên dừng prefix trước request đó. Khoản cũ vẫn tính trong nghiên cứu, không hoàn tiền giả định. Đây là xử lý kế toán của một ca lỗi, không phải phát hiện thêm cấu hình ML vượt trần.
4. Chỉ mở lại ba QSAR từng dừng bởi guard cũ. Lần đầu gặp APIConnectionError; giữ reservation 0,01020550 USD và log trong segment ban đầu. Recovery riêng trừ khoản này khỏi cả ngân sách case seed 42 và tổng nghiên cứu. Không tự retry trong SDK.
5. Thêm 8 response, 8 kết quả ML. QSAR seed 42/137 dừng theo cap ở 22/23 kết quả, seed 2026 đủ 24. LR không cải thiện hoặc lượt mới kém vẫn được giữ.
6. Khóa 45 cấu hình chọn bằng CV trước test. Refit/test Blood seed 137 và QSAR seed 42/137; 42 cấu hình còn lại dùng lại kết quả test vì cấu hình và dữ liệu/split không đổi.

## Đầu ra

- [Bản trình bày hiện hành](../docs/MAIN_BENCHMARK_RESULTS.md), [45 hàng và mean/std](../artifacts/main_benchmark_v2/RESULTS.md).
- [Analysis/prefix](../artifacts/main_benchmark_v2/analysis.json), [khóa lựa chọn trước test](../artifacts/main_benchmark_v2/contract.json), [summary](../artifacts/main_benchmark_v2/summary.json), [verification](../artifacts/main_benchmark_v2/verification.json).
- [Hợp đồng bổ sung](../artifacts/main_benchmark_v2/extension_contract.json), [segment lỗi](../artifacts/main_benchmark_v2/ledger.jsonl), [hợp đồng recovery](../artifacts/main_benchmark_v2/recovery_01/contract.json), [ledger response mới](../artifacts/main_benchmark_v2/recovery_01/ledger.jsonl).
- Mã: [audit](../scripts/audit_main_v2.py), [recovery](../scripts/recover_main_v2.py), [khóa/refit test](../scripts/finalize_main_v2.py), [kiểm chứng độc lập](../scripts/verify_main_v2.py). Giữ nguyên dữ liệu và mã đóng băng v1.

## Kiểm tra và bằng chứng

`python scripts/verify_main_v2.py` xác nhận đủ 45 cặp, 42 test dùng lại, 3 refit thành công, 5 prefix ngắn hơn, 3 dài hơn, 8 response mới/8 ML mới. Kiểm tra checksum nguồn, prefix cũ nguyên vẹn, cấu hình CV chọn đúng, hash model refit, chi phí trong cap và ledger toàn nghiên cứu. Audit còn tái dựng memory/evidence của Agent và allowlist request không feedback.

Chi phí mới theo usage **0,03795650 USD**; tính vào ngân sách **0,04816200 USD**. Tổng **4,28960485/5 USD**, còn **0,71039515 USD**. Chi phí các phần lịch sử bị loại khỏi prefix không bị xóa khỏi tổng đã chi. Không gọi các prefix-cost là khoản chi mới. Chưa đối soát hóa đơn.

## Hạn chế và việc chưa làm

- Replay + extension, không phải đợt thử độc lập. Test đã xem từ v1 và CV đã xuất hiện trong nghiên cứu ngân sách; không tuyên bố bằng chứng tổng quát hóa độc lập mới.
- Token profile thực nghiệm không phải bảo đảm của nhà cung cấp; giữ riêng các request không rõ usage. Hai phiên mới dừng dưới 24 là kết quả hợp lệ của giới hạn ngân sách.
- Không chấm lại toàn bộ rubric v2; ví dụ reasoning cũ chỉ dùng khi lượt đó còn trong prefix. Chưa có người chấm độc lập. Không chọn chạy thêm để cố làm Agent thắng.

## Bước tiếp theo

Dùng bản trình bày hiện hành cho báo cáo; nếu đánh giá phiên bản Agent mới thì tạo protocol/đợt thực nghiệm riêng. Việc chấm rubric độc lập và demo là đầu việc tiếp theo, không phát sinh API trong đầu việc cập nhật tài liệu này.
