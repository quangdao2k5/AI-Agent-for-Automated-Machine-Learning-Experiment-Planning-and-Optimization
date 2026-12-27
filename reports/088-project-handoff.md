# 088 · ML Studio, AI Agent lập kế hoạch và tối ưu thực nghiệm học máy

Ngày 12/12/2026 · Báo cáo tổng kết Project 3

**Bản bàn giao dùng thuật toán 079 với GPT‑5.4 nano.** Người dùng có thể tải CSV, chọn mục tiêu, kiểm tra quyết định sau từng nhóm thí nghiệm rồi tải mô hình để dự đoán dữ liệu mới. Trên 36 phiên kiểm chứng gần nhất, 079 đạt **0,95016 macro-F1 test**, bằng phương pháp theo luật. Người dùng có thể truy vết cách Agent sử dụng phản hồi. Thực nghiệm chưa chứng minh GPT giúp 079 vượt luật.

[Slide bảo vệ](https://github.com/quangdao2k5/AI-Agent-for-Automated-Machine-Learning-Experiment-Planning-and-Optimization/blob/d63266630c015e35daa2da7363944365441153e3/docs/defense/ML-Studio.pptx) · [Video 60 giây](../docs/defense/ML-Studio-demo.mp4) · [Kịch bản và hỏi đáp](https://github.com/quangdao2k5/AI-Agent-for-Automated-Machine-Learning-Experiment-Planning-and-Optimization/blob/d63266630c015e35daa2da7363944365441153e3/docs/defense/DEMO.md) · [Cài đặt và kiểm tra](../docs/RELEASE.md)

## 1. Bài toán và đóng góp

Khi hệ thống đề xuất một mô hình, người dùng cần biết lựa chọn đó dựa trên phép đo nào, lần thử kế tiếp có kiểm chứng giả thuyết hay không và vì sao có thể giữ mô hình của một lượt trước.

Các hệ thống tối ưu như Optuna có thể sử dụng lịch sử điểm. Các hướng như LLAMBO, ReAct và MLAgentBench đã nghiên cứu cách kết hợp mô hình ngôn ngữ với tìm kiếm hoặc phản hồi. [Tổng hợp các công trình và nguồn](../docs/RELATED_WORK.md) mô tả phạm vi từng hướng. Dự án tập trung vào **khả năng đối chiếu dự báo của Agent với đúng các biến thể được chạy** trong một không gian hữu hạn. Không tuyên bố phát minh cơ chế phản hồi.

Dự án tự xây phần điều phối, giới hạn hành động, đặt trần, lưu lịch sử, đối chiếu dự báo, giao diện và công cụ xuất mô hình. Tám họ ML và pipeline dựa trên scikit-learn. Random Search dùng ParameterSampler, TPE dùng Optuna. OpenAI cung cấp mô hình lập kế hoạch. [Mã thực nghiệm](../scripts/studio_five_methods.py) · [Danh mục mô hình](../configs/experiment_space.json)

## 2. Một phiên thực nghiệm

1. **Nhận yêu cầu.** Người dùng chọn cột nhãn hai lớp, lớp dương, macro-F1, recall, precision hoặc accuracy. Có thể tìm điểm cao nhất hoặc dừng khi đạt ngưỡng CV, kèm điều kiện trên chỉ số thứ hai.
2. **Tách dữ liệu.** Studio giữ riêng khoảng 20% làm test, gom hàng trùng đặc trưng vào cùng nhóm. Trên phần phát triển, mỗi cấu hình được đánh giá bằng ba lần kiểm định chéo, mỗi lần ba fold. Mọi bước điền thiếu và chuẩn hóa đều được huấn luyện bên trong fold.
3. **Đo tám cấu hình đầu.** Logistic Regression mở đầu, tiếp theo là bảy họ còn lại. Python dùng điểm LR ở ngưỡng 0,5 và đặc điểm phần phát triển để chọn một trong sáu trần.
4. **Ra quyết định sau lượt 8 và 16.** GPT nhận mục tiêu, điểm CV theo cấu hình, danh sách lựa chọn, cấu hình đang dẫn đầu, kết quả nhóm mới và kế hoạch trước nếu có. GPT chọn mốc, nêu căn cứ và dự báo điểm tối thiểu của một biến thể mới cùng họ. Python kiểm tra lựa chọn, xếp tám lượt tiếp theo từ tối đa bốn họ và đối chiếu dự báo. Không giao quyền chạy mã tùy ý cho GPT.
5. **Khóa kết quả.** Python chọn cấu hình theo CV và điều kiện phụ. Trong phiên đủ lượt, lần gọi thứ ba chọn ngưỡng hợp lệ, thường trong phạm vi 0,002 điểm so với ngưỡng tốt nhất. Hệ thống huấn luyện lại trên phần phát triển và báo điểm test. Gói ZIP dùng đúng lớp dương và ngưỡng đã chọn.

[Luồng thực thi](../scripts/studio_engine.py) · [Cấu trúc yêu cầu và quy tắc kiểm tra](../scripts/studio_feedback.py) · [Gói dự đoán](../scripts/studio_export.py)

## 3. Sáu trần chi phí

Nhóm A có tối đa 30 đặc trưng số, không có giá trị thiếu, tỷ lệ lớp nhỏ từ 20% trở lên. Các trường hợp số còn lại thuộc B. Với yêu cầu đạt ngưỡng, tính tỷ lệ khoảng cách cần thu hẹp bằng `max(0, mục tiêu − điểm LR) / (1 − điểm LR)`. Nếu LR đạt 1, đặt tỷ lệ bằng 0. Nhóm A lấy điểm chia 0,409638 và B lấy 0,248693, làm tròn khi trình bày. Tỷ lệ bằng hoặc dưới mốc thuộc khoảng nhỏ.

| Yêu cầu | Trần A (USD) | Trần B (USD) | Đạt khi kiểm tra riêng A | Đạt khi kiểm tra riêng B |
|---|---:|---:|---:|---:|
| Đạt ngưỡng, khoảng nhỏ | 0,011 | 0,012 | 1/1 | 3/3 |
| Đạt ngưỡng, khoảng lớn | 0,051 | 0,027 | 6/6 | 3/3 |
| Tối đa hóa | 0,036 | 0,066 | 5/6 | 3/3 |

Trong nghiên cứu, mỗi mục tiêu có cấu hình tham chiếu hợp lệ đo lại trên đúng dữ liệu và fold. Với tối đa hóa, mốc hậu kiểm là giữ 95% phần cải thiện quan sát trong 24 lượt. Đo ngân sách tối thiểu cho phép gửi các yêu cầu tới thời điểm đạt mốc, chọn mức thấp nhất đạt tỷ lệ đáp ứng cân bằng theo bộ dữ liệu từ 80%, làm tròn lên 0,001 USD. Không cộng thêm khoản cố định cho một lần gọi giả định.

Đợt v4 có 24 phiên hiệu chỉnh, 21 phiên xác nhận và 9 phiên bổ sung sau khi sửa ba trần. Bảng chỉ lấy phần xác nhận tương ứng với từng trần cuối. Cách đo thời điểm đạt tham khảo COCO. Sáu nhóm, điểm chia và tiêu chí 80% là lựa chọn của dự án. Mức trần áp cho cả phiên, không tính CPU. Dùng lại trần trên bốn chỉ số và phiên bản web mới là quyết định triển khai. Số liệu hiệu chỉnh thuộc giao thức cũ với macro-F1, vì vậy các mức này còn là giới hạn thử nghiệm. [Chi tiết 058](058-six-group-cap-validation-results.md) · [Cấu hình](../configs/grounded_cost_policy_v4.json)

## 4. Chọn LLM trong trần

Vòng so sánh dùng 8 bộ dữ liệu × 3 seed cho mỗi ứng viên. **T** chấm tỷ lệ đạt yêu cầu, cân bằng theo mục tiêu, seed, bộ dữ liệu và bốn nhóm. **G** chấm phần khoảng cách từ LR đến 1 được thu hẹp ở chế độ tối đa hóa, cân bằng theo hai nhóm. **V** chấm tỷ lệ đề xuất đi đến thực thi trên số lần gọi được phép. Tổng tính trước khi làm tròn. Ngân sách là điều kiện tham gia.

| Mô hình | T /50 | G /30 | V /20 | Tổng /100 |
|---|---:|---:|---:|---:|
| GPT‑5.4 nano | 43,06 | 11,83 | 19,44 | **74,33** |
| GPT‑5 mini | 44,44 | 11,59 | 17,69 | 73,73 |
| GPT‑4.1 mini | 43,75 | 11,38 | 17,40 | 72,53 |

Trên Raisin giữ riêng, GPT‑5 mini đạt 0,860781 so với 0,860734 của nano. Khi GPT‑5 mini ngừng phục vụ, Studio chuyển sang nano, ứng viên đã qua cả hai vòng. Điểm trên đo Agent v7. Việc áp dụng cho 079 được kiểm tra qua đợt 085 và phiên web thật. [Bảng chọn mô hình](../docs/LLM_SELECTION_BENCHMARK.md) · [Đối chứng Raisin](061-llm-selection-holdout-raisin.md) · [Quyết định chuyển mô hình](085-feedback-and-stacking.md)

## 5. Kết quả của năm phương pháp và các lần cải thiện

**Đợt 079 dùng GPT‑5 mini.** Ba bộ dữ liệu × ba seed × năm phương pháp cho 45 phiên. Cùng 40 ứng viên, tám lượt đầu, 24 cấu hình, fold, quy tắc chọn ngưỡng và ngân sách tương ứng. Bảng ghi macro-F1 test. LR khởi tạo là mốc tham chiếu, trung bình 0,7700.

| Phương pháp | Mammographic Mass | Indian Liver Patient | Chess | Trung bình |
|---|---:|---:|---:|---:|
| Random Search | 0,7964 | 0,5725 | 0,9922 | 0,7870 |
| Optuna TPE | 0,7983 | 0,5869 | 0,9916 | 0,7923 |
| Theo luật | 0,7893 | 0,5926 | 0,9916 | 0,7912 |
| GPT ẩn phản hồi | 0,8053 | 0,5926 | 0,9916 | 0,7965 |
| GPT có phản hồi | 0,7893 | 0,5926 | 0,9916 | 0,7912 |

Nhánh có phản hồi hòa 6 ca, thua 3 ca trên Mammographic. GPT ưu tiên cấu hình dẫn đầu cả 18 lần. Tại Mammographic seed 137, Agent chọn LR hai lần và đạt 0,7862 test. Nhánh ẩn thử được Random Forest biến thể 4 và đạt 0,8021. Hai nhánh khác cả thông tin GPT thấy và thứ tự Python phân bổ các họ còn lại. [Giải thích và lịch từng lượt](079-five-methods-studio-holdout.md)

**Bản 082 thử quyền đề cử trước khi xem điểm.** Trên ba bộ UCI khác, bản 082 tăng 0,00522 so với nhánh ẩn của chính nó. Khi so trên cùng chín cặp với 079, bản 082 đạt 0,79565 và 079 đạt 0,81854. Giữ 079. [Đối chứng trực tiếp](083-studio-079-vs-082.md)

**Đợt 085 dùng GPT‑5.4 nano.** Bản mới dùng stacking để học cách kết hợp các mô hình từ dự đoán ngoài fold. So sáu nhánh trên 12 bài toán, mỗi bài có ba phần test rời nhau. 079 là mốc để quyết định thay thế. Không so trực tiếp trị số giữa bảng này và bảng 079 vì khác dữ liệu.

| Phương pháp | 8 bộ PMLB | 4 bộ tạo bằng scikit-learn | Cả 12 bộ |
|---|---:|---:|---:|
| 085 có phản hồi | 0,96062 | 0,93096 | 0,95074 |
| 079 có phản hồi | 0,96381 | 0,92286 | 0,95016 |
| Theo luật | 0,96381 | 0,92286 | 0,95016 |
| Optuna TPE | 0,96390 | 0,92173 | 0,94984 |
| 085 ẩn phản hồi | 0,95990 | 0,92443 | 0,94808 |
| Random Search | 0,96090 | 0,92131 | 0,94770 |

085 tăng 0,00266 so với nhánh ẩn của chính nó, nhưng 77% tổng lợi thế đến từ Radial. So với 079, mức tăng từ số chưa làm tròn là 0,00057 trên trung bình, chỉ tăng ở 7/12 bộ. Tiêu chí thay thế yêu cầu ít nhất 0,002 và tăng trên ít nhất 8 bộ. Đợt này không có nhánh 079 ẩn phản hồi dùng nano. [Phân tích và chi phí 085](085-feedback-and-stacking.md) · [Bảng gốc](../artifacts/feedback_stack_validation/study_summary.json)

## 6. Phản hồi, sản phẩm và kiểm tra bàn giao

- **Chất lượng giải thích.** Đối chiếu 108 quyết định của 079 dùng nano. Trong 36 mốc sau lượt 16, 25 lời giải thích nối được kết quả cũ với lựa chọn tiếp theo, 8 liên hệ yếu, 3 bỏ qua hoặc hiểu sai. Cả 36 phiên đi cùng lịch và chọn cùng kết quả với luật. Đây là chấm hồi cứu có AI hỗ trợ. [Rubric và ví dụ](086-review-studio-079.md)
- **Phiên thật trên web.** Breast Cancer, 24 lượt và 3 lần gọi. SVC ở lượt 10 đạt 0,973305 CV và 0,961911 test. Chi phí theo usage và chi phí tính vào ngân sách đều là 0,00221770 USD trên trần 0,036 USD. Gói tải về cho lại đúng bốn chỉ số cùng ma trận nhầm lẫn trên 114 hàng test. [Biên bản 087](087-studio-release.md) · [Baseline theo luật chạy lại trên cùng dữ liệu](../artifacts/studio_release/rule.json)
- **Bản bàn giao.** 471 kiểm thử đạt tại máy nghiên cứu. Bản cài từ tệp Git, tách khỏi dữ liệu người dùng, qua 19 kiểm thử Studio, bốn ca HTTP và hai phiên trình duyệt dùng GPT mô phỏng. Đã tái tạo bảng 079, bảng 085 và điểm rubric từ bằng chứng đóng gói. [Cách kiểm tra](../docs/RELEASE.md)

## 7. Giới hạn và hướng tiếp theo

Sản phẩm phục vụ phân loại nhị phân với đặc trưng số, trên máy cục bộ. Cần người dùng lần đầu kiểm tra xem có tự đọc được căn cứ, dự báo và kết quả của một quyết định hay không. Khi mở lại nghiên cứu, ưu tiên đối chứng 079 có và ẩn phản hồi dùng cùng GPT, giữ đúng quy tắc phân bổ của Python và chốt giao thức trên bộ dữ liệu chưa dùng. Cần thêm người chấm độc lập trước khi suy rộng kết quả rubric.
