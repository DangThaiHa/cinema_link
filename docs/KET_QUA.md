# CinemaLink | Kết quả sau rà soát danh tính

Dữ liệu đầu vào là bản CinemaLink Identity đã tách bảy tên phim thành 14 hồ sơ và gộp bảy biến thể tên. Không bổ sung nguồn ngoài. Chạy ứng dụng CSV bằng python app.py --open. Bản live cần khởi tạo lại Neo4j trống theo hướng dẫn. Không ghi đè cơ sở dữ liệu cũ.

## Những tên nào được giữ riêng?

Trong 92 chuỗi tên, 76 nhóm là biến thể tên người (50 nhóm trùng vai trò trên cùng tác phẩm, 26 nhóm dựa trên cách viết và bối cảnh). 7 chuỗi chỉ cả người và phim. 9 chuỗi khác chỉ nhiều tác phẩm hoặc tổ chức, bao gồm Beast, Beast 2022 và Disney. Đây là số chuỗi truy vấn chứ không phải số phim. Xem results/review92.csv.

Ngoài danh sách ban đầu, nhóm rà thêm tên viết liền, đảo thứ tự, tên thiếu và lỗi chính tả cùng vai trò. Tổng cộng 273 ID được chuyển sang ID khác, gồm 226 trường hợp có vai trò và tác phẩm chung trên dữ liệu gốc, 47 trường hợp dựa vào tên và ngữ cảnh. Việc trùng vai trò chưa đủ chứng minh tuyệt đối hai người là một. results/audit.csv lưu URL hai phía, mã và căn cứ. Các tên cũ được giữ làm từ khóa tra cứu, kể cả lỗi chính tả. Không nên dùng toàn bộ từ khóa như nghệ danh chính thức.

Không còn tên tra cứu đã chuẩn hóa nào trỏ tới hai ID người. Phép chuẩn hóa giữ khoảng cách giữa từ. Nếu bỏ cả khoảng trắng, còn 10 nhóm cần thận trọng (results/keep_separate.csv). Ví dụ Avi Nash và Avinash phải được tra riêng. Không thể loại trừ trường hợp hai người cùng tên vốn đã bị nhập thành một ID từ lần trích xuất đầu. Các bản ghi chưa được xác minh độc lập. Để đảo quyết định, bỏ dòng tương ứng trong identity/merges.csv và chạy lại quy trình dưới đây.

## Mạng sau xử lý

11.991 → 11.718 nút, 17.363 → 17.091 quan hệ, vẫn đủ 19.817 bằng chứng từ bộ 5.006 bài. Mạng bạn diễn giảm từ 6.813 xuống 6.614 người. PageRank tính trên cạnh có hướng của toàn mạng với hệ số 0,85. Netflix đứng đầu (0,00721057), tiếp theo là Prime Video (0,00223326). Tên viết khác không tạo nút phụ.

Trên mạng đơn vô hướng gồm 16.659 cặp, Dhanush đứng đầu độ trung gian (0,16752) và độ gần (0,14887). Netflix có 84 hàng xóm, thuộc lõi 2. Thành phần lớn nhất gồm 10.651 nút, có 2.199 đỉnh khớp. Khi bỏ Netflix, 63 nút khác rời thành phần lớn nhất. Nếu bỏ 50 nút PageRank cao nhất, 9,08% cặp ban đầu mất kết nối, kể cả cặp chứa nút bị bỏ. Đối chứng ngẫu nhiên trung bình 100 lần là 1,43%.

Ứng dụng dùng Leiden (seed 2, Q cao nhất trong 10 lần chạy) với 249 cộng đồng, Q = 0,803154. Bản Louvain cũ (NetworkX, seed 42) có 227 cộng đồng, Q = 0,775174. Hai phân hoạch dùng cùng 16.659 cặp vô hướng. Chỉ số Q tăng 0,02798. Mã nhóm chỉ có ý nghĩa trong từng thuật toán. Netflix thuộc nhóm Leiden 4 với 633 nút, 69 hàng xóm nội bộ. Louvain xếp Netflix vào nhóm 9 với 66 hàng xóm nội bộ. Xem comparison/louvain để tra kết quả cũ.

Trong 10 lần chạy igraph cho mỗi thuật toán, Q trung bình của Leiden, Louvain và lan truyền nhãn lần lượt là 0,80040, 0,77780 và 0,62805. ARI tương ứng là 0,479, 0,397 và 0,723. Q cao hơn không chứng minh danh tính chính xác hơn. Xem analysis/summary.csv.

Mạng bạn diễn có 35.026 cặp và 157 thành phần. Thành phần lớn nhất gồm 5.975 người. Khoảng cách trung bình ở đây là 5,0601, đường kính 11, hệ số phân cụm 0,7720. Trên 10 mạng ngẫu nhiên liên thông giữ nguyên bậc, các giá trị trung bình tương ứng là 3,5201 bước và 0,00924 cho hệ số phân cụm. Sigma = 58,14. Các nhóm diễn viên cùng phim tự tạo tam giác nên cần xét ảnh hưởng của phép chiếu. Toàn mạng có 81,62% cặp có đường đi. Khoảng cách trung bình các cặp nối được là 5,0599.

## Tái lập từ thư mục dự án với Python 3.12

    python -m pip install networkx==3.7 scipy==1.17.0 igraph==1.0.0
    python -m identity.resolve
    python run_tests.py
    python -m analysis.smallworld
    cd analysis
    python analyze.py
    python leiden.py
    cd ..
    python -m identity.audit_clean

Kết quả CSV trong analysis gồm metrics (chỉ số từng nút), cores (lõi nội bộ từng nhóm), cuts (đỉnh khớp), impact (thử loại nút), summary và runs (so sánh cộng đồng). results/network.json và results/random.csv dành cho mạng bạn diễn. results/tests_csv.txt có kiểm thử mới. Phần đánh giá 141 mẫu thuộc bản cũ, không dùng để khẳng định độ chính xác sau khi gộp. Các tệp trong results/baseline và tài liệu mô tả các lần chạy cũ chỉ dùng làm mốc. Kết quả Neo4j và Qwen3-4B nằm trong KIEM_TRA.md.
