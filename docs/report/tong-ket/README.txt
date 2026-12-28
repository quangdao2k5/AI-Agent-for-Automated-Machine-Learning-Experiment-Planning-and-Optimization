BÁO CÁO PROJECT III - ĐÀO KIỀU THỊNH QUANG - 20235202
Bản rà soát ngày 28/12/2026, 27 trang kể cả bìa và các danh mục.

Tệp chính là main.tex. Chọn trình biên dịch XeLaTeX.

Trên Overleaf, tạo dự án bằng cách tải gói ZIP, chọn main.tex làm tệp chính,
chọn XeLaTeX trong mục Compiler rồi biên dịch lại.

Trên máy cài TeX Live có XeTeX và các gói trong main.tex, mở terminal
ở thư mục chứa main.tex rồi chạy lệnh sau ba lần để cập nhật tất cả số trang,
mục lục và liên kết chéo.

xelatex -interaction=nonstopmode -halt-on-error main.tex

Có thể dùng latexmk -xelatex main.tex nếu đã cài latexmk.
Bộ chữ sử dụng TeX Gyre Termes, Heros và Cursor từ gói tex-gyre.
Không cần tài khoản API hay tệp dữ liệu ngoài để biên dịch.

main.tex             Bìa, tóm tắt và các danh mục
phuong-phap.tex      Bài toán, cơ sở nghiên cứu và thiết kế
thuc-nghiem.tex      Ngân sách, mô hình ngôn ngữ và kết quả của ML Studio
san-pham.tex         Giao diện, kiểm thử và kết luận
tai-lieu.tex         Tài liệu tham khảo
phu-luc.tex          24 lượt đo và cách chạy
do-thi-phien.tex     Đồ thị điểm CV của 24 lượt trên Taiwanese Bankruptcy
figures/             Logo trường và ba ảnh giao diện của thí nghiệm đã lưu
minh-chung/          11 bảng CSV và mã kiểm tra số liệu

KIỂM TRA CÁC KẾT QUẢ CHÍNH

Sau khi giải nén, chạy lệnh sau tại thư mục chứa main.tex.
python3 minh-chung/kiem-tra.py

Chương trình chỉ dùng thư viện chuẩn Python 3, không truy cập mạng.
Chương trình tính lại các chỉ số từ bảng tổng hợp, không huấn luyện lại mô hình.
Các bảng dùng UTF-8, dấu phẩy ngăn cách cột và dấu chấm thập phân.
Tính chênh lệch trên số liệu chưa làm tròn.

phan-nhom.csv       18 tỷ lệ từ 4 bộ dữ liệu, một lần CV ba phần
tran-chi-phi.csv    Sáu trần chi phí và kết quả xác nhận từng nhóm
muc-tieu.csv        39 điểm đích, 9 điểm CV mỗi cấu hình và kết quả từng LLM
toi-da-hoa.csv      24 yêu cầu tối đa hóa cho mỗi LLM, 72 dòng
diem-gpt.csv        Điểm T, G, V cùng số đề xuất đã thực thi và số lần gọi
ket-qua.csv         15 mô hình đã chốt, 4 số đếm TP, FP, FN, TN và các chỉ số
de-xuat.csv         48 thay đổi, so sánh ở ngưỡng gốc và sau khi chọn ngưỡng
bootstrap.csv       Khoảng 95% đã tính cho hai đối chứng ghép cặp
doi-huong.csv       Kết quả thăm dò của phiên bản thay đổi chiến lược
nhat-ky.csv         24 lượt của phiên Taiwanese Bankruptcy trong phụ lục A
tai-len.csv         Kết quả kiểm tra hai tệp tải lên, tách khỏi điểm kiểm tra

Các hàng numeric ứng với nhóm A, structured ứng với nhóm B.
Mã nguồn LaTeX và số liệu cho phép đọc, biên dịch và kiểm tra báo cáo độc lập.
Mã nguồn ML Studio dùng trong Phụ lục B.1 (phiên bản d19febd7 ngày 27/12/2026)
https://github.com/quangdao2k5/AI-Agent-for-Automated-Machine-Learning-Experiment-Planning-and-Optimization/tree/d19febd749d0c5b8f604b39602e7a5325b8a1ac6
