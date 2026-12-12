# Chi phí tới mốc chất lượng và tác động của guard hiện tại

Chỉ dùng 18 case hiệu chỉnh. Không sửa policy, không gọi API, không dùng test hoặc kết quả xác nhận để chọn trần.

Target: lần đầu đạt. Maximize hoàn tất: lần đầu giữ 95% gain quan sát; MAGIC bị gián đoạn ghi chưa xác định, không biến chi phí lỗi thành mức đủ để tối ưu.

| Nhóm / case | Chi phí đã đo tới mốc | Trần tối thiểu để guard cũ cho đi tới mốc | Trần nhóm cũ |
| --- | ---: | ---: | ---: |
| maximize__numeric / case_37_42_maximize | 0.01109325 | 0.03004100 | 0.14 |
| maximize__numeric / case_1120_42_maximize | Chưa xác định | Chưa xác định | 0.14 |
| maximize__numeric / case_1489_137_maximize | 0.03487550 | 0.05336025 | 0.14 |
| maximize__structured / case_15_42_maximize | 0.07347925 | 0.09183275 | 0.10 |
| maximize__structured / case_1485_42_maximize | 0.05765400 | 0.07338525 | 0.10 |
| maximize__structured / case_15_137_maximize | 0.03915275 | 0.05740175 | 0.10 |
| target_higher_gap__numeric / case_1489_42_target_2 | 0.03970475 | 0.05813025 | 0.09 |
| target_higher_gap__numeric / case_1120_42_target_1 | 0.02672700 | 0.04493600 | 0.09 |
| target_higher_gap__numeric / case_1489_137_target_2 | 0.06424625 | 0.08249925 | 0.09 |
| target_higher_gap__structured / case_1485_42_target_1 | 0.00822850 | 0.02620950 | 0.04 |
| target_higher_gap__structured / case_1485_137_target_1 | 0.00385200 | 0.02254800 | 0.04 |
| target_higher_gap__structured / case_1485_2026_target_1 | 0.01514625 | 0.03363000 | 0.04 |
| target_lower_gap__numeric / case_1120_42_target_2 | 0.00403600 | 0.02254800 | 0.04 |
| target_lower_gap__numeric / case_1120_137_target_2 | 0.01383725 | 0.03278300 | 0.04 |
| target_lower_gap__numeric / case_1120_2026_target_2 | 0.01341275 | 0.03203325 | 0.04 |
| target_lower_gap__structured / case_15_42_target_1 | 0.03465650 | 0.05311375 | 0.06 |
| target_lower_gap__structured / case_15_137_target_1 | 0.00312300 | 0.02254800 | 0.06 |
| target_lower_gap__structured / case_15_42_target_2 | 0.01816775 | 0.03679250 | 0.06 |

Cột guard tính max(chi đã tính trước call + reservation) trên tiền tố đã lưu. Chỉ phản ánh guard phiên, giả định còn tiền ở giai đoạn/tổng đợt và giữ nguyên context/output; không phải một lần chạy mới.

Mọi điểm ngân sách và tỷ lệ case được bao phủ nằm trong [analysis.json](analysis.json). Case chưa xác định vẫn ở mẫu số. Với ba case, độ phủ chỉ nhảy theo 0%, 33,3%, 66,7%, 100%; chọn 80% hoặc 90% đều đòi đủ ba case.
