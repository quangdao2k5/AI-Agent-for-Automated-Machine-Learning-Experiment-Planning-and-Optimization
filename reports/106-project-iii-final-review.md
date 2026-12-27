# 106 — Rà soát báo cáo tổng Project III trước khi nộp

**Ngày** 27/12/2026  
**Liên quan roadmap** Tuần 10, tổng kết Project III  
**Trạng thái** Đã cập nhật LaTeX, biên dịch PDF và kiểm tra lại hai bản trong gói bảo vệ.

**Cập nhật sau rà soát** · [Đợt 107](107-studio-release.md) đã đưa mã lên GitHub và cập nhật liên kết trong báo cáo. Mã băm của bản nộp sau khi cập nhật nằm ở [hồ sơ 107](evidence/107-studio-release.json).

## Kết quả chính

[Bản nộp](../output/pdf/Project3_DKTQuang_20235202_DoiChung.pdf) có 27 trang, 18 bảng, 6 hình và 2 phụ lục. [Gói LaTeX](../output/pdf/Project3_DKTQuang_20235202_DoiChung_LaTeX.zip) gồm đủ ảnh, nguồn, 11 bảng CSV và chương trình Python kiểm tra các chỉ số. Đã biên dịch từ thư mục giải nén mới và đối chiếu toàn bộ 27 trang.

Giữ kết quả chính của [đợt 102](102-targets-and-five-methods.md). Macro-F1 trên tập kiểm tra của ML Studio đạt trung bình **0,82732**, hơn phương pháp theo luật **0,00891** điểm trước khi làm tròn. Kết luận giới hạn ở ba bộ và hạt giống 42. Trên PC4 và Taiwanese Bankruptcy, khoảng bootstrap ghép cặp 95% của chênh lệch so với luật chứa 0. Trên Pumpkin Seeds, dự đoán của hai phương pháp trùng nhau.

## Công việc và quyết định

- Nêu hai câu hỏi đánh giá. Phân biệt điểm cuối phiên với mức tăng của chỉ số tại ngưỡng gốc. Bổ sung cấu hình ban đầu của tám họ, 18 ngưỡng, quy tắc xếp hạng khi có điều kiện phụ và ví dụ GPT quay lại mốc trước.
- Tách ba cách tính điểm theo [hồ sơ phân nhóm](../configs/grounded_partition_v1.json), [hiệu chỉnh trần](058-six-group-cap-validation-results.md), [sàng lọc mô hình ngôn ngữ](060-matched-llm-selection-v4.md) và [bộ tính điểm của Studio](../scripts/studio_engine.py). Nêu rõ lý do cùng một bộ có nhiều tỷ lệ, nguồn 18 mục tiêu phân nhóm và 39 mục tiêu sàng lọc, ba trần từng phải điều chỉnh và phạm vi áp dụng của tiêu chí 80%.
- Phân biệt thí nghiệm có tập kiểm tra riêng với [quy trình nhận CSV](103-studio-full-data-training.md). Giải thích bước huấn luyện lại, thông số giữ cố định và thông số được học lại. Hai phiên Sonar và Churn chỉ minh họa kiểm thử sản phẩm và điều kiện phụ. Giữ các ảnh Taiwanese Bankruptcy dưới dạng minh họa phiên nghiên cứu đã lưu.
- Bổ sung chi phí so với Agent theo nhóm, [giới hạn thống kê](evidence/093-paired-test.json), [thử nghiệm đổi hướng](095-studio-adaptive-feedback.md), nguồn dữ liệu và tài liệu cho Random Search, TPE và Optuna. Nêu hướng phân loại đa lớp, hồi quy và đánh giá riêng vai trò của phản hồi.

## Đầu ra

- [Tệp chính](../docs/report/tong-ket/main.tex) · [Thiết kế](../docs/report/tong-ket/phuong-phap.tex) · [Thực nghiệm](../docs/report/tong-ket/thuc-nghiem.tex) · [Sản phẩm và kết luận](../docs/report/tong-ket/san-pham.tex) · [Tài liệu](../docs/report/tong-ket/tai-lieu.tex) · [Phụ lục](../docs/report/tong-ket/phu-luc.tex).
- [Bảng số liệu](../docs/report/tong-ket/minh-chung/) · [Mã kiểm tra số liệu](../docs/report/tong-ket/minh-chung/kiem-tra.py) · [Kết quả kiểm tra và mã băm hai tệp nộp](evidence/106-project-iii-review.json).
- [Gói bảo vệ](../output/ML-Studio-Bao-ve-18-slide.zip) giữ 14 mục. Chỉ thay PDF và ZIP nguồn ở thư mục 03. Nội dung 12 tệp còn lại trùng từng byte với gói cũ.

## Kiểm tra và bằng chứng

1. Chạy `web/studio/.venv/bin/python -m unittest discover -s tests -p 'test_studio*.py' -v` và `web/studio/.venv/bin/python -m scripts.check_studio_http`. Cả 44 kiểm thử và 8 ca HTTP đều đạt. Bộ HTTP dùng phản hồi mô phỏng. Kiểm tra hai gói xuất ngày 26/12 dùng [bằng chứng đã lưu](evidence/105-live-demo.json).
2. Chạy `web/studio/.venv/bin/python -m scripts.studio_cpu_comparison_102`. Đo lại sáu phiên Random Search và Optuna TPE, huấn luyện lại 15 mô hình cuối, kiểm tra Macro-F1 bằng scikit-learn. Kết quả khớp [bản ghi 102](evidence/102-five-methods.json).
3. Lệnh `scripts.audit_studio_hypothesis_study verify` dừng ở bước kiểm tra phiên bản với thông báo `Metadata changed`. Trong sáu tệp khóa tại đợt 093, mã băm của `studio_hypothesis.py` đã thay đổi. Toàn bộ trường giao thức ngoài mã băm và phần tổng hợp vẫn khớp. Giữ nguyên tệp nghiên cứu và phép kiểm tra lịch sử.
4. Chạy riêng phép đối chiếu số liệu bằng cách dựng lại dữ liệu và các phần chia, chặn gọi API, cấp lại từng quyết định đã lưu trong [chín phiên](evidence/093-three-datasets.json) và thực thi lại cả ba nhánh trên CPU. Cả 216 lượt, mã băm 57 yêu cầu gửi GPT, 48 kết quả kiểm chứng đề xuất và lựa chọn cuối đều khớp. Tính lại 10.000 mẫu bootstrap ghép cặp trên mỗi bộ cho hai đối chứng, khớp các khoảng đã lưu. [Kết quả từng nhánh](evidence/106-project-iii-review.json) ghi riêng phần mã đã đổi và phần kết quả trùng khớp.
5. Đối chiếu sáu trần với cấu hình. Tính lại hai trung vị nhóm, trung bình chín điểm CV cho từng mục tiêu trong [39 mục tiêu](evidence/102-targets.csv), số yêu cầu đạt, T, G, V và tổng điểm. Đối chiếu nhật ký 24 lượt với [phiên mẫu](../web/studio/demo-steps.json). Khi giữ ngưỡng gốc, Macro-F1 tăng 8 lần, hòa 3, giảm 37. Sau chọn ngưỡng, 12 lượt dẫn đầu mới, trong đó 5 lượt chỉ vượt mốc sau khi đổi ngưỡng.
6. Biên dịch bằng Tectonic sử dụng XeTeX. Kiểm tra toàn bộ trang đã kết xuất, 80 liên kết nội bộ, mục lục, danh mục, tham chiếu, chỉ số và lề trang. Không có cảnh báo LaTeX, tràn khung hay tham chiếu chưa giải quyết. Chạy `python3 minh-chung/kiem-tra.py` trong gói giải nén mới. Văn bản từng trang trùng với bản biên dịch trực tiếp từ dự án.

## Hạn chế và việc chưa làm

Không gọi mới GPT, không thay đổi kết quả ghi trước đây. Việc phát lại quyết định cũ kiểm tra cách thực thi và tính điểm. Một phiên mới có thể chọn chuỗi cấu hình khác. Phép bootstrap giữ nguyên lựa chọn và cách chia ban đầu. Chưa thể suy ra tác dụng nhân quả của phản hồi.

Mốc Git cục bộ `d6326663` ngày 12/12 chưa chứa chế độ kiểm chứng từng lượt. Gói LaTeX tự đủ để biên dịch và kiểm tra các bảng tổng hợp. Để chạy ứng dụng cần mã dự án hiện hành. Không đẩy mã hay nộp tài liệu ra ngoài.

## Bước tiếp theo

Dùng PDF trong thư mục `output/pdf` để nộp. Nếu cần nguồn báo cáo, dùng gói LaTeX cùng thư mục. Nếu cần bàn giao ứng dụng, dùng phiên bản có `scripts/studio_training.py` và `web/studio/demo-steps.json`.
