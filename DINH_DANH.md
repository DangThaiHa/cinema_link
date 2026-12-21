# CinemaLink · Tra cứu theo danh tính

Chạy python app.py --open. Thử “RDJ đóng phim nào?”, “Tên khác của Don Lee”, “PageRank phim Napoleon”, “PageRank diễn viên Napoleon”, “Ai đạo diễn Beast Mỹ?”. Khi tên còn mơ hồ, thay riêng phần tên trong câu hỏi bằng mã id… của hồ sơ. Trang /explore hiển thị các lựa chọn và tên khác. Ảnh từ Wiki đã được thay bằng chữ cái tên.

## Quy tắc
Tên chuẩn gắn với ID. Chuẩn hóa Unicode, dấu, hoa thường và dấu câu chỉ để tìm ứng viên. Khi tên trùng, chatbot xét tiền tố phim, hãng, diễn viên, đạo diễn và vai trò đã biết. Nếu còn nhiều lựa chọn, dùng mã để xác định. Các bí danh do nhóm cấu hình là từ khóa tìm kiếm, không phải cạnh có nguồn báo hay tên pháp lý đã xác minh. Danh sách này chưa bao phủ toàn bộ mạng.

## Bổ sung và kiểm tra
- names.csv là danh mục thủ công. Lấy id và canonical từ data/pagerank.csv, thêm tên cách nhau bằng |. Không gộp hồ sơ chỉ vì hai người có cùng tên viết tắt. Nhiều ID có thể chia sẻ một từ khóa.
- identity.csv ánh xạ ID gốc và URL bài báo sang mã biến thể, nhãn hiển thị và bí danh. Áp dụng được cho PERSON, ORG và FILM ở cả hai đầu cạnh. Với mỗi ID cần tách, khai báo mọi URL liên quan. Giữ mã variant cố định. Nếu cùng bài nhắc hai đối tượng cùng tên đã bị nhập chung, phải rà lại từng đoạn bằng chứng trước. Không phân tách chỉ vì một người vừa đóng phim vừa đạo diễn.
- resolve.py tái dựng từ raw_identity, gộp 7 cặp tên đã chọn khi trùng vai trò và tác phẩm. Cài python -m pip install networkx==3.7 scipy==1.17.0 igraph==1.0.0 rồi chạy python resolve.py và python run_tests.py từ thư mục dự án. Sao lưu trước khi thay dữ liệu. review_input.csv là danh sách ban đầu gồm 92 chuỗi trùng, gồm cả tên dùng chung hợp lệ. Các kết quả phân tích trước sửa lưu trong results/baseline. Mẫu đánh giá cũ chưa gán nhãn lại. Bộ crawler gốc trong pipeline chưa tự chạy bước này trên bộ báo mới.
- Với Neo4j phải nhập vào cơ sở dữ liệu trống. Không dùng lại đồ thị cũ. Bản ZIP không chứa trọng số Qwen, Start_GraphRAG.ps1 tải khi cần. Chế độ CSV không cần Qwen.
