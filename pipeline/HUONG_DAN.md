# Tái kiểm tra

Dùng Python 3.12, chạy tại thư mục CinemaLink. Bốn lệnh sau không tải lại bài và không thay đổi cơ sở dữ liệu.

    python -m tests.test_press
    python -m tests.check_profiles
    python -m tests.compare_paths
    python -m tests.verify_sources

Trong thư mục pipeline, cài các gói và chạy lại nếu cần lấy bài từ URL. Dùng curl trên Linux hoặc curl.exe trên Windows. Chỉ tải bài có quyền truy cập và tuân thủ điều kiện của tòa soạn.

    python -m pip install -r requirements.txt
    python -X utf8 reproduce.py

Kết quả dựng lại ở pipeline/CinemaLink. Tệp changed.txt liệt kê các trang đổi nội dung hoặc không tải được. Khi thiếu nhiều trang, các chỉ số thay đổi hoặc không thể tính. Thư mục raw lưu cache cục bộ. Không đăng lại toàn văn. manifest.jsonl chứa URL và hàm băm nội dung đã chuẩn hóa. Tên phim và chuỗi thể loại của The Times of India lấy từ trang mục lục để đối chiếu.

collect.py có ba chế độ khám phá URL là toi, ie và g. picked.json ghi các bài tìm bổ sung về Hollywood, châu Á, các hãng, Oscar và diễn viên Việt Nam. selected.txt khóa tập URL. Chương trình parse.py lấy nội dung và vai trò, osc.py đọc danh sách đề cử, prose.py đọc cụm vai trò trong câu. reviewed.tsv ghi các dòng được đối chiếu theo từng bài, với mã nguồn ở cột đầu và cụm làm căn cứ ở cột cuối. graph.py dựng bảng cạnh, tính PageRank có hướng và Leiden trên mạng vô hướng. audit.py so sánh các quan hệ trích xuất theo quy tắc với tập quan hệ sau rà soát. analyse.py tính chỉ số mạng bạn diễn và so với siêu dữ liệu.

Kết quả trong results/scores.csv là đối chiếu nội bộ cùng nguồn. PERSON so tên người trong các vai diễn viên và đạo diễn theo từng bài. ALL so tên người và vai trò trong bài, trước bước đổi nhãn phim hoạt hình và gộp giữa các bài. Mẫu sample.csv dành cho kiểm tra bổ sung. Không dùng kết quả này như chứng nhận độc lập cho toàn đồ thị.

Tệp data/evidence.csv.gz chứa thông tin vai trò đã rút gọn hoặc đoạn dẫn ngắn. credits là vai trò ở phần Cast & Crew, text là dòng ghi đoàn phim trong bài The Indian Express, prose là quy tắc trong câu, release là lịch phát hành, oscars là kết quả theo hạng mục, reviewed là đối chiếu bổ sung có chọn lọc. Bộ kiểm thử chatbot có các tình huống đã dùng để sửa lỗi trong quá trình phát triển.
