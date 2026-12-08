# Kiểm chứng lại chất lượng Agent — ma trận mở rộng

**Ngày khóa:** 18/11/2026. Đây là nghiên cứu trên development, chưa phải test độc lập. Pilot và lý do sửa nằm ở báo cáo 045–046; không chọn lại case theo kết quả giữa chừng.

**Hoàn tất 19/11:** đủ 63 phiên và 72 điểm CV kiểm tra; chưa chứng minh lợi ích feedback. [Báo cáo kết quả 047](../reports/047-expanded-feedback-quality-results.md).

## Câu hỏi và ma trận

Kiểm tra Agent có feedback có cải thiện so với LLM không feedback, LR khởi tạo và các baseline cơ bản khi chạy đúng trần hay không. TPE là đối chứng HPO, vẫn báo đầy đủ khoảng cách dù không yêu cầu thắng TPE mọi dataset.

- Haberman (OpenML 43), PC1 (1068), Climate (1467).
- Seed chia development: 42, 137, 2026. Hai phiên LLM lặp lại cho mỗi dataset/seed/nhánh: **36 phiên LLM**.
- Random Search, TPE, theo luật: một phiên mỗi dataset/seed/phương pháp, **27 phiên CPU**. Không lặp một baseline xác định với cùng seed rồi coi đó là bằng chứng độc lập.
- Tận dụng **toàn bộ 15 phiên pilot**, kể cả kết quả kém và lịch sử lỗi. Còn 30 phiên LLM và 18 phiên CPU mới. Không chạy lại pilot để chọn kết quả đẹp hơn.

## Điều kiện chung

Mỗi phiên tối đa 24 cấu hình, bao gồm LR khởi tạo. Mỗi cấu hình dùng ba bộ CV ba fold: seed chính của case, 731 và 991. Điểm tìm kiếm là trung bình đủ chín fold, không bỏ fold hoặc lượt lỗi. Các nhóm dòng có đặc trưng giống nhau không tách giữa train/validation.

Mọi phương pháp dùng cùng registry, dữ liệu, split, seed ML và cách đo. Cuối phiên chọn cấu hình có điểm chín fold cao nhất; hòa chính xác giữ cấu hình xuất hiện trước. Khóa đủ lựa chọn trước audit CV seed 1103/2207. Audit không được dùng để đổi lựa chọn hoặc đưa vào context. Lưu riêng LR khởi tạo để so sánh.

Hai nhánh LLM cùng GPT-5 mini snapshot 2025-08-07, effort low, prompt, schema, luật khám phá và sửa lỗi. Chỉ nhánh feedback nhận metric/chẩn đoán. Số liệu trong context làm tròn 6 chữ số; cấu hình và điểm thực nghiệm giữ nguyên độ chính xác.

## Xử lý đầu ra

Bình thường LLM được đề xuất toàn bộ cấu hình hợp lệ trong registry, có ID tham chiếu tới thí nghiệm đã chạy. Python kiểm tra schema, miền tham số, cấu hình tương đương và liên kết tham chiếu; không coi lý do bằng văn bản là tự động đúng.

Sau bốn đầu ra liên tiếp bị từ chối ở một lượt, chuyển sang chọn ID trong menu cấu hình hợp lệ, không trùng. Cơ chế menu giống bản v6, gồm mặc định, thay đổi một thành phần và khám phá ngẫu nhiên. LLM vẫn chọn hành động và giải thích; không tự chọn giúp LLM một cấu hình theo điểm.

Giai đoạn sửa chỉ có số lượt và tiền còn lại của phiên. Output limit từ 4.000 xuống 2.000 token khi chuyển sang menu; tối đa 46 lời gọi cho toàn phiên. Nếu hết tiền, hết số lần gọi hoặc tiếp tục lỗi thì giữ kết quả tốt nhất đã có và báo đúng lý do dừng. Không khởi động lại phiên từ đầu hoặc cấp thêm trần.

Pilot Haberman có một lần nối tiếp thủ công đã lưu tách phiên bản; ma trận mới tự thực hiện cùng quy tắc. Không gộp nối tiếp thành một lần chạy v7 nguyên bản không lỗi.

## Trần và chi phí

- Haberman: **0,089 USD/phiên LLM**.
- PC1 và Climate: **0,104 USD/phiên LLM**.
- Tổng trần 36 phiên: **3,564 USD**, bao gồm các phiên pilot được nhập lại.
- Phần 30 phiên LLM mới: tối đa **2,970 USD**. Không cộng lại usage pilot vào chi phí API mới và không chuyển phần trần thừa giữa các phiên.
- Ledger tách theo phiên, khóa tránh chạy trùng, mọi request được kiểm tra trước khi gọi. Kết quả CPU chỉ tái sử dụng nếu cùng cấu hình, dữ liệu, fold, seed và nguồn.

## Quy tắc đọc kết quả

Báo cả điểm từng dataset, trung bình, số lượt hoàn tất, lỗi, usage và ngân sách. Với LLM: lấy trung bình hai lần lặp trong mỗi seed rồi trung bình ba seed; trung bình chung đặt trọng số bằng nhau cho ba dataset.

Báo 18 cặp có/không feedback theo cùng case/lần lặp. Các cặp dùng chung dataset và các lần chia có thể chồng lấp: **không coi 18 cặp là 18 dataset độc lập**. Không chỉ chọn seed/model tốt nhất hoặc bỏ những phiên dừng sớm.

Một pilot hơn đối chứng rất ít chưa đủ kết luận mục tiêu đã đạt. Bộ dữ liệu này đã được dùng để sửa Agent; sau khi hướng đi ổn định, vẫn cần xác nhận ngoài tập development này. Các số audit không được thay vào bảng test cũ.

## Tệp nguồn và bằng chứng

- [Contract và ma trận cố định](../artifacts/quality_study_v1/contract.json).
- [Nguồn pilot và ledger được nhập](../artifacts/quality_study_v1/import_manifest.json).
- [Bộ chạy](../scripts/run_quality_study.py), [pool 6 worker](../scripts/run_quality_study_pool.py), [audit và tổng hợp](../scripts/evaluate_quality_study.py).
- [Báo cáo pilot](../reports/046-repeated-cv-feedback-repair.md).

Đây là thiết kế thực nghiệm của dự án, có tham khảo nguyên tắc CV/chống sai lệch chọn model trình bày trong báo cáo 046. Không có nguồn nào được viện dẫn để bảo đảm Agent sẽ thắng, hoặc quy định sẵn các số 24, 3 lần chia, 2 lần lặp và 6 worker.

## Nối tiếp lỗi hạ tầng ngày 19/11

Năm request bị gián đoạn ở đợt trước. Lần kiểm tra có HTTP 429, mã `credit_balance_exhausted`; bốn lỗi trước đó chỉ lưu được tên `RateLimitError`. Sau khi người dùng bổ sung số dư, nối tiếp trong `artifacts/quality_study_recovery_v1`, giữ nguyên các thí nghiệm đã chạy và trần phiên ban đầu.

Các ledger gốc không bị sửa. Tổng 0,044707 USD đã giữ cho năm request chưa có usage vẫn nằm trong ngân sách của chính các phiên đó; không giả định tất cả đều miễn phí. Request đã có response không được gọi lại. Nhật ký phiên nối tiếp bỏ entry đang chờ chưa có response khỏi phần thực thi, nhưng lưu nguyên entry và checksum ở contract nối tiếp để audit.

[Sổ ghi nhận tại thời điểm ngắt](../artifacts/quality_study_v1/quota_interruption_snapshot.json), [bộ nối tiếp](../scripts/recover_quality_study.py), [lịch chạy phần còn lại](../artifacts/quality_study_v1/resume_pool_contract.json). Việc giảm xuống ba worker chỉ thay cách lập lịch; không đổi prompt, model, hành động, phép đo, số lượt hoặc trần.
