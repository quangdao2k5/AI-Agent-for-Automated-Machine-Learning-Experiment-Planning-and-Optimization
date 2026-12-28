# 108 — Kiểm tra chéo báo cáo tổng Project III

**Ngày** 28/12/2026

**Liên quan roadmap** Tuần 10, kiểm tra bản nộp Project III

**Trạng thái** Đã sửa nguồn LaTeX, biên dịch và kiểm tra hai bản PDF trong thư mục nộp và gói bảo vệ.

## Kết quả chính

Đã kiểm tra tám nhận xét về phương pháp với mã ứng dụng và kết quả lưu trước khi sửa. Điểm cần sửa rõ nhất là ví dụ minh họa cho lượt vươn lên dẫn đầu nhờ đổi ngưỡng. Dữ liệu của lượt 17 trên Taiwanese Bankruptcy và cả hai tỷ lệ trên Breast-w đều đúng. Bản mới giải thích các phép so sánh, giữ nguyên 11 bảng CSV và kết quả chính **0,82732**.

## Công việc và quyết định

Số bảng ở cột đầu thuộc [bản ngày 27/12](107-studio-release.md). Bản mới đánh số bảng 18 ngưỡng là Bảng 4 nên các bảng sau đó tăng một số.

| Góp ý | Kết luận sau khi kiểm tra | Cách xử lý trong báo cáo |
| --- | --- | --- |
| 1. Bảng 4 thiếu tham số | Tiêu đề dễ khiến người đọc hiểu đó là danh sách đầy đủ. [Cấu hình HGB](../configs/experiment_space.json) hỗ trợ cả số lá, số vòng, tốc độ học, L2 và trọng số lớp. | Đổi tiêu đề cột thành “Ví dụ về tham số” ở Bảng 5. Bảng 19 lưu các thay đổi thực tế. |
| 2. Lượt 17 và lời dẫn ở Mục 5.3 | Nhận xét đúng về ví dụ. Macro-F1 tăng từ 0,65521 đến 0,71607 sau đổi ngưỡng, vẫn dưới mốc 0,73474. [Nhật ký 48 đề xuất](../docs/report/tong-ket/minh-chung/de-xuat.csv) có năm lượt chỉ dẫn đầu sau đổi ngưỡng. | Mục 6.5 dùng PC4 lượt 14. Sau khi cân bằng trọng số lớp, điểm tại 0,03 giảm từ 0,76632 xuống 0,76594. Đổi ngưỡng sang 0,08 cho 0,77325 và dẫn đầu. Giữ lượt 17 để đối chiếu. |
| 3. Extra Trees trên Breast-w | Cùng hạt giống 42 và cùng cấu hình OpenML 10592483. Trung bình ba phần đầu khớp [đợt phân nhóm](../docs/report/tong-ket/minh-chung/phan-nhom.csv). Trung bình cả chín phần khớp [đợt sàng lọc](../docs/report/tong-ket/minh-chung/muc-tieu.csv). Cả điểm LR và điểm tham chiếu đều thay đổi. | Giải thích 22,9538% và 30,2457% ở hai phía mốc 24,87%. Bộ dữ liệu vẫn thuộc B. Chỉ mức tăng cần đạt đổi nhóm. |
| 4. Ngưỡng đồng hạng | [Python](../scripts/studio_engine.py) ưu tiên ngưỡng gần 0,50 trong từng cấu hình. Nếu các cấu hình đồng hạng thì [giữ cấu hình thử trước](../scripts/studio_hypothesis.py). Bước GPT chọn ngưỡng cuối trên [web](../scripts/studio_training.py) chỉ dành cho chế độ theo nhóm, giới hạn ở hạng tốt nhất. | Mục 3.4 tách hai chế độ. Mục 5.1 giữ đúng quy tắc của đối chứng 079 trong nghiên cứu, cho phép chênh tối đa 0,002 điểm. |
| 5. Điểm LR và ngân sách | Hàm `group_key` chỉ dùng điểm LR tại ngưỡng 0,50 để tính khoảng cải thiện khi có điểm đích. | Mục 3.3 và 6.1 giải thích vì sao ở chế độ tối đa hóa, trần chỉ phụ thuộc nhóm dữ liệu. |
| 6. Mini và nano | Nano dẫn đầu [sàng lọc](060-matched-llm-selection-v4.md). Mini hơn khoảng 0,000047 điểm trên [Raisin](061-llm-selection-holdout-raisin.md), được chọn theo tiêu chí đã khóa. Lỗi 404 xảy ra ở [đợt triển khai sau đó](085-feedback-and-stacking.md). | Tách ba quyết định theo thời gian. Mỗi mô hình dẫn đầu một lần chia trên Raisin. Số liệu chưa chứng minh một mô hình luôn tốt hơn. |
| 7. Hình 3 | Ảnh thuộc phiên nghiên cứu. Bản cũ đã nêu cách xử lý CSV mới trong đoạn ngay dưới ảnh ở trang 16. Trang 18 nhắc lại thời điểm chụp của cả ba ảnh. | Giữ nguyên minh chứng lịch sử. Ghi rõ tập kiểm tra riêng và quy trình CSV hiện tại ngay trong chú thích Hình 3. |
| 8. Hạt giống CV | Mục 2.3 cũ chỉ nêu rõ hạt giống của CSV mới. [Mã tách dữ liệu](../src/data_manager.py) và [quy trình nghiên cứu](../scripts/studio_hypothesis_study.py) dùng 42 để tách tập kiểm tra, rồi 42, 731 và 991 để chia CV trên tập phát triển. | Bổ sung ở Mục 2.3 và đối chiếu mã băm các phần chia của cả ba bộ. |

Các chỉnh sửa về cách đọc và trình bày gồm những điểm sau.

- Viết lại câu ở tóm tắt để phân biệt một lần tách tập kiểm tra với ba lần CV. Viết trọn câu dẫn trước công thức và lệnh. Dùng $z$ cho đầu ra từng mẫu, $M$ cho chỉ số dự báo, $S$ cho thang điểm, $n$ cho thứ tự yêu cầu API và $k$ cho số láng giềng.
- Dùng “tác tử” cho thành phần quyết định, “GPT” khi nói về mô hình ngôn ngữ. Giữ tên riêng và mã phiên bản để đối chiếu. Viết thống nhất tên chỉ số và họ mô hình. Dùng chữ đứng cho TP, TN, FP, FN và bổ sung các chữ viết tắt còn thiếu.
- Bổ sung tham chiếu tự động cho 19 bảng và 6 hình. Đưa giới hạn thí nghiệm về Mục 5.5. Cân lại các trang theo nội dung, giữ sơ đồ, bảng và lời giải thích cạnh nhau. Phần tra cứu trang 21 cung cấp tên tệp và phiên bản Git cho bản in. Phụ lục B.3 dẫn thẳng tới thư mục số liệu.
- Dẫn công trình của [Bergstra và cộng sự, Mục 4](https://proceedings.neurips.cc/paper_files/paper/2011/file/86e8f7ab32cfd12577bc2619bc635690-Paper.pdf) ngay tại câu mô tả TPE. Kiểm tra thông tin năm và nguồn của [Taiwanese Bankruptcy](https://archive.ics.uci.edu/dataset/572/taiwanese+bankruptcy+prediction), [PC4](https://www.openml.org/api/v1/json/data/1049), [Sonar](https://archive.ics.uci.edu/dataset/151/connectionist) và [Iranian Churn](https://archive.ics.uci.edu/dataset/563/iranian+churn+dataset).

## Đầu ra

[PDF nộp](../output/pdf/Project3_DKTQuang_20235202_DoiChung.pdf) · [Gói LaTeX](../output/pdf/Project3_DKTQuang_20235202_DoiChung_LaTeX.zip) · [Nguồn trong dự án](../docs/report/tong-ket/) · [Gói bảo vệ](../output/ML-Studio-Bao-ve-18-slide.zip) · [Bằng chứng và mã băm](evidence/108-report-review.json)

## Kiểm tra và bằng chứng

1. Dựng lại các phần chia từ nguồn dữ liệu trên máy bằng `scripts.studio_hypothesis_study.dataset`. Đối chiếu từng chỉ số dòng với ba lần chia của `StratifiedGroupKFold` và đối chiếu mã băm với [giao thức 093](evidence/093-three-datasets.json). Thử các trường hợp đồng điểm và thay đổi điểm LR ở hai chế độ ngân sách.
2. Đối chiếu từng đề xuất với điểm của cấu hình gốc và điểm dẫn đầu trước lượt đó. Trong 12 lượt dẫn đầu mới, năm lượt chỉ dẫn đầu sau đổi ngưỡng gồm PC4 lượt 11, 14, 18 và Pumpkin Seeds lượt 12, 13.
3. Biên dịch trực tiếp và biên dịch lại từ 24 tệp giải nén bằng Tectonic. Chạy `python3 minh-chung/kiem-tra.py`. Văn bản hai bản trùng nhau trên cả 27 trang. Không có cảnh báo biên dịch. Đã kiểm tra mục lục, số trang, 112 liên kết nội bộ, các số liệu trong bảng và hình ảnh kết xuất từng trang.
4. Kiểm tra 14 tệp trong gói bảo vệ. Hai tệp báo cáo khớp bản nộp riêng, 12 tệp còn lại giữ nguyên. Mã băm ngày 27/12 trong hồ sơ 107 áp dụng cho bản trước khi rà soát.

## Hạn chế và việc chưa làm

Đợt này kiểm tra báo cáo và dữ liệu đã lưu, không gọi GPT, không huấn luyện lại các mô hình hay chạy thêm benchmark. Chưa thử in trên giấy hoặc biên dịch bằng Overleaf.

## Bước tiếp theo

Dùng bản ngày 28/12 trong thư mục `output/pdf` khi nộp. Mã ứng dụng vẫn là phiên bản `d19febd7`.
