# 094 · ML Studio mặc định kiểm chứng từng lượt

Ngày 15/12/2026 · Tiếp nối [đối chứng 093](093-studio-three-datasets.md) · Đã triển khai và kiểm tra trên máy cục bộ.

## Kết quả chính

**Phiên mới dùng Agent kiểm chứng từng lượt.** Từ lượt 9, GPT xem kết quả vừa đo trước khi chọn một thay đổi tiếp theo. Muốn chạy lại quy trình cũ, chọn **Theo nhóm · Bản 079**. Giữ nguyên GPT‑5.4 nano, tám cấu hình đầu, tối đa 24 lượt và [sáu trần API](../configs/grounded_cost_policy_v4.json).

Quyết định này thay cho đề xuất tạm giữ 079 cuối báo cáo 093. Trên ba bộ bổ sung, bản mới thắng hai, hòa một, cả ba đều trong trần. Người dùng có thể theo dõi Agent đổi hướng ngay sau từng kết quả. Đây là hai căn cứ để chọn mặc định cho sản phẩm.

| Bộ dữ liệu | Macro-F1 test 079 | Macro-F1 test từng lượt | Chi phí tính vào ngân sách của bản mới / trần (USD) |
|---|---:|---:|---:|
| Pumpkin Seeds | 0,89175 | 0,89175 | 0,01151710 / 0,036 |
| PC4 | 0,80416 | 0,81557 | 0,01293590 / 0,066 |
| Taiwanese Bankruptcy | 0,75690 | 0,77465 | 0,01277340 / 0,066 |
| **Trung bình** | **0,81760** | **0,82732** | |

Số liệu lấy từ [các phiên thật đã chạy](evidence/093-three-datasets.json). Không gộp [Phoneme](092-studio-hypotheses.md) vào trung bình vì bộ này đã dùng khi xây dựng cách làm. Trên ba bộ, chi phí theo usage của bản mới là 0,03722640 USD, gấp 6,33 lần 079. **Đợt sửa web không gọi thêm API.**

## Công việc và quyết định

- Web và API cùng chọn `hypothesis-v1` nếu người dùng không chỉ định cách lập kế hoạch. Studio lưu cách đã chọn vào yêu cầu, lịch sử và gói mô hình. Bản 079 dùng tối đa ba lần gọi GPT, bản mới tối đa 16. Không tự chuyển cách chạy khi hết ngân sách hoặc gặp lỗi.
- Dùng dữ liệu đã lưu để chỉ ra lượt gốc, tham số thay đổi, số đo trước và sau, cùng quyết định tiếp theo. Tách điểm đo khi giữ ngưỡng khỏi điểm xếp hạng sau khi chọn ngưỡng. Có cảnh báo cho một số mô tả ngược chiều. Người dùng vẫn xem được nguyên văn đề xuất.
- Nếu dừng theo trần, Studio cho tải mô hình đã chốt sau khi kiểm tra kết quả test của gói xuất khớp với phiên. Giao diện ghi rõ số lượt và lý do dừng. Phiên lỗi kết nối chỉ có bản ghi JSON.

## Đầu ra

[Mở Studio](http://127.0.0.1:8765/#new) · [Phiên mẫu mới](http://127.0.0.1:8765/#demo-steps/18) · [Mẫu 079](http://127.0.0.1:8765/#demo) · [Kịch bản thuyết trình](../docs/defense/bao-ve/DEMO.md) · [Hướng dẫn cài đặt](../docs/RELEASE.md)

**Minh họa trên Taiwanese Bankruptcy.** [Lượt 17](http://127.0.0.1:8765/#demo-steps/17) giảm số lá tối đa từ 31 xuống 7, Macro-F1 CV giảm 0,07953. [Lượt 18](http://127.0.0.1:8765/#demo-steps/18) quay lại cùng mốc lượt 9 và thử 63 lá. Ở ngưỡng 0,03, Macro-F1 tăng 0,00202, Precision tăng 0,00678 và Recall giảm 0,00189. Dự báo Macro-F1 tăng là đúng, còn giả thuyết giảm bỏ sót chưa được số đo ủng hộ.

[Lượt 19](http://127.0.0.1:8765/#demo-steps/19) lấy lượt 18 làm gốc và tăng số vòng học từ 100 lên 200. GPT mô tả là giảm. Studio hiện đúng thay đổi và cảnh báo về câu giải thích. Điểm tăng thêm 0,00206 trên CV, đưa lượt 19 thành cấu hình được chọn.

[Mã máy chủ](../scripts/studio_web.py) · [Hiển thị từng lượt](../web/studio/hypothesis.js) · [Xuất mô hình](../scripts/studio_export.py) · [Dữ liệu mẫu đã đóng gói](../web/studio/demo-steps.json)

## Kiểm tra và bằng chứng

| Kiểm tra | Kết quả |
|---|---|
| Giao thức 093 và sáu phiên GPT trên máy | Mã băm thuật toán, cấu hình, tập dữ liệu và các phần chia khớp. Cả sáu phiên khớp điểm test và chuỗi 24 lượt. Đã mở lại cả sáu trên máy chủ vừa khởi động. |
| [Kiểm thử Studio](../tests/test_studio_hypothesis.py) | 28 kiểm thử đạt. Đối chiếu 24 lượt và 16 đề xuất của mẫu mới với báo cáo 093, kiểm tra cảnh báo và việc giữ nguyên bản ghi gốc. |
| [HTTP](../scripts/check_studio_http.py) | 8/8 phiên đạt. Mỗi cách chạy được thử với mục tiêu đạt sớm, lỗi kết nối, dừng theo ngân sách và đủ 24 lượt. Tên cách chạy không hợp lệ bị từ chối. |
| [Chromium](../scripts/check_studio_browser.py) | Kiểm tra màn hình 1.280 và 375 px, đổi chế độ, xem lịch sử, xuất ZIP và xem lại hai mẫu. Không có lỗi JavaScript. Mở thêm cả 24 điểm của mẫu mới ở 375 px, không tràn ngang. |

Các ca HTTP và trình duyệt tạo phiên tạm dùng phản hồi GPT mô phỏng, mô hình ML chạy trên CPU. Lần này chỉ đối chiếu các kết quả nghiên cứu đã lưu. Các lệnh kiểm tra dùng môi trường Studio, lệnh cuối cần Playwright và Chromium.

```sh
web/studio/.venv/bin/python -m unittest discover -s tests -p 'test_studio*.py' -q
web/studio/.venv/bin/python -m scripts.check_studio_http
web/studio/.venv/bin/python -m scripts.check_studio_browser
```

## Hạn chế và việc chưa làm

- Mỗi bộ chỉ dùng seed 42 và tối đa hóa Macro-F1. Trên PC4 số ca bỏ sót tăng từ 7 lên 8, trên Taiwanese Bankruptcy từ 13 lên 16. [Khoảng 95% của chênh lệch](evidence/093-paired-test.json) trên cả hai bộ đều chứa 0.
- Khi giữ ngưỡng gốc, 8/48 dự báo tăng là đúng. Bộ lọc văn bản chỉ phát hiện một số mâu thuẫn. Điểm cuối cao hơn chưa tách được đóng góp riêng của feedback, cách tạo cấu hình và cách chọn ngưỡng.
- Slide, video và báo cáo PDF đã soạn trước đợt này vẫn phản ánh bản cũ. Kịch bản demo đã ghi rõ cách phân biệt hai mốc.

## Bước tiếp theo

Nếu cần kết luận về tác dụng riêng của phản hồi, so hai nhánh cùng bộ sinh cấu hình, cách chọn ngưỡng, model và ngân sách trên nhiều seed. Chỉ thay đổi việc GPT được xem kết quả trước. Báo cáo cả số báo nhầm và bỏ sót bên cạnh Macro-F1.
