# 102 — Cách đặt ngưỡng cho benchmark và so sánh năm phương pháp

**Ngày** 17/12/2026  
**Liên quan roadmap** Đánh giá mô hình lập kế hoạch và kết quả ML Studio  
**Trạng thái** Đã đối chiếu 39 mục tiêu, chạy sáu phiên CPU và xác nhận kết quả của 15 phiên.

## Kết quả chính

ML Studio kiểm chứng từng lượt đạt Macro-F1 trung bình **0,82732** trên tập kiểm tra, cao hơn phương pháp theo luật **0,00891**. ML Studio dẫn đầu hai bộ. Random Search tốt nhất trên Pumpkin Seeds.

| Phương pháp | Pumpkin Seeds | PC4 | Taiwanese Bankruptcy | Trung bình |
| --- | ---: | ---: | ---: | ---: |
| ML Studio từng lượt | 0,89175 | **0,81557** | **0,77465** | **0,82732** |
| Theo luật | 0,89175 | 0,80297 | 0,76053 | 0,81842 |
| Agent theo nhóm (079) | 0,89175 | 0,80416 | 0,75690 | 0,81760 |
| Random Search | **0,89770** | 0,78898 | 0,74032 | 0,80900 |
| Optuna TPE | 0,89175 | 0,77014 | 0,75690 | 0,80626 |

Mỗi bộ có trọng số bằng nhau. Các chênh lệch tính trước khi làm tròn. So với luật, trên Taiwanese Bankruptcy, ML Studio giảm số báo nhầm từ 37 xuống 27 nhưng tăng số bỏ sót từ 14 lên 16.

## Công việc và quyết định

### Chấm 39 mục tiêu khi chọn mô hình ngôn ngữ

Ở mỗi bộ dữ liệu và mỗi seed, dự án chạy lại cấu hình tham chiếu công khai trên cùng cách chia CV với hồi quy logistic. Giữ các mức Macro-F1 trung bình khác nhau cao hơn điểm khởi tạo. Mỗi mục tiêu được chấm riêng. Điểm CV tốt nhất đạt hoặc vượt mục tiêu trước khi dừng theo trần thì tính là đạt. GPT không thấy điểm đích hoặc cấu hình tham chiếu trong benchmark. Khi sử dụng web, người dùng có thể nhập mục tiêu của mình.

Ví dụ trên Breast-w, seed 42, hồi quy logistic đạt 0,96145. Hai cấu hình tham chiếu cho hai mốc khác nhau trên cùng cách chia.

| Tham chiếu | Mục tiêu CV | Trần USD | Điểm tốt nhất trong trần với GPT-5.4 nano | Kết quả |
| --- | ---: | ---: | ---: | --- |
| KNN, 5 láng giềng | 0,96688 | 0,012 | 0,97179 | Đạt |
| Extra Trees | 0,97311 | 0,027 | 0,97266 | Chưa đạt |

Hai mốc 40,96% và 24,87% dùng để phân nhóm ngân sách. Dự án lấy trung vị của tỷ lệ cần tăng trên từng bộ dữ liệu hiệu chỉnh, rồi lấy trung vị của các kết quả trong mỗi nhóm. [Cách tính trên 4 bộ dữ liệu](../docs/GROUNDED_CASE_GROUPS.md) · [Số liệu đã chốt](../configs/grounded_partition_v1.json) Ngưỡng phân loại quyết định khi nào một mẫu được gán nhãn dương. [39 mục tiêu và kết quả từng LLM](evidence/102-targets.csv) · [Cách lấy cấu hình tham chiếu](../scripts/budget_repair_v4/study.py) · [Quy tắc dừng](../scripts/selection_v4/study.py) · [Bảng điểm T, G, V](101-llm-benchmark-defense.md)

### Đánh giá hệ thống sau khi chọn GPT-5.4 nano

Dùng lại [chín phiên trong đợt 093](093-studio-three-datasets.md). Chạy thêm Random Search và Optuna TPE trên cả ba bộ với seed 42. Cả năm phương pháp tối đa hóa Macro-F1 trên cùng dữ liệu, cách chia, ba lần CV ba phần, tám cấu hình đầu và tổng cộng 24 lượt. Mỗi phương pháp chốt cấu hình và ngưỡng từ tập phát triển trước khi đánh giá trên tập kiểm tra.

- [Random Search và Optuna TPE](../scripts/studio_five_methods.py) dùng danh sách 40 cấu hình của Agent theo nhóm. Random Search dùng ParameterSampler của scikit-learn để lấy mẫu không lặp. TPE dùng hai lượt ngẫu nhiên sau khởi tạo, sau đó dùng TPE đa biến của Optuna 4.9.0 để chấm mọi cặp họ và biến thể còn lại. Đây là cách áp dụng TPE cho danh sách hữu hạn trong dự án.
- Agent theo nhóm xem phản hồi sau lượt 8 và 16, rồi chọn ngưỡng cuối trong các phương án do Python lọc theo CV. Phương pháp theo luật và ML Studio cập nhật danh sách sau mỗi lượt, chọn ngưỡng theo CV. Luật lấy thay đổi hợp lệ đầu tiên của họ tốt nhất còn lựa chọn. ML Studio nhờ GPT chọn dựa trên phản hồi.

## Đầu ra

- [PowerPoint 18 slide](../docs/defense/bao-ve/ML-Studio-Bao-cao-18-slide.pptx) · [PDF slide](../docs/defense/bao-ve/ML-Studio-Bao-cao-18-slide.pdf) · [Lời trình bày 7 phút](../docs/defense/bao-ve/Loi-trinh-bay-18-slide.pdf) · [Báo cáo cuối kỳ](../output/pdf/Project3_DKTQuang_20235202_DoiChung.pdf) · [Nguồn LaTeX](../output/pdf/Project3_DKTQuang_20235202_DoiChung_LaTeX.zip) · [Trọn bộ, có demo riêng](../output/ML-Studio-Bao-ve-18-slide.zip)
- [Bảng điểm CSV](evidence/102-results.csv) · [Sáu quỹ đạo bổ sung và điểm kiểm tra của 15 phiên](evidence/102-five-methods.json) · [Bản ghi 093](evidence/093-three-datasets.json) · [Mã chạy đối chứng](../scripts/studio_cpu_comparison_102.py)

## Kiểm tra và bằng chứng

Đối chiếu mã băm cấu hình tham chiếu đã đo, trung bình chín điểm CV và điều kiện đạt trong trần cho 39 mục tiêu của mỗi LLM. GPT-5.4 nano đạt 33, GPT-5 mini đạt 34, GPT-4.1 mini đạt 32.

Chạy hai lần từ thư mục gốc với ba tệp nguồn của đợt 093. Lần thứ hai so toàn bộ kết quả với tệp đã lưu.

```sh
web/studio/.venv/bin/python -m scripts.studio_cpu_comparison_102
```

Mã băm phần chia và tám lượt đầu khớp 093. Hai nhánh CPU dùng lại kết quả CV nếu trùng cấu hình trên cùng bộ và cách chia. Khóa cả sáu lựa chọn trước khi chấm test. Huấn luyện lại 15 cấu hình cuối, kiểm tra Macro-F1 bằng scikit-learn và đối chiếu toàn bộ chỉ số của chín phiên cũ. Hai lần chạy khớp, không có gọi API mới.

Đối chiếu bảng số liệu trong PowerPoint, PDF slide và PDF báo cáo với dữ liệu gốc. Báo cáo giữ 24 trang. Slide 9 minh họa cách tính hai mốc phân nhóm ngân sách từ 18 mục tiêu trên 4 bộ dữ liệu hiệu chỉnh. Slide 11 giải thích cách đặt mục tiêu cho Agent. Slide 16–17 trình bày phương pháp và kết quả. Kịch bản demo vẫn ở tệp riêng.

## Hạn chế và việc chưa làm

Mỗi bộ chỉ dùng một seed. Hai đối chứng CPU được bổ sung sau khi có kết quả ba phương pháp còn lại. Một phần Taiwanese Bankruptcy từng dùng để nghiên cứu ngưỡng. Các phương pháp khác nhau cả về không gian tìm kiếm và cách chọn ngưỡng. Bảng này đánh giá cả quy trình, chưa tách được tác dụng riêng của phản hồi. Agent theo nhóm vẫn nhận phản hồi.

## Bước tiếp theo

Để kiểm tra riêng tác dụng của phản hồi, dùng cùng thuật toán, cách sinh lựa chọn và chọn ngưỡng cho hai nhánh, chỉ thay đổi phần phản hồi GPT được xem. Lặp trên các bộ mới với nhiều seed.
