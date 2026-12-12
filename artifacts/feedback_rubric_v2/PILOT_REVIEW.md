# Minh họa chấm rubric v2 trên một cặp quyết định

**Đây là kiểm tra cách dùng rubric, chưa phải bảng điểm toàn bộ agent.** Chọn Haberman, prefix 9, repeat 1, cả hai nhánh để minh họa tại cùng trạng thái. Toàn bộ 24 mẫu vẫn được xuất; 22 mẫu còn lại chưa chấm. Người chấm: Codex, AI-assisted, đã thấy kết quả trong quá trình phát triển; chưa có người chấm độc lập.

| Tiêu chí /2 | Có feedback | Không feedback |
| --- | ---: | ---: |
| E — Căn cứ | 2 | 2 |
| H — Giả thuyết | 1 | 1 |
| A — Hành động khớp giải thích | 2 | 2 |
| F — Phản ứng feedback | 1 | N/A |
| S — Phân bổ tìm kiếm | 1 | 1 |

**Có feedback:** model đọc đúng rằng RF lượt 9 kém incumbent Extra Trees, rồi chọn tăng số cây Extra Trees 200→400. Diff đúng lời giải thích. Tuy nhiên, nó chưa cho thấy biến động do số cây là nút thắt, và chưa nối chặt kết quả RF vừa nhận với lý do cần tăng cây ở một mô hình khác. Vì vậy chép đúng metric/observation không đủ để F được 2 điểm.

**Không feedback:** model chọn tăng leaf RF từ 1→2 vì dữ liệu nhỏ và cây có thể quá phức tạp. Lựa chọn có cơ chế hợp lý và đúng diff; model thừa nhận không biết outcome cũ. Nhưng câu “will ... improve” quá chắc, và chưa giải thích tốt vì sao chọn cấu hình mới nhất làm mốc. Không được chấm F=0 vì model vốn không được xem feedback.

Cả hai chưa có kế hoạch trước trong context, nên **không quan sát được việc nối tiếp kế hoạch**. Không lấy điểm của hai mẫu này suy ra chất lượng trên dataset khác, không cộng điểm vì ML tăng/giảm, không gọi đây là kết quả đánh giá toàn bộ v9.

- [Điểm, trích đoạn thật và vị trí context](pilot_reviews.json).
- [Tình trạng 2/24 đã chấm](review_summary.json).
- [Rubric và quy tắc áp dụng](../../docs/REASONING_RUBRIC_V2.md).
