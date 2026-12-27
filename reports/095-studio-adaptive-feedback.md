# 095 — Đổi hướng sau ba lần thử không cải thiện có giúp Agent chọn mô hình tốt hơn?

**Ngày 16/12/2026** · Cải thiện Agent sau [lần cập nhật web 094](094-studio-default.md) · Đã chạy và kiểm tra lại ba phiên.

## Kết quả chính

**Giữ Agent kiểm chứng từng lượt (v1) làm mặc định.** Bản thử nghiệm v2 đạt Macro-F1 test trung bình 0,81560, thấp hơn v1 0,01172. V2 hòa trên Pumpkin Seeds và giảm điểm trên hai bộ còn lại. Bản 079 là lựa chọn chạy theo nhóm, được đưa vào bảng để tiện theo dõi.

| Bộ dữ liệu | 079 | v1 hiện dùng | v2 thử nghiệm | v2 trừ v1 | Chi phí v2 / trần phiên (USD) |
|---|---:|---:|---:|---:|---:|
| Pumpkin Seeds | 0,89175 | 0,89175 | 0,89175 | 0 | 0,01314335 / 0,036 |
| PC4 | 0,80416 | 0,81557 | 0,79453 | −0,02104 | 0,01444405 / 0,066 |
| Taiwanese Bankruptcy | 0,75690 | 0,77465 | 0,76053 | −0,01412 | 0,01361950 / 0,066 |
| **Trung bình ba bộ** | **0,81760** | **0,82732** | **0,81560** | **−0,01172** | **Tổng đã dùng 0,04120690** |

Mỗi bộ có trọng số bằng nhau. Hai cột đầu dùng lại [kết quả 093](093-studio-three-datasets.md). Chi phí theo usage và chi phí tính vào ngân sách của ba phiên v2 đều là 0,04120690 USD, gồm cả hai phản hồi bị cắt. CPU tính riêng.

## Công việc và quyết định

Ở v1, cộng số lượt dành cho họ mô hình được thử nhiều nhất trên từng bộ cho kết quả 45/48 lượt. Pumpkin Seeds dành 14 lượt cho SVC, PC4 và Taiwanese Bankruptcy lần lượt dành 16 và 15 lượt cho Histogram Gradient Boosting. Câu hỏi đặt ra là liệu Agent có bỏ lỡ lựa chọn tốt vì lặp lại một hướng quá lâu.

V2 thử đồng thời ba thay đổi do dự án đề xuất.

1. Sau ba lần liên tiếp thử cùng họ mà chưa thay được cấu hình dẫn đầu, tạm bỏ họ đó khỏi danh sách trong một lượt nếu còn lựa chọn khác.
2. Gửi lịch sử các thay đổi từ lượt 9. Tách mức tăng điểm ở ngưỡng gốc và mức tăng sau khi chọn lại ngưỡng. GPT chỉ rõ căn cứ là cấu hình dẫn đầu hay thay đổi vừa đo.
3. Trước khi chạy, GPT chọn loại lỗi dự kiến giảm, gồm báo nhầm (FP) hoặc bỏ sót (FN). Sau khi chạy, so sánh với cấu hình gốc trên cùng các phần chia CV và cùng ngưỡng. Chấm riêng việc giảm đúng loại lỗi và việc tăng Macro-F1.

Giữ GPT-5.4 nano, seed 42, cách chia dữ liệu, tám cấu hình đầu, tối đa 24 cấu hình và trần từng phiên. Trước khi chạy, đặt điều kiện áp dụng v2 gồm tăng điểm test trung bình, không giảm trên bộ nào, có ít nhất tám lượt tăng Macro-F1 ở ngưỡng gốc và mọi phiên trong trần. V2 chỉ đạt hai điều kiện cuối.

## Đầu ra

[Agent thử nghiệm](../scripts/studio_adaptive.py) · [Chương trình chạy và đối chiếu](../scripts/study_studio_adaptive.py) · [Giao thức, quyết định và chi phí từng lần gọi](evidence/095-adaptive.json) · [Đối chứng v1 và 079](evidence/093-three-datasets.json) · [Kiểm thử](../tests/test_studio_adaptive.py)

## Kiểm tra và bằng chứng

**Thử nhiều hướng hơn có giúp tìm được cấu hình dẫn đầu?** Họ được thử nhiều nhất trên mỗi bộ chiếm tổng cộng 31/48 lượt ở v2. Không lượt nào trong bảy lượt bắt buộc chuyển họ vượt cấu hình dẫn đầu ngay lúc đó. Tổng số lần thay ngôi sau tám lượt đầu giảm từ 12 xuống 8.

**Đoán đúng loại lỗi có đồng nghĩa với tăng điểm?** Trong 46 đề xuất hoàn chỉnh của GPT, 18 lượt giảm đúng loại lỗi, 11 lượt tăng Macro-F1 ở ngưỡng gốc và chỉ 6 lượt đạt cả hai. V1 có 8/48 lượt tăng Macro-F1 cùng ngưỡng. Số lượt tăng so với từng cấu hình gốc có thể cao hơn dù mô hình cuối cùng kém hơn.

**Điểm mất ở đâu?** Trên PC4, v2 giảm bỏ sót từ 8 xuống 7 mẫu test nhưng tăng báo nhầm từ 18 lên 24. Trên Taiwanese Bankruptcy, số bỏ sót giảm từ 16 xuống 14, số báo nhầm tăng từ 27 lên 37. Ở bộ thứ hai, v2 đã tìm được ngay lượt 10 cấu hình tương đương lượt 18 của v1. V1 sau đó tăng số vòng học từ 100 lên 200, các tham số còn lại giữ nguyên, giúp Macro-F1 CV tăng 0,00206. V2 thử bảy thay đổi khác từ mốc đó và bỏ qua phương án này. Đây là một khác biệt quan sát được giữa hai chuỗi quyết định.

**Hai lần gián đoạn.** Lượt 14 trên Pumpkin Seeds và lượt 11 trên PC4 dùng hết 600 token đầu ra. Khi tiếp tục, chương trình kiểm tra mã băm yêu cầu và các kết quả cũ, giữ nguyên chi phí cũ đúng một lần và dùng thay đổi hợp lệ đầu tiên cho hai lượt thiếu câu trả lời. Hai lượt do Python chọn vẫn tính vào kết quả phiên. Chỉ 46 lượt còn lại được tính khi chấm dự báo của GPT. Trong 23 yêu cầu còn lại của hai phiên này, giới hạn tăng lên 1.200 token và hai phản hồi dùng 672 và 832 token. Trần USD giữ nguyên.

Đã chạy lại bằng CPU với đề xuất lưu sẵn, đối chiếu được 48 yêu cầu, 72 cấu hình và kết quả cuối của cả ba bộ. Lệnh kiểm tra dùng dữ liệu nguồn đã lưu của đợt 093 và không gọi API.

```sh
web/studio/.venv/bin/python -m scripts.study_studio_adaptive verify
```

## Hạn chế và việc chưa làm

Ba bộ đã dùng trong quá trình phát triển, mỗi bộ chỉ có một seed. Hai phiên từng bị gián đoạn đã sinh điểm test tạm thời. Khi tiếp tục, chương trình chỉ dựng lại lịch sử CV và kế hoạch, không đưa điểm test vào yêu cầu GPT. Việc thay cùng lúc nhiều thành phần và hai lượt xử lý bằng luật khiến phép so sánh này chưa tách được tác động riêng của quy tắc chuyển họ.

## Bước tiếp theo

Giữ v1 trên web. [Báo cáo 096](096-studio-cutoff-and-error-checks.md) kiểm tra riêng cách chọn ngưỡng và đưa số lỗi thực đo lên giao diện. Nếu tiếp tục thử cách lập kế hoạch, nên giữ nguyên phần giải thích và chỉ thay một quy tắc chọn hành động trên dữ liệu độc lập.
