# 090 · Báo cáo học phần Project III bằng LaTeX

> Tài liệu lịch sử. [Bộ bảo vệ hiện hành gồm 18 slide và báo cáo cuối kỳ](102-targets-and-five-methods.md).

Ngày 14/12/2026 · Hoàn tất bản PDF và gói nguồn cho buổi báo cáo cuối.

## Kết quả chính

Bản PDF để nộp có 31 trang A4, 16 bảng, 8 hình và 13 tài liệu tham khảo. Bìa ghi Đào Kiều Thịnh Quang, MSSV 20235202, giảng viên hướng dẫn TS. Ngô Văn Linh, lớp 767773.

## Công việc và quyết định

- Tham khảo bìa và cách trình bày của Project I và II. Sử dụng logo từ bìa Project I và ba ảnh giao diện của [bài trình bày Project III](https://github.com/quangdao2k5/AI-Agent-for-Automated-Machine-Learning-Experiment-Planning-and-Optimization/blob/d63266630c015e35daa2da7363944365441153e3/docs/defense/ML-Studio.pptx). Sơ đồ và đồ thị được vẽ bằng TikZ.
- Trình bày cách lập kế hoạch, kiểm tra dự báo, hiệu chỉnh sáu trần, lựa chọn LLM và đối chứng năm phương pháp. Tách [thuật toán 079](079-five-methods-studio-holdout.md) đang dùng với GPT-5.4 nano khỏi [thử nghiệm kết hợp 085](085-feedback-and-stacking.md). Mức tăng so với 079 chỉ là 0,00057, chưa đạt tiêu chí thay thế.
- Bổ sung kết quả [chấm phản hồi](086-review-studio-079.md), ví dụ Page Blocks, [phiên Breast Cancer](087-studio-release.md), cách tải mô hình và phụ lục 24 lượt.

## Đầu ra

Gói mã nguồn LaTeX gồm 8 tệp TeX, 4 ảnh và hướng dẫn biên dịch. Tệp chính là main.tex. Chọn XeLaTeX khi biên dịch trên Overleaf hoặc tại máy cá nhân.

## Kiểm tra và bằng chứng

- Giải nén ZIP vào thư mục trống, chạy XeLaTeX ba lượt. Bản PDF giao được tạo từ lần kiểm tra này. Nhật ký cuối không có cảnh báo, liên kết chưa xác định, dòng tràn hoặc thiếu ký tự.
- Kết xuất cả 31 trang để kiểm tra bố cục. Kiểm tra thông tin bìa, số trang và 79 liên kết nội bộ. 31 đích đến là tệp Git đã được đối chiếu với phiên bản d6326663.
- Đối chiếu điểm của các phương pháp với [bảng 079](../artifacts/studio_five_methods/analysis.json), tính lại điểm trung bình từ [36 ca đợt 085](../artifacts/feedback_stack_validation/results.json) và kiểm tra bốn chỉ số của từng lượt với [nhật ký demo](../artifacts/studio_release/demo.json).

## Giới hạn và bước tiếp theo

Báo cáo tổng hợp các phép đo đã lưu. Việc biên soạn không gọi API thực nghiệm, không thay đổi thuật toán hay slide. Gói nguồn chứa hình và bảng phục vụ biên dịch. Muốn chạy lại ứng dụng cần [mã nguồn và môi trường Studio](../docs/RELEASE.md). Việc nộp bài do sinh viên thực hiện.
