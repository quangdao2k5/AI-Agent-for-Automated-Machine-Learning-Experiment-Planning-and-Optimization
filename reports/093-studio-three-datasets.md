# 093 · Agent quyết định từng lượt có tốt hơn bản 079?

Ngày 15/12/2026 · Tiếp nối [thử nghiệm Phoneme](092-studio-hypotheses.md) · Ba bộ dữ liệu bổ sung, một seed mỗi bộ.

## Kết quả chính

**Có, nếu xét Macro-F1 test trong đợt này.** Agent mới thắng 079 trên hai bộ, hòa một bộ. Kết quả so với luật chọn thay đổi đầu tiên cũng là hai thắng, một hòa. Mỗi bộ có trọng số bằng nhau. Phoneme được tách khỏi bảng vì đã dùng để xem xét cách làm mới.

| Bộ dữ liệu | 079 | Agent từng lượt | Luật chọn thay đổi đầu tiên | Chênh so với 079 |
|---|---:|---:|---:|---:|
| Pumpkin Seeds | 0,89175 | 0,89175 | 0,89175 | 0 |
| PC4 | 0,80416 | **0,81557** | 0,80297 | +0,01141 |
| Taiwanese Bankruptcy | 0,75690 | **0,77465** | 0,76053 | +0,01775 |
| **Trung bình** | **0,81760** | **0,82732** | **0,81842** | **+0,00972** |

Taiwanese Bankruptcy từng được dùng một phần để nghiên cứu ngưỡng ở [báo cáo 069](069-feedback-threshold-confirmation.md). Nếu chỉ xét Pumpkin Seeds và PC4, Agent mới đạt **0,85366**, 079 đạt **0,84795**, chênh lệch tính từ điểm chưa làm tròn là **+0,00570**.

**Đánh đổi ở hai bộ tăng điểm.** Trên PC4, bản mới báo nhầm 18 thay vì 22 mô-đun, nhưng bỏ sót 8 thay vì 7 mô-đun có lỗi. Trên Taiwanese Bankruptcy, số báo nhầm giảm từ 41 xuống 27, số bỏ sót tăng từ 13 lên 16. Nếu mục tiêu là giảm bỏ sót, kết quả này chưa ủng hộ đổi sang bản mới.

## Công việc và quyết định

Khóa trước ba bộ, nhãn dương, mẫu, cách chia, phiên bản thuật toán và tiêu chí chính. Dùng toàn bộ dữ liệu, cùng seed 42 và cùng tám cấu hình đầu. Mỗi phiên chạy đủ 24 lượt. Tập phát triển dùng ba lần kiểm định chéo, mỗi lần ba phần. Chỉ đánh giá test sau khi khóa cấu hình và ngưỡng.

- **079** gọi GPT sau lượt 8, lượt 16 và khi chọn ngưỡng cuối. Python xếp lịch thử theo nhóm.
- **Agent từng lượt** nhận kết quả mới nhất, chọn thay đổi một tham số và dự báo trước khi chạy, tối đa 16 lần gọi GPT. Python chọn ngưỡng theo CV.
- **Theo luật** dùng cùng cách tạo danh sách và chọn ngưỡng như Agent mới. Python ưu tiên họ có điểm CV tốt nhất còn lựa chọn và lấy thay đổi hợp lệ đầu tiên. Luật vẫn dùng CV. Hai nhánh có thể nhận danh sách khác nhau sau khi lịch sử rẽ hướng.

## Đầu ra

Mỗi liên kết dưới đây mở một lượt trong phiên đã lưu trên máy chạy ML Studio. Số trong bảng là lượt đầu tiên tìm được cấu hình được chọn cuối phiên.

| Bộ dữ liệu | 079 | Agent từng lượt | Luật | Chi phí 079 / mới (USD) | Trần mỗi phiên (USD) |
|---|---:|---:|---:|---:|---:|
| Pumpkin Seeds | [17](http://127.0.0.1:8765/#run/9eadbd6f12b4479ba3cf21757ac504b8/17) | [18](http://127.0.0.1:8765/#run/e5374d71bcdf4c45a5f2b6e5e9e7e8a2/18) | 11 | 0,00192760 / 0,01151710 | 0,036 |
| PC4 | [19](http://127.0.0.1:8765/#run/4349fe6cd4c642e088bf9b6c00050b9d/19) | [22](http://127.0.0.1:8765/#run/c9dcd16b03c64c9397c0bd77285c79ee/22) | 9 | 0,00198230 / 0,01293590 | 0,066 |
| Taiwanese Bankruptcy | [21](http://127.0.0.1:8765/#run/69c032b325564e6b8cfc5e24b0a215ad/21) | [19](http://127.0.0.1:8765/#run/b654900df8a94378889a3dc0765c7e08/19) | 22 | 0,00196965 / 0,01277340 | 0,066 |

Tổng 57 lần gọi GPT‑5.4 nano, **0,04310595 USD** theo usage, bằng chi phí tính vào ngân sách. Trong đó 079 dùng 0,00587955 USD và Agent mới dùng 0,03722640 USD, gấp 6,33 lần. Nhánh luật không gọi API. Chưa quy đổi CPU ra tiền.

## Kiểm tra và bằng chứng

**Phản hồi có làm thay đổi lựa chọn?** Ví dụ trên Taiwanese Bankruptcy, ở [lượt 17](http://127.0.0.1:8765/#run/b654900df8a94378889a3dc0765c7e08/17), GPT giảm số lá tối đa của mỗi cây từ 31 xuống 7, làm Macro-F1 CV giảm 0,07953. Ở [lượt 18](http://127.0.0.1:8765/#run/b654900df8a94378889a3dc0765c7e08/18), GPT viện dẫn thất bại đó, quay về cùng cấu hình gốc lượt 9 và thử theo chiều ngược lại, từ 31 lên 63 lá. Giữ ngưỡng 0,03, điểm tăng 0,00202 so với gốc. Lượt 19 tăng số vòng học từ 100 lên 200 và tăng thêm 0,00206, tạo ra cấu hình thắng.

**Dự báo có đáng tin?** Ở cùng ngưỡng với cấu hình gốc, 8/48 thay đổi do GPT chọn làm Macro-F1 tăng, 3 hòa, 37 giảm. Luật có 3/48 thay đổi làm điểm tăng. Sau khi mỗi cấu hình được chọn ngưỡng riêng, Agent mới có 12 lần thay đổi cấu hình dẫn đầu, luật có 5. Trong 12 lần của Agent, 5 lần chỉ vượt lên sau khi đổi ngưỡng. Điểm cuối tốt hơn chưa chứng minh GPT giải thích đúng nguyên nhân.

- [Nguồn và cách chuẩn bị dữ liệu](../docs/DATASETS.md) · [Mã thực nghiệm](../scripts/studio_hypothesis_study.py) · [Kiểm tra ngoại tuyến](../scripts/audit_studio_hypothesis_study.py).
- [Kết quả chín phiên, đề xuất và chi phí](evidence/093-three-datasets.json) · [Đối chiếu 96 thay đổi, trước và sau chọn ngưỡng](evidence/093-moves.csv) · [Sai số theo mẫu test](evidence/093-paired-test.json).

Lần chạy đầu dùng lại kết quả CV khi hai nhánh gặp đúng cấu hình trên cùng dữ liệu và các phần chia. Sau đó đã huấn luyện lại riêng từng nhánh trên CPU, tắt cache và dùng các đề xuất GPT đã lưu. Cả 216 lượt, điểm test của chín phiên và mã băm 57 yêu cầu đều khớp. Đã kiểm tra sáu phiên GPT trên trình duyệt.

Có thể kiểm tra lại từ thư mục gốc bằng hai lệnh dưới đây. Dùng đúng ba tệp nguồn tại `results/studio/assessment093/sources/` theo tên và SHA-256 trong [mã chuẩn bị](../scripts/studio_hypothesis_study.py). Lệnh đầu phát lại các quyết định đã lưu, lệnh sau chỉ đánh giá các mô hình đã chốt. Cả hai đều không gọi GPT.

```sh
web/studio/.venv/bin/python -m scripts.audit_studio_hypothesis_study verify
web/studio/.venv/bin/python -m scripts.audit_studio_hypothesis_study paired
```

## Hạn chế và việc chưa làm

Mỗi bộ mới chỉ chạy trên một cách chia dữ liệu. Tập test PC4 có 36 mẫu dương, Taiwanese Bankruptcy có 44. Để xem kết quả nhạy thế nào với mẫu test, lấy mẫu lại 10.000 lần theo nhóm hàng trùng đặc trưng, so hai dự đoán trên cùng các nhóm và giữ nguyên mô hình. Khoảng 95% cho chênh lệch Macro-F1 so với 079 trên PC4 là [−0,05029, +0,07243], trên Taiwanese Bankruptcy là [−0,01685, +0,04948]. Cả hai đều chứa 0. Pumpkin Seeds cho dự đoán trùng nhau trên cả 500 mẫu. Phép kiểm tra này chưa đo biến động giữa các seed, các lần gọi GPT hoặc các bộ dữ liệu khác.

## Bước tiếp theo

Giữ 079 mặc định, tiếp tục đánh giá bản mới trên nhiều seed trước khi thay thế. Muốn đo riêng tác dụng của phản hồi, cần so hai nhánh GPT cùng cách sinh cấu hình và chọn ngưỡng, chỉ thay đổi phần kết quả trước mà GPT được xem.
