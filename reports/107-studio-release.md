# 107 — Bàn giao mã ML Studio và báo cáo Project III

**Ngày** 27/12/2026  
**Liên quan roadmap** Tuần 10, bàn giao Project III  
**Trạng thái** Đã xác nhận mã nguồn trên GitHub, kiểm thử từ bản sao sạch và biên dịch lại báo cáo.

## Kết quả chính

[Phiên bản `d19febd7`](https://github.com/quangdao2k5/AI-Agent-for-Automated-Machine-Learning-Experiment-Planning-and-Optimization/tree/d19febd749d0c5b8f604b39602e7a5325b8a1ac6) có chế độ kiểm chứng từng lượt và huấn luyện lại trên toàn bộ CSV. Cả 44 bài kiểm thử Studio và 8 tình huống HTTP đều đạt. Phụ lục B.1 của [báo cáo tổng](../output/pdf/Project3_DKTQuang_20235202_DoiChung.pdf) cho tải đúng mã nguồn đã kiểm thử.

## Công việc và quyết định

- Tách lần lưu mã ứng dụng khỏi lần lưu tài liệu để báo cáo có thể dẫn đến một phiên bản cố định. Giữ các nguồn lịch sử ngày 12/12 cho những nghiên cứu đã thực hiện với bản đó.
- Bổ sung liên kết ở phần tóm tắt, Phụ lục B.1 và hướng dẫn trong gói LaTeX. So với [đợt 106](106-project-iii-final-review.md), văn bản PDF chỉ thay đổi ở trang thứ 2 và 27 tính từ bìa.
- Giữ hai CSV demo Sonar và Churn. Loại trừ tệp chứa khóa, dữ liệu tải lên, lịch sử phiên cục bộ và môi trường ảo.

## Đầu ra

[Mã nguồn ZIP](https://github.com/quangdao2k5/AI-Agent-for-Automated-Machine-Learning-Experiment-Planning-and-Optimization/archive/d19febd749d0c5b8f604b39602e7a5325b8a1ac6.zip) · [Cài đặt và chạy](../docs/RELEASE.md) · [LaTeX và số liệu](../output/pdf/Project3_DKTQuang_20235202_DoiChung_LaTeX.zip) · [Bộ tài liệu bảo vệ](../output/ML-Studio-Bao-ve-18-slide.zip) · [Kết quả kiểm tra và mã băm](evidence/107-studio-release.json)

## Kiểm tra và bằng chứng

1. Dùng `git checkout-index` để sao chép các tệp chuẩn bị lưu sang thư mục mới. Đối chiếu đủ 48 tệp thay đổi. Cài môi trường Python 3.11.15 bằng `uv sync --project web/studio --frozen --offline` từ bộ nhớ đệm. Không dùng thư mục kết quả của máy phát triển.
2. Chạy `web/studio/.venv/bin/python -m unittest discover -s tests -p 'test_studio*.py' -q` và `web/studio/.venv/bin/python -m scripts.check_studio_http`. Với mỗi chế độ, đã kiểm tra dừng khi đạt mục tiêu, đề xuất lỗi, hết ngân sách và hoàn tất 24 lượt.
3. Sau lần đẩy mã, `git ls-remote origin refs/heads/main` khớp với `d19febd7`. Liên kết tải mã nguồn trong Phụ lục B.1 trả về HTTP 200 với kiểu `application/zip` khi truy cập không đăng nhập.
4. Giải nén 24 tệp LaTeX, chạy `python3 minh-chung/kiem-tra.py` và biên dịch bằng Tectonic. Văn bản 27 trang trùng với bản biên dịch từ thư mục dự án. Kiểm tra 80 liên kết nội bộ, 18 bảng, 6 hình và đối chiếu từng tệp trong gói bảo vệ với 14 bản gốc tương ứng.

## Hạn chế và việc chưa làm

Kiểm thử HTTP dùng phản hồi giả lập. Đợt này không gọi GPT hay chạy lại benchmark. Các kiểm tra thực nghiệm, kể cả khác biệt phiên bản của giao thức 093, được ghi trong [báo cáo 106](106-project-iii-final-review.md).

## Bước tiếp theo

Khi nộp báo cáo, dùng PDF tại `output/pdf`. Bản trong thư mục `03-Bao-cao-cuoi-ky` của gói bảo vệ có cùng mã băm.
