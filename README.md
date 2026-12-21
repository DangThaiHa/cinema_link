# CinemaLink

## Giới thiệu dự án

CinemaLink là ứng dụng web giúp người dùng tra cứu mối liên hệ giữa diễn viên, đạo diễn, tác phẩm và hãng phim. Dự án sử dụng dữ liệu từ các bài báo để xây dựng đồ thị tri thức điện ảnh. Trên đồ thị, mỗi nút đại diện cho một thực thể và mỗi cạnh mô tả một quan hệ cụ thể, chẳng hạn như diễn xuất, đạo diễn hoặc phát hành phim.

Người dùng có thể đặt câu hỏi bằng tiếng Việt, chẳng hạn *“Ngô Thanh Vân và Gareth Edwards có liên hệ gì qua The Creator?”* Chatbot hiển thị vai trò của từng người trong phim cùng sơ đồ minh họa bên cạnh câu trả lời.

## Cấu trúc dự án

| Thư mục hoặc tệp | Vai trò |
| --- | --- |
| [frontend/](frontend/) | Giao diện trò chuyện, trang tra cứu hồ sơ và đồ thị tương tác 2D, 3D. |
| [backend/](backend/) | Xử lý câu hỏi, tìm đường bằng BFS, tổng hợp hồ sơ và kết nối với Neo4j, Qwen3-4B. |
| [pipeline/](pipeline/) | Thu thập bài báo, tách nội dung và trích xuất quan hệ. |
| [identity/](identity/) | Chuẩn hóa tên, phân biệt các phim trùng tên và gộp hồ sơ trùng lặp. |
| [analysis/](analysis/) | Tính các chỉ số mạng, phát hiện cộng đồng và phân tích tính chất thế giới nhỏ. |
| [data/](data/), [raw_identity/](raw_identity/) | Dữ liệu đồ thị dùng cho ứng dụng và dữ liệu trước khi hợp nhất thực thể. |
| [comparison/](comparison/), [results/](results/) | Các bảng đối chiếu và nhật ký thực nghiệm. |
| [tests/](tests/) | Kiểm tra dữ liệu, câu trả lời, hồ sơ và đường đi giữa các diễn viên. |
| [docs/](docs/), [preview/](preview/) | Tài liệu kỹ thuật và ảnh giao diện. |
| [app.py](app.py) | Khởi động máy chủ web và cung cấp API cho giao diện. |
| [Start_GraphRAG.ps1](Start_GraphRAG.ps1), [compose.yaml](compose.yaml) | Khởi động ứng dụng với Neo4j và Qwen3-4B trên Windows. |
| [run_tests.py](run_tests.py) | Chạy bộ kiểm thử của dự án. |

## Chức năng chính

- **Tra cứu hồ sơ.** Tìm người hoặc phim theo tên và các cách viết khác nhau. Khi có nhiều hồ sơ trùng tên, người dùng có thể xem tác phẩm liên quan để chọn đúng đối tượng.
- **Hỏi đáp bằng tiếng Việt.** Chatbot GraphRAG truy xuất các quan hệ trên đồ thị để trả lời câu hỏi về dàn diễn viên, vai trò trong phim và những người từng hợp tác.
- **Tìm đường giữa các diễn viên.** Thuật toán tìm kiếm theo chiều rộng (BFS) tìm đường ngắn nhất qua các phim và bạn diễn. Người dùng có thể chỉ định một diễn viên trung gian.
- **Khám phá đồ thị.** Chuyển giữa các quan hệ trong câu trả lời và toàn bộ quan hệ trực tiếp của một nút. Người dùng có thể xoay, thu phóng và chọn nút để xem hồ sơ.
- **Đối chiếu thông tin.** Chọn một cạnh để đọc đoạn trích và mở bài báo gốc.
- **Phân tích mạng.** Xếp hạng thực thể bằng PageRank, phát hiện cộng đồng bằng Leiden, so sánh với Louvain và xác định phần lõi của mạng bằng k-core.
