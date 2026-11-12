# Dàn ý báo cáo

Báo cáo cần có ít nhất 10 trang. Nên điền số liệu sau khi chạy lại pipeline và ghi rõ các giới hạn của đồ thị.

## 1. Thành viên và phân công

Nêu tên thành viên, phần việc và sản phẩm mỗi người phụ trách. Nếu làm cá nhân, ghi rõ những phần đã tự thực hiện.

## 2. Phạm vi và cách biểu diễn mạng

- Giới thiệu phạm vi ngành phim ảnh, nguồn báo tiếng Anh/tiếng Việt và khoảng thời gian của bài được thu thập.
- Giải thích các loại nút: PERSON, FILM, STUDIO, PLATFORM, AGENCY, AWARD, FRANCHISE.
- Chọn một số quan hệ trong `config/ontology.yaml` để mô tả; ghi tên, chiều quan hệ, ý nghĩa và một ví dụ có câu bằng chứng.
- Nêu tiêu chí giữ nút/cạnh và lý do không đưa nút cô lập vào đồ thị.
- Thêm sơ đồ ontology nếu cần.

## 3. Công nghệ sử dụng

Mô tả vai trò của Python, crawl4ai, các thư viện tiền xử lý, bộ luật trích xuất, NetworkX và ArangoDB Community. Phần phân tích mạng hiện chạy từ CSV bằng NetworkX; ArangoDB dùng để lưu và truy vấn đồ thị. Pipeline hiện không dùng LLM, Neo4j hay GDS; nếu nhắc đến các công nghệ này thì cần ghi rõ đó là phương án chưa sử dụng.

## 4. Thu thập và tiền xử lý

- Liệt kê các nguồn báo và số bài lấy được từ `data/processed/preprocess_stats.json`.
- Mô tả cách phát hiện URL, tải bài và các giới hạn như robots.txt, thời gian chờ, paywall hoặc lỗi tải.
- Trình bày các bước làm sạch, lọc ngôn ngữ/chủ đề và loại bài trùng trong `src/preprocess.py`.
- Có thể dùng bảng số liệu trước/sau lọc hoặc một ví dụ văn bản trước/sau xử lý.

## 5. Trích xuất quan hệ và tạo đồ thị

- Giải thích các mẫu câu và alias trong `src/extract.py` và `config/aliases.yaml`.
- Mô tả các kiểm tra và hợp nhất thực thể trong `src/build_graph.py`; dùng `data/graph/build_report.json` để nêu số quan hệ bị loại.
- Đưa ví dụ từ câu báo đến quan hệ trong CSV, kèm URL và bằng chứng.
- Nêu giới hạn của luật: chỉ khớp một số cách diễn đạt, có thể bỏ sót quan hệ hoặc nhầm thực thể.

## 6. Lưu đồ thị

Mô tả database `film_kg`, vertex collection `entities`, edge collection `relations` và các thuộc tính được nạp bởi `src/load_arangodb.py`. Có thể thêm ảnh giao diện hoặc ví dụ truy vấn AQL nếu đã tự thực hiện.

## 7. Thống kê và đánh giá

- Dùng `data/graph/build_report.json`, `report/stats.json` và các hình trong `report/figures/` để trình bày số nút, cạnh, loại quan hệ, phân bố bậc và thành phần liên thông.
- Nhận xét các nút có tên hoặc loại đáng ngờ trước khi diễn giải kết quả; thống kê tự động không đảm bảo dữ liệu sạch.
- Nếu đã gán nhãn mẫu bằng `src/eval_sample.py`, báo cáo số mẫu, precision và một vài lỗi tiêu biểu. Nếu chưa gán nhãn, ghi rõ chưa đo được precision; không suy ra độ chính xác từ số lượng cạnh.

## 8. Kết luận

Tóm tắt phần đã làm, các chỉ tiêu đã đạt/chưa đạt và việc cần cải thiện. Số liệu hiện tại là 1.067 nút, 2.707 cạnh và 10 loại quan hệ; chưa đạt mốc 2.000 nút/5.000 cạnh và chưa có kết quả xác nhận precision 90%.

## 9. Mã nguồn

Đưa liên kết repository và hướng dẫn chạy. Không đưa toàn văn bài báo hoặc thông tin đăng nhập cơ sở dữ liệu vào Git.

## Phụ lục

Có thể bổ sung ontology, một số luật trích xuất, ví dụ cạnh kèm bằng chứng, truy vấn AQL và các biểu đồ.
