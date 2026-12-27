# 096 — Kiểm tra từng giả thuyết bằng số lỗi và thử tinh chỉnh ngưỡng

**Ngày 16/12/2026** · Hoàn thiện ML Studio sau [thử nghiệm 095](095-studio-adaptive-feedback.md) · Đã triển khai hiển thị và kiểm thử trên máy.

## Kết quả chính

**Web đã hiển thị số báo nhầm và bỏ sót trước và sau mỗi thay đổi của Agent.** Trong 64 lượt GPT trên bốn bộ dữ liệu, có 11 lượt tăng Macro-F1 khi giữ nguyên ngưỡng. Trong đó, năm lượt tăng báo nhầm và ba lượt tăng bỏ sót. Người dùng có thể chọn các lượt này ngay trên biểu đồ để kiểm tra dự báo.

**Giữ cách chọn ngưỡng hiện tại.** Thử 99 ngưỡng cho cấu hình đã chọn không làm thay đổi điểm test của cả bốn phiên v1. Phần hiển thị mới giữ nguyên mô hình, cách xếp hạng và kết quả các phiên đã lưu.

## Công việc và quyết định

[Mở lượt 18 trong Studio](http://127.0.0.1:8765/#demo-steps/18) · [Xem ảnh nếu chưa chạy máy chủ](evidence/096-turn18.png)

Ví dụ trên Taiwanese Bankruptcy, GPT đề xuất tăng số lá để giảm bỏ sót. Cả ba lượt sau đều lấy cấu hình lượt 9 có 31 lá làm gốc, dùng ngưỡng 0,03 và cùng các phần chia CV.

| Lượt | Số lá tối đa | Thay đổi Macro-F1 so với lượt 9 |
|---|---:|---:|
| 13 | 15 | −0,02491 |
| 17 | 7 | −0,07953 |
| 18 | 63 | +0,00202 |

Khi tăng lên 63 lá, trung bình số ca báo nhầm giảm từ 134,67 xuống 130,67 nhưng số ca bỏ sót tăng từ 75,33 lên 75,67. **GPT dự báo đúng chiều thay đổi của Macro-F1. Số liệu bác bỏ kỳ vọng giảm bỏ sót trong lần thử này.** Điểm tăng ở hai trong ba lần chia CV.

Web chỉ liệt kê các lượt trước có cùng cấu hình gốc, cùng tham số và cùng ngưỡng so sánh. Đây là phần đối chiếu do Studio tạo cho người xem. Lời giải thích GPT đưa ra trước lúc đo được giữ riêng. Tám lượt khởi tạo cố định và chế độ 079 vẫn được trình bày theo cách chạy thực tế của chúng.

## Đầu ra

- [Tính số lỗi cùng ngưỡng](../scripts/studio_diagnostics.py) · [Máy chủ và giới hạn đầu ra](../scripts/studio_web.py) · [Giao diện từng lượt](../web/studio/hypothesis.js)
- [Kiểm tra độc lập](../scripts/audit_studio_errors.py) · [Số liệu 64 lượt](evidence/096-error-audit.json) · [Kiểm thử](../tests/test_studio_diagnostics.py)
- [Thí nghiệm chọn ngưỡng](../scripts/study_studio_cutoff.py) · [Các lựa chọn khóa từ CV](evidence/096-cutoff-lock.json) · [Điểm test từng phiên](evidence/096-cutoffs.json)

## Kiểm tra và bằng chứng

### 1. Đối chiếu với số đếm thực tế

Mỗi lần kiểm định chéo (CV) chia tập phát triển thành ba phần và dự đoán mỗi mẫu đúng một lần khi mẫu đó được giữ lại. Hệ thống lặp lại quy trình ba lần. Các số thập phân là trung bình ba lần đếm.

Trong 42/64 lượt, ngưỡng được chọn sau khi đo khác ngưỡng gốc. Nếu lấy số lỗi cuối lượt để chấm giả thuyết thì thay đổi tham số và thay đổi ngưỡng sẽ bị trộn với nhau. Với các bản ghi cũ, Studio lấy số mẫu dương P và tổng số mẫu N của mỗi lần CV, rồi dùng Recall và Accuracy tại ngưỡng gốc để khôi phục số lỗi trung bình.

- Bỏ sót trung bình = P × (1 − Recall).
- Báo nhầm trung bình = N × (1 − Accuracy) − số bỏ sót trung bình.

Chỉ hiển thị khi các lần CV có cùng số mẫu mỗi lớp, tổng số lỗi trên ba lần khớp số nguyên và khớp các số đếm gốc có sẵn. Đã chạy lại 96 cấu hình bằng CPU với các đề xuất GPT đã lưu. Cả 64 cặp số trước và sau thay đổi đều khớp với số đếm trực tiếp từ dự đoán CV ở ngưỡng gốc. Không dùng test để tính các số này.

| Phiên v1 | Lượt GPT đã kiểm tra | Lượt tăng Macro-F1 cùng ngưỡng | Trong số đó, lượt tăng một loại lỗi |
|---|---:|---:|---|
| Phoneme | 16 | 3 | 15, 17 |
| Pumpkin Seeds | 16 | 3 | 18 |
| PC4 | 16 | 2 | 19, 22 |
| Taiwanese Bankruptcy | 16 | 3 | 9, 18, 19 |

### 2. Thử tinh chỉnh ngưỡng cuối

Giữ cố định cấu hình thắng và các dự đoán của nó. So ngưỡng cũ với 99 mức từ 0,01 đến 0,99, bước 0,01. Chỉ đổi nếu Macro-F1 CV tốt hơn ở ít nhất hai trong ba lần chia và không giảm ở lần nào. Ưu tiên điểm trung bình cao nhất, sau đó đến ngưỡng gần mức cũ nhất rồi ngưỡng nhỏ hơn. Đã lưu lựa chọn trước khi chấm lại test.

| Nguồn | Số phiên đổi ngưỡng | Test tăng / hòa / giảm | Macro-F1 test cũ → mới |
|---|---:|---:|---:|
| Bốn phiên v1 từ [092](092-studio-hypotheses.md) và [093](093-studio-three-datasets.md) | 0/4 | 0 / 4 / 0 | 0,841690 → 0,841690 |
| Nhánh Studio 079 từ [085](085-feedback-and-stacking.md), 12 bộ × 3 seed | 4/36 | 1 / 34 / 1 | 0,950163 → 0,950218 |

Phoneme giữ 0,55, Pumpkin Seeds giữ 0,50, PC4 giữ 0,24 và Taiwanese Bankruptcy giữ 0,03. Trung bình bốn phiên có thêm Phoneme so với bảng ba bộ của báo cáo 095. Trong 36 phiên lịch sử, điểm chỉ đổi trên hai ca mô phỏng. Circles seed 137 tăng 0,003986 và Radial seed 42 giảm 0,001998. Tiêu chí đặt trước yêu cầu tăng trung bình và không giảm trên bốn phiên hiện tại, đồng thời tăng trung bình và thắng nhiều hơn thua trên 36 phiên lịch sử. Cả hai nhóm đều chưa đạt.

### 3. Độ ổn định của web

Sau hai phản hồi bị cắt trong 095, web cho phép tối đa 1.200 token thay vì 600 token đầu ra khi ngân sách còn đủ. Nếu thiếu, web vẫn kiểm tra phương án 600 token trước khi quyết định dừng. Mỗi lượt gửi tối đa một yêu cầu, vẫn áp trần USD của nhóm. Không tự động gọi lại hoặc thay GPT bằng luật trên web.

Với mức đã chi trước từng lần gọi trong lịch sử v1, cả 64 yêu cầu đều đủ ngân sách để đặt giới hạn 1.200. Phản hồi v1 dài nhất trước đây là 534 token. Đây là kiểm tra khả năng cấp ngân sách, chưa đo chi phí chạy mới với giới hạn này.

- 39 kiểm thử Studio và tám ca HTTP đạt. Phần HTTP và Chromium dùng GPT mô phỏng khi cần tạo phiên.
- Chromium kiểm tra kích thước 1.280 và 375 px, hai chế độ, lịch sử và gói mô hình. Trên máy chủ thật đã mở lại sáu phiên 093 và chọn đủ 24 điểm của mẫu ở 375 px, không tràn ngang.
- Đợt 096 dùng CPU và dữ liệu đã lưu, chi phí API thêm bằng 0 USD.

Lệnh kiểm tra tại thư mục gốc. Lệnh đối chiếu số lỗi dùng dữ liệu, sổ chi phí Phoneme và nguồn 093 đã lưu trên máy nghiên cứu. Lệnh trình duyệt cần Playwright và Chromium.

```sh
web/studio/.venv/bin/python -m scripts.audit_studio_errors
web/studio/.venv/bin/python -m unittest discover -s tests -p 'test_studio*.py' -q
web/studio/.venv/bin/python -m scripts.check_studio_http
web/studio/.venv/bin/python -m scripts.check_studio_browser
```

## Hạn chế và việc chưa làm

Một thay đổi cùng chiều với dự báo chưa chứng minh cơ chế GPT mô tả là đúng. Phần kiểm tra tự động chấm chỉ số khai báo và cho xem cả hai loại lỗi. Dữ liệu dùng lại phục vụ kiểm tra trong quá trình phát triển. Thí nghiệm ngưỡng chỉ đánh giá bước cuối với cấu hình cố định. Các phiên tương lai có thể dùng thêm token trong trần hoặc vẫn bị cắt.

## Bước tiếp theo

Nếu đánh giá tiếp, giữ nguyên cách tạo phương án, cách chọn ngưỡng và giới hạn API. So sánh có và ẩn phản hồi trên các bộ dữ liệu mới, báo cáo đồng thời Macro-F1, báo nhầm và bỏ sót.
