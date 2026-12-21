# CinemaLink · Qwen3-4B

CinemaLink trả lời câu hỏi điện ảnh bằng tiếng Việt và hiển thị đường đi, nguồn báo, hồ sơ, PageRank trên đồ thị gốc và cộng đồng Leiden. Louvain được giữ để đối chiếu.

## Chạy Neo4j và Qwen3 trên Windows

Cài Python 3.12 x64, Docker Desktop và bật Docker. Giải nén ZIP, mở PowerShell trong thư mục chứa app.py và chạy

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\Start_GraphRAG.ps1"
```

Lần đầu cần Internet để tải Neo4j, các thư viện và Qwen3-4B-Q4_K_M.gguf (2,50 GB). Bộ khởi chạy kiểm tra SHA-256. Tệp qwen.gguf cũ không được chọn. Dữ liệu Neo4j nằm trong volume `cinemalink-neo4j-data`. Giữ tệp `.env.local` để truy cập lại cơ sở dữ liệu. Nếu một phiên bản khác đang chạy trên cùng cổng, hãy dừng phiên bản đó trước khi khởi động. Không đưa mật khẩu lên GitHub.

Mở http://127.0.0.1:8765 và kiểm tra nhãn Neo4j + Qwen3-4B. Thử “Ngô Thanh Vân và Gareth Edwards có liên hệ gì qua The Creator?”. Trang tra cứu nằm ở http://127.0.0.1:8765/explore.

## Chạy nhanh bằng CSV

```powershell
py -3.12 app.py --open
```

Chế độ này không gọi Qwen hoặc Neo4j. Xem KIEM_TRA.md để đối chiếu kết quả.

## Mạng quan hệ trong khung chat

Nhập tên như “Ngô Thanh Vân” hoặc “The Creator” để mở mạng bên phải. Khi hỏi về phim chung hoặc đường nối, chọn **Theo câu trả lời** để xem các cạnh được dùng, hoặc **Quan hệ trực tiếp** để xem thêm các kết nối của nút đang chọn. Trên điện thoại, nhấn **Xem mạng quan hệ** bên dưới câu trả lời.

Chọn nút để xem chỉ số, mở mạng của thực thể đó hoặc đặt chủ đề cho câu hỏi tiếp theo. Chọn số trên cạnh để đọc nguồn. Ký hiệu ×2 cho biết hai thực thể có hai quan hệ khác nhau.

### Điều khiển đồ thị 3D

Kéo để xoay, dùng con lăn hoặc hai ngón tay để thu phóng từ 35% đến 500%. Giữ Shift khi kéo hoặc di chuyển hai ngón tay để dịch khung nhìn. Nút ↺ đưa đồ thị về vị trí ban đầu, nút ⛶ mở rộng vùng xem. Khi đồ thị có tiêu điểm, có thể dùng phím mũi tên, +, - và Home.

Chế độ 3D hiển thị toàn bộ các nút liên quan trực tiếp đến thực thể đã chọn hoặc đường đi của câu trả lời. Khi nhãn chồng nhau, một số tên sẽ ẩn. Di chuột lên nút, chọn nút hoặc phóng to để xem. Vị trí trong không gian dùng để sắp xếp hình, không biểu thị độ mạnh của quan hệ. Chế độ 2D chia trang cho những mạng có nhiều nút.
