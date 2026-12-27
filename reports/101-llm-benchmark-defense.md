# 101 — Cách chấm và kết quả chọn mô hình lập kế hoạch

> Tài liệu lịch sử. [Bộ bảo vệ hiện hành gồm 18 slide và báo cáo cuối kỳ](102-targets-and-five-methods.md).

**Ngày** 17/12/2026  
**Liên quan roadmap** Bảo vệ Project III  
**Trạng thái** Đã đồng bộ slide 10–11, lời trình bày và mục 4.4 của báo cáo cuối kỳ.

## Kết quả chính

GPT-5.4 nano dẫn đầu với 74,33/100 điểm trên bộ dữ liệu dùng để sàng lọc. GPT-5 mini đạt nhiều hơn một yêu cầu, nhưng GPT-5.4 nano có tỷ lệ thực thi cao hơn và cải thiện Macro-F1 nhiều hơn khi tối đa hóa. Hai lợi thế này giúp nano dẫn 0,60 điểm.

| Mô hình | Đạt ngưỡng | Lượt ML từ đề xuất / lần gọi | T /50 | G /30 | V /20 | Tổng /100 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GPT-5.4 nano | 33/39 | 518/533 | 43,06 | 11,83 | 19,44 | 74,33 |
| GPT-5 mini | 34/39 | 376/425 | 44,44 | 11,59 | 17,69 | 73,73 |
| GPT-4.1 mini | 32/39 | 421/484 | 43,75 | 11,38 | 17,40 | 72,53 |

[Kiểm chứng trên Raisin](061-llm-selection-holdout-raisin.md) cho thấy mỗi mô hình đầu bảng thắng một lần chia. Dự án chọn GPT-5 mini ban đầu vì Macro-F1 kiểm tra trung bình là 0,860781 so với 0,860734 của GPT-5.4 nano. Khi API của dự án trả lỗi 404 với GPT-5 mini, [Studio chuyển sang nano](085-feedback-and-stacking.md) và giữ sáu trần.

## Công việc và quyết định

- Slide 10 trình bày công thức S = 50T + 30G + 20V. Mỗi mô hình có 24 phiên trên 8 bộ dữ liệu với 3 lần chia. Mỗi phiên có thể dùng để đánh giá nhiều yêu cầu đến điểm dừng riêng. Chi phí giới hạn từng yêu cầu và không đóng góp vào điểm.
- T là tỷ lệ đạt ngưỡng tính đều theo bốn nhóm sau khi lấy trung bình theo lần chia và bộ dữ liệu. Với nano, trung bình các tỷ lệ 100%, 77,78%, 100% và 66,67% cho 43,06/50 điểm. G đo phần khoảng cách từ điểm khởi tạo tới 1 đã thu hẹp, tính đều hai nhóm A và B. V đo tỷ lệ lần gọi dẫn đến huấn luyện, mỗi lần gọi chỉ tính một lần. Tổng điểm dùng giá trị trước khi làm tròn.
- Slide 11 đặt kết quả ba mô hình cạnh nhau và giải thích lựa chọn thực tế. Lời thuyết trình và mục 4.4 dùng cùng số liệu. Giữ [bản 14 slide](100-presentation-and-live-demo.md) để đối chiếu và tiếp tục tách phần demo khỏi slide.

## Đầu ra

- PowerPoint 15 slide · PDF slide · Lời trình bày · [Demo riêng](../docs/defense/bao-ve/Kich-ban-demo.pdf)
- Báo cáo cuối kỳ, mục 4.4 · Nguồn XeLaTeX · Trọn bộ bảo vệ

## Kiểm tra và bằng chứng

Đọc lại [189 kết quả theo yêu cầu](../artifacts/model_selection_v4/analysis.json) và tính độc lập T, G, V từ 39 mục tiêu và 24 yêu cầu tối đa hóa cho mỗi mô hình. Với V, lấy phần dài nhất được tính trong mỗi phiên để tránh cộng lặp lần gọi giữa các yêu cầu. Điểm từng phần và tổng của ba mô hình khớp với [bảng gốc](../docs/LLM_SELECTION_BENCHMARK.md) và [báo cáo 060](060-matched-llm-selection-v4.md).

Kiểm tra bảng PowerPoint và hai PDF với số liệu gốc. Tệp có 15 slide và 15 trang ghi chú. Hai bảng mới chỉnh sửa được. Các slide còn lại giữ nguyên nội dung, chỉ cập nhật số trang. Biên dịch XeLaTeX ba lần, báo cáo giữ 24 trang và chỉ thay nội dung trang 15 theo trình đọc PDF. Kiểm tra hai tài liệu hướng dẫn, mỗi tài liệu hai trang, sáu địa chỉ trong kịch bản demo và tính toàn vẹn của hai gói ZIP.

## Hạn chế và việc chưa làm

Dùng lại số đo đã lưu, không gọi API hoặc chạy benchmark mới. Tám bộ sàng lọc cũng được dùng để hiệu chỉnh trần. Một bộ Raisin với hai lần chia chưa cho phép kết luận mô hình nào sẽ tốt hơn trên mọi dữ liệu mới.

## Bước tiếp theo

Khi trình bày, dùng slide 10 để giải thích vì sao 33/39 và 43,06/50 khác nhau, rồi dùng slide 11 để phân biệt điểm chọn mô hình lập kế hoạch với Macro-F1 kiểm tra trên Raisin.
