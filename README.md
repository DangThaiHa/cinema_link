# CinemaLink

## Giới thiệu dự án

CinemaLink là ứng dụng web giúp người dùng tra cứu mối liên hệ giữa diễn viên, đạo diễn, tác phẩm và hãng phim. Dự án sử dụng dữ liệu từ các bài báo để xây dựng đồ thị tri thức điện ảnh. Trên đồ thị, mỗi nút đại diện cho một thực thể và mỗi cạnh mô tả một quan hệ cụ thể, chẳng hạn như diễn xuất, đạo diễn hoặc phát hành phim.

Người dùng có thể đặt câu hỏi bằng tiếng Việt, chẳng hạn *“Ngô Thanh Vân và Gareth Edwards có liên hệ gì qua The Creator?”* Chatbot hiển thị vai trò của từng người trong phim cùng sơ đồ minh họa bên cạnh câu trả lời.

## Cấu trúc dự án

| Thư mục hoặc tệp | Vai trò |
| --- | --- |
| [pipeline/](pipeline/) | Thu thập bài báo, tách nội dung và trích xuất quan hệ. |
| [resolve.py](resolve.py), [names.csv](names.csv), [merges.csv](merges.csv) | Đối chiếu tên và hợp nhất các hồ sơ của cùng một thực thể. |
| [data/](data/) | Lưu thông tin bài báo, tên thay thế, các cạnh, đoạn trích, điểm PageRank và cộng đồng. |
| [import_neo4j.py](import_neo4j.py) | Nhập dữ liệu đồ thị vào Neo4j. |
| [sna/](sna/), [smallworld.py](smallworld.py) | Phân tích cấu trúc mạng, phát hiện cộng đồng và khảo sát tính chất thế giới nhỏ. |
| [app.py](app.py) | Chạy máy chủ web và cung cấp API cho giao diện. |
| [engine.py](engine.py), [qwen3.py](qwen3.py) | Xử lý câu hỏi, truy vấn đồ thị, tìm đường và kết nối với Qwen3-4B. |
| [profiles.py](profiles.py) | Tìm kiếm thực thể, tổng hợp hồ sơ và lấy các quan hệ trực tiếp. |
| [index.html](index.html), [chat.js](chat.js) | Hiển thị giao diện trò chuyện. |
| [explore.html](explore.html), [explore.js](explore.js) | Hiển thị trang tra cứu hồ sơ và bảng xếp hạng. |
| [network.js](network.js), [orbit.js](orbit.js), [network.css](network.css) | Vẽ đồ thị tương tác ở chế độ 2D và 3D. |
| [run_tests.py](run_tests.py) | Chạy các bài kiểm tra dữ liệu, truy vấn và chức năng tìm đường. |

## Chức năng chính

- **Tra cứu hồ sơ.** Tìm người hoặc phim theo tên và các cách viết khác nhau. Khi có nhiều hồ sơ trùng tên, người dùng có thể xem tác phẩm liên quan để chọn đúng đối tượng.
- **Hỏi đáp bằng tiếng Việt.** Chatbot GraphRAG truy xuất các quan hệ trên đồ thị để trả lời câu hỏi về dàn diễn viên, vai trò trong phim và những người từng hợp tác.
- **Tìm đường giữa các diễn viên.** Thuật toán tìm kiếm theo chiều rộng (BFS) tìm đường ngắn nhất qua các phim và bạn diễn. Người dùng có thể chỉ định một diễn viên trung gian.
- **Khám phá đồ thị.** Chuyển giữa các quan hệ trong câu trả lời và toàn bộ quan hệ trực tiếp của một nút. Người dùng có thể xoay, thu phóng và chọn nút để xem hồ sơ.
- **Đối chiếu thông tin.** Chọn một cạnh để đọc đoạn trích và mở bài báo gốc.
- **Phân tích mạng.** Xếp hạng thực thể bằng PageRank, phát hiện cộng đồng bằng Leiden, so sánh với Louvain và xác định phần lõi của mạng bằng k-core.
