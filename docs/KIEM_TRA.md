# CinemaLink · Kiểm tra ngày 20/12/2026

## Dữ liệu và định danh

- Đối chiếu danh mục 5.006 bài với mã kiểm tra trong manifest. Thử tải một bài ở mỗi báo, bốn bài khớp. Bài mẫu của The Times of India không truy cập được hoặc nội dung đã thay đổi. Các phép tính dưới đây dùng dữ liệu đã lưu.
- Từ dữ liệu trước khi hợp nhất, chạy lại identity/resolve.py và identity/audit_clean.py. Các bảng nút, quan hệ, bằng chứng sau giải nén, PageRank và cộng đồng trùng với bản phân tích. Có 226 trường hợp gộp dựa trên cùng tác phẩm và 47 trường hợp dựa trên tên và ngữ cảnh.
- Neo4j Community 5.26.0 trên Linux, Java 21. Đối chiếu 11.718 nút, 17.091 cạnh thuộc 17 loại và 19.817 bằng chứng với CSV. Khi kiểm tra đường đi, URL và trích đoạn phải thuộc cùng một bản ghi trên đúng cạnh.
- Đánh giá nội bộ trên mẫu 141 cạnh trước hợp nhất có 132 trường hợp khớp, 2 khác nhãn và 7 chưa đủ căn cứ. Mẫu này chưa xác nhận độ chính xác độc lập của đồ thị cuối.

## Phân tích mạng

Chạy `python -m analysis.check_sources_impact` để tính lại ảnh hưởng của từng báo. Mẫu số cố định gồm mọi cặp trong tập 6.614 diễn viên. Tỷ lệ cặp có đường nối là 81,62%. Khi bỏ The Times of India, tỷ lệ còn 23,26%. Khi bỏ The Indian Express, tỷ lệ còn 41,43%. Kết quả phụ thuộc mạnh vào phạm vi đưa tin của hai nguồn này.

## Kiểm thử truy vấn

CSV đạt 46/46 câu chính, 9/9 câu mở rộng và 100/100 cặp đối chiếu đường đi. Trong 100 cặp có 76 cặp nối được và 24 cặp không có đường nối. Trình duyệt Chromium được kiểm tra ở chiều rộng 1.366 và 390 px. Chưa chạy trình khởi động Windows với Docker Desktop.

## Phân tích trên đồ thị gốc và mạng bạn diễn

Tính PageRank trên đồ thị gốc, Netflix đứng đầu. Phân hoạch Leiden được chọn có 249 nhóm, modularity 0,803154. Louvain đối chứng có 227 nhóm. Qua 10 lần chạy mỗi phương pháp, modularity trung bình của Leiden là 0,800403 và Louvain là 0,777797.

Mạng bạn diễn có 35.026 cặp, 157 thành phần liên thông. Thành phần lớn nhất có 5.975 diễn viên và khoảng cách trung bình 5,0601. Hệ số phân cụm trung bình là 0,7720. Trên 10 mạng đối chứng giữ nguyên bậc, hai đại lượng tương ứng là 3,5201 và 0,00924.

## Neo4j và Qwen3-4B

Lần chạy này giới hạn hai luồng CPU cho cả đọc đầu vào và sinh câu trả lời. Thời gian trong nhật ký phụ thuộc máy chạy. Các số đo trên bốn luồng của ngày 19/12 được giữ riêng để đối chiếu.

Cả 30 lượt cạnh thuộc bốn ví dụ đều khớp cặp URL và trích đoạn trong Neo4j. Hai truy vấn đường ngắn nhất không chỉ định người đi qua khớp với 8 và 12 cạnh ACTED_IN. Ví dụ có chỉ định Gemma Chan được kiểm tra theo các cạnh đi qua người này.

Khi nhận cả chuỗi, Qwen3-4B trả về tên người xuất phát ở cả ba ví dụ. Khi nhận từng cặp danh sách, mô hình tìm đúng 11/11 lượt người trung gian. Cả 14 chặng đều chỉ có một phim chung trong tập ứng viên. Chương trình kiểm tra trực tiếp mã phim ở những chặng này và không tính chúng vào điểm của mô hình.

Neo4j kết hợp Qwen3-4B đạt 46/46 câu chính và 9/9 câu mở rộng. Phép thử đảo thứ tự diễn viên đạt 50/50. Các ví dụ này kiểm tra thao tác tìm tên chung trong hai danh sách ngắn.

## Tra cứu hồ sơ

Kiểm tra trên Chromium ở hai kích thước với CSV và Neo4j. Các thao tác gồm hỏi phim chung, tra Netflix và Ngô Thanh Vân, xem PageRank, mở đồ thị bạn diễn và phân biệt các phim cùng tên Beast. Khi tra cứu, kết quả của yêu cầu trước có thể trả về sau khi người dùng đã gõ tên mới. Giao diện bỏ qua phản hồi cũ để giữ nguyên tên đang nhập.

Để kiểm tra riêng tình huống này, mở ứng dụng tại cổng 8765. Trong môi trường kiểm thử có Playwright và Chromium, chạy `python -m tests.check_search`. Nhật ký lưu trong `results/20261220`.

---

# CinemaLink · Kiểm thử Qwen3-4B ngày 19/12/2026

Chạy trên Linux, CPU 4 luồng, Python 3.12, llama-cpp-python 0.3.38, Neo4j Community 5.26.0 chạy trực tiếp với Java 21. Mô hình Qwen3-4B Q4_K_M, 2.497.280.256 byte, cửa sổ 8.192 token, nhiệt độ 0, chế độ không suy nghĩ dài. Chưa chạy trình khởi động PowerShell trên Windows.

## Hệ thống

- CSV và Neo4j đều đạt 46/46 câu có sẵn. Cả 9 câu mở rộng được thử bằng CSV và qua API live. Câu tổng quan cộng đồng dùng quy tắc truy vấn bảng đã tính, không dùng mô hình sinh số.
- 100/100 cặp đường đi trong bài đối chiếu CSV khớp bộ tìm đường độc lập, gồm cả trường hợp không có đường đi. 30 lượt cạnh của bốn ví dụ live khớp URL và đoạn bằng chứng trong Neo4j. Không chấm lại nội dung báo.
- Neo4j có 11.718 nút, 17.091 cạnh, 17 quan hệ, 19.817 bằng chứng. Chạy lại phân tích 30 lần chia nhóm và 10 đối chứng thế giới nhỏ. Phân hoạch Leiden 249 nhóm và PageRank không phụ thuộc mô hình ngôn ngữ.
- Chạy Chromium ở 1366 và 390 px, thử gửi câu hỏi, tìm Netflix, mở hồ sơ và tra phim Beast. Xem results/ui3.log và results/api3.log. Các tệp tests_csv.txt, live3.log và hop3.log lưu lần chạy riêng.

## Kiểm tra suy luận

| Bài thử | Qwen2.5-0.5B | Qwen3-4B |
|---|---:|---:|
| Tìm người nối hai phim đầu khi đưa nguyên chuỗi | 1/3 | 0/3 |
| Chỉ đưa hai danh sách của từng chặng | 10/11 | 11/11 |
| Đảo vị trí tên trong 50 cặp danh sách | 36/50 | 50/50 |
| Giây trung bình mỗi cặp trong 50 ví dụ | 0.272 | 1.197 |

Hai mô hình cùng nhận 50 ví dụ từ đồ thị, seed 141, mỗi phim lấy hai diễn viên, mỗi cặp chỉ có một tên chung. So khớp nguyên chuỗi sau khi bỏ khoảng trắng ở hai đầu. Đo thời gian gọi mô hình, không tính nạp tệp. Bản 0.5B dùng mẫu chat cũ, bản 4B dùng ChatML tắt suy nghĩ dài. Đây là so sánh hai cấu hình. Ba đường đi và 11 chặng dùng nhật ký cũ cho bản 0.5B, bộ 50 chạy mới cả hai. Không suy rộng thành độ chính xác đồ thị hoặc toàn chatbot.

BFS tìm đường từ ACTED_IN của Neo4j. Qwen3 kiểm tra từng tên giao nhau giữa hai cặp diễn viên và trả trạng thái đối chiếu. Đường đi hiển thị luôn theo đồ thị. Với câu hỏi phim chung, Qwen3 chọn trong tối đa 6 đường có chứng cứ. 14 lượt chọn phim trong tests/hop_check.py đều chỉ có một lựa chọn và được cho trước tên đích, không dùng để đánh giá năng lực mô hình.

## Chạy lại

Trong môi trường Python đã cài requirements-live.txt và cấu hình NEO4J_URI, NEO4J_PASSWORD, sau khi đã nạp Neo4j và có trọng số, chạy lần lượt python run_tests.py --live, python -m tests.live_check, python -m tests.hop_check và python -m tests.bench_bridges. Để đối chiếu bản cũ, đặt thêm Qwen2.5-0.5B-Instruct Q4_K_M tại models/qwen.gguf và chạy python -m tests.bench_bridges --old. Tệp cũ không cần cho ứng dụng. Chi tiết mạng trong KET_QUA.md.
