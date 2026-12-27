# 098 — Bảo vệ Project III về lập kế hoạch và tối ưu thí nghiệm học máy

> Tài liệu lịch sử. [Bộ bảo vệ hiện hành gồm 18 slide và báo cáo cuối kỳ](102-targets-and-five-methods.md).

Ngày 16/12/2026 · Roadmap chuẩn bị bảo vệ Project III · Hoàn thành bộ tài liệu để duyệt

## Kết quả chính

Bản trình chiếu gồm 25 slide chính và hai phụ lục. Bài trình bày bắt đầu từ câu hỏi người làm học máy gặp sau một vài thí nghiệm. Với số lượt còn lại, nên tinh chỉnh mô hình đang dẫn đầu hay thử một hướng khác? Đến slide 21, người nghe đã biết Agent được xem thông tin gì, ai quyết định bước tiếp theo và cách kiểm tra quyết định đó trên web.

## Công việc và quyết định

[Bản 097](097-defense-alignment.md) dành phần lớn thời lượng cho phiên mẫu. Bản này đưa thiết kế nghiên cứu và quá trình cải tiến vào phần chính, giữ phiên dự báo phá sản để minh họa sau khi đã trình bày phương pháp.

| Slide | Câu hỏi cần trả lời | Nội dung trình bày |
|---|---|---|
| 1–4 | Dự án giải quyết bài toán gì? | Mục tiêu người dùng, phạm vi phân loại hai lớp, đầu ra và câu hỏi nghiên cứu. |
| 5–8 | Hệ thống chọn và đánh giá mô hình thế nào? | Giữ riêng tập kiểm tra, kiểm định chéo, tám họ mô hình, giới hạn 24 lượt tính cả lượt khởi tạo và phân công giữa GPT với Python. |
| 9–11 | Đặt ngân sách và chọn LLM dựa trên cơ sở nào? | Hai nhóm dữ liệu, ba loại mục tiêu, sáu trần API, thang điểm 50/30/20 và lý do chuyển sang GPT-5.4 nano. |
| 12–16 | Phản hồi giúp được gì trong đợt 079? | So sánh năm phương pháp trên 45 phiên, phân tích lần bỏ lỡ Random Forest, các hướng cải tiến và đánh giá cách Agent dùng phản hồi. |
| 17–20 | Vì sao chuyển sang quyết định sau từng lượt? | Từ lượt 9, Python lọc tối đa bốn họ còn phương án hợp lệ. GPT chọn thay đổi và dự báo tác động. Đối chiếu kết quả v1 với 079 và thử nghiệm buộc đổi họ ở v2. |
| 21–25 | Người dùng kiểm tra quyết định ra sao? | Dùng các lượt 17–19 để chỉ ra cách sửa giả thuyết, so sánh số báo nhầm và bỏ sót, kết luận và hướng đánh giá tiếp. |
| 26–27 | Khi được hỏi sâu hơn | Đối chiếu cùng ngưỡng 0,03 và kết quả thử nghiệm kết hợp mô hình. |

## Đầu ra

- Tải bộ tài liệu bảo vệ gồm PowerPoint có ghi chú, slide PDF, kịch bản có phương án 7 phút, báo cáo 32 trang và nguồn LaTeX.
- Giữ nguyên báo cáo cuối kỳ và lưu kịch bản của bản 097 để tra cứu.

## Kiểm tra và bằng chứng

- Đối chiếu sáu trần với [058](058-six-group-cap-validation-results.md), điểm LLM với [060](060-matched-llm-selection-v4.md) và vòng xác nhận [061](061-llm-selection-holdout-raisin.md). Các bảng tách riêng [đợt 079](079-five-methods-studio-holdout.md), [thử nghiệm 085](085-feedback-and-stacking.md) và [đánh giá giải thích 086](086-review-studio-079.md).
- Kiểm tra bảng ba bộ với [số liệu gốc 093](evidence/093-three-datasets.json). Macro-F1 kiểm tra trung bình của v1 là 0,82732, của 079 là 0,81760. [Thử nghiệm 095](095-studio-adaptive-feedback.md) cho v2 đạt 0,81560. Đối chiếu các lượt demo với [bản ghi của web](../web/studio/demo-steps.json) và [phân tích số lỗi 096](096-studio-cutoff-and-error-checks.md).
- Kiểm tra cấu trúc PowerPoint và ghi chú trên 27 slide, xuất PDF bằng LibreOffice, xem lại bố cục từng trang và kiểm tra tính toàn vẹn của gói ZIP. Bảng số báo nhầm và bỏ sót trong biểu đồ ở slide 24 có thể chỉnh sửa trong PowerPoint.

## Hạn chế và việc chưa làm

Đợt này dùng số liệu đã lưu, không chạy lại thí nghiệm hay gọi API. So sánh v1 trên ba bộ chỉ dùng một seed mỗi bộ và thay đổi cả cách lập kế hoạch. Chưa thể tách riêng tác dụng của phản hồi. Bản trình chiếu chưa được thử trực tiếp trong PowerPoint trên máy chiếu của phòng bảo vệ.

## Bước tiếp theo

Tập trình bày theo thời lượng được giao. Nếu máy chủ cục bộ chưa chạy, dùng ảnh ở slide 22–23 và bảng ở slide 26 để minh họa quyết định của Agent.
