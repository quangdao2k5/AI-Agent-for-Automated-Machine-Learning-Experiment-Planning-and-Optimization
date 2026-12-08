# 018 — Căn cứ bên ngoài cho ngân sách theo yêu cầu tối ưu ML

**Ngày:** 2026-10-25  
**Liên quan roadmap:** tuần 7, chốt ngân sách trước lựa chọn LLM/benchmark  
**Trạng thái:** hoàn thành khảo sát nguồn và đề xuất các mức cần kiểm chứng; chưa duyệt chi/chọn model/chạy API.

## Kết quả chính

[Đề xuất ngân sách](../docs/BUDGET_POLICY.md) tổng hợp BudgetMLAgent, AIDE và MLE-bench. Các nguồn có số liệu chi phí theo phiên và cách phân loại độ phức tạp, nhưng không đưa ra một bảng USD chuẩn theo độ khó cho project. Đề xuất lưới khảo sát 0,05/0,12/0,25 USD/phiên với phép suy ra và giới hạn rõ ràng; chưa gán các mức này cho ba nhóm yêu cầu.

## Công việc và quyết định

- Chuyển đúng đơn vị: ngân sách cả yêu cầu tối ưu ML, không phân bổ cho từng quyết định. Trình tự ngân sách → chọn LLM → thiết kế benchmark; không mặc định GPT-4o-mini.
- Dùng nguồn bên ngoài làm căn cứ. Phân biệt số liệu của paper, lựa chọn làm tròn thành trần ứng viên và kết quả hiệu chỉnh còn thiếu. Không dùng số repo để xác lập chính sách.
- Chỉ dùng chi phí API cho so sánh USD; tách ngân sách train/thời gian. Làm rõ 0,054 USD của BudgetMLAgent dùng phần Gemini miễn phí, trong khi giá trị cùng cấu hình tính phí là 0,120 USD.

## Đầu ra

- [Ngân sách, nguồn, cách phân nhóm và quy trình kiểm chứng](../docs/BUDGET_POLICY.md).
- Ghi chú phạm vi mới trong [tài liệu tối ưu chi phí](../docs/COST_OPTIMIZATION.md) và roadmap.

## Kiểm tra và bằng chứng

Đã mở trực tiếp Table 2/§3 của BudgetMLAgent, Appendix B.2 AIDE, phần phân loại nhiệm vụ và setup của MLE-bench. Link bài báo và vị trí được ghi trong tài liệu. Kiểm tra link file nội bộ và phép nhân kịch bản 18×0,12=2,16; 18×0,25=4,50. Không gọi API trả phí, không đo lại ML, không sửa config chạy hay artifact lịch sử.

## Hạn chế và việc chưa làm

Mức tiền trong paper là số đo theo model/giá/task lịch sử, thường là trung bình, không phải trần hoặc giá hiện hành. Chưa có dữ liệu phân nhóm của project để nói nhóm nào cần bao nhiêu tiền. Chưa có guard tổng đa-model. Các trần ứng viên chưa được phê duyệt và không bảo đảm đáp ứng mục tiêu chất lượng.

## Bước tiếp theo

Thống nhất lưới ngân sách và hợp đồng yêu cầu; sau đó chọn ứng viên LLM, báo giá kế hoạch hiệu chỉnh tổng trước khi chạy. Chốt bảng ngân sách theo nhóm từ kết quả hiệu chỉnh rồi mới chạy benchmark. Không tự coi đề xuất này là quyền chi thêm.
