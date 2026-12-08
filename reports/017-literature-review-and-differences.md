# 017 — Literature review theo bài báo và đối chiếu khác biệt

**Ngày:** 2026-10-24  
**Liên quan roadmap:** khảo sát công trình liên quan; trình bày kết quả tuần 4–6  
**Trạng thái:** hoàn thành bổ sung tổng quan có chọn lọc và liên kết minh chứng; chưa xác lập tính mới toàn cầu hoặc ưu thế thực nghiệm.

## Kết quả chính

Đã bổ sung trực tiếp [RELATED_WORK.md](../docs/RELATED_WORK.md) bằng sáu bài báo: Optuna, auto-sklearn, FLAML, LLAMBO, ReAct và MLAgentBench. Bảng phân biệt nội dung nguồn, đối chiếu của project và bằng chứng trong repo; không tạo một tài liệu so sánh song song.

## Công việc và quyết định

- Bản trước đã khảo sát công cụ và dẫn một số paper, nhưng chưa làm rõ nghiên cứu về quá trình reasoning. Bổ sung phạm vi đọc cụ thể và liên kết nguồn khoa học.
- Sửa cách định vị: không coi “hiển thị quá trình” là điểm mới so với mọi hệ thống. Đặc biệt MLAgentBench đã có kế hoạch, reflection, fact-check và phân tích trace.
- Nêu khác biệt triển khai có thể kiểm tra: giới hạn thực thi trong registry, kiểm chứng claim metric bằng Python và đánh giá cập nhật kế hoạch. Không biến việc paper không mô tả một tính năng thành khẳng định công cụ hoàn toàn không có tính năng đó.
- Đồng bộ phần định vị trong thiết kế và demo; giữ các kết quả pilot cùng giới hạn đã báo cáo.

## Đầu ra

- [Literature review và bảng khác biệt](../docs/RELATED_WORK.md).
- [Demo có liên kết tới paper và bằng chứng](../docs/DEMO_WEEKS_04_06.md).
- [Thiết kế hiện hành](../docs/AGENT_DESIGN.md).

## Kiểm tra và bằng chứng

Đã mở nguồn gốc bài báo: abstract/bản ghi xuất bản của Optuna, auto-sklearn, ReAct; abstract/§1 PDF FLAML; phần phương pháp LLAMBO; §2.2, §3.1 và §4.2 MLAgentBench. Đường dẫn nằm cạnh từng nhận định trong literature review. Đã kiểm tra liên kết nội bộ trong các tài liệu thay đổi và sự tồn tại của hàm kiểm chứng trong mã. Không gọi API trả phí, không chạy ML hoặc sửa log lịch sử; đây là kiểm tra tài liệu.

## Hạn chế và việc chưa làm

Tổng quan có chọn lọc sáu công trình, chưa bao quát mọi nghiên cứu mới đến năm 2026. Chưa tái lập các paper hoặc chạy đối chứng trực tiếp LLAMBO/MLAgentBench/auto-sklearn/FLAML. Pilot xác nhận cơ chế; chưa chứng minh chất lượng reasoning ổn định hoặc lợi ích feedback. Kiểm chứng claim có cấu trúc không chứng minh mọi lời giải thích đúng.

## Bước tiếp theo

Dùng bảng literature review và chuỗi quyết định trong demo để nhận góp ý giảng viên. Sau khi chốt phiên bản/ngân sách, đánh giá các mẫu theo rubric hiện hành, đối chứng feedback và báo cáo cả lỗi lập kế hoạch; tiếp tục mở rộng khảo sát nếu cần khẳng định tính mới mạnh hơn.

## Điều chỉnh theo phản hồi — 24/10/2026

Viết lại RELATED_WORK theo ba hướng tiếp cận: HPO/AutoML, LLM hỗ trợ tối ưu và agent có reasoning. Bỏ cách trình bày lần lượt từng paper và các bảng công cụ/đóng góp lặp; nguồn nghiên cứu chuyển xuống cuối làm căn cứ. Đồng bộ mục 2 của demo thành bảng “những hướng đã có → điểm khác ta tập trung → minh chứng thật”. Giữ chuỗi lượt 2–4 và phần context/schema/validation. Kiểm tra liên kết nội bộ sau chỉnh sửa; không phát sinh thực nghiệm hoặc thay kết luận về hiệu năng.
