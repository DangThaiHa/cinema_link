# Mạng lưới ngành công nghiệp điện ảnh

Đây là dự án xây dựng mạng lưới người và tổ chức trong ngành phim ảnh từ các bài báo tiếng Anh và tiếng Việt. Dự án dùng Python để thu thập, xử lý bài báo và trích xuất quan hệ; dữ liệu đồ thị được lưu trong ArangoDB Community chạy trên máy cá nhân.

## Các bước xử lý

| Tệp | Chức năng | Kết quả chính |
|---|---|---|
| `src/crawl.py` | Tìm URL và tải bài báo | `data/raw/articles.jsonl` |
| `src/preprocess.py` | Làm sạch, lọc và loại bài trùng | `data/processed/docs.jsonl` |
| `src/extract.py` | Trích xuất quan hệ bằng luật | `data/extracted/extractions.jsonl` |
| `src/build_graph.py` | Kiểm tra quan hệ, hợp nhất thực thể và tạo đồ thị | `data/graph/nodes.csv`, `edges.csv` |
| `src/load_arangodb.py` | Nạp CSV vào ArangoDB | Database `film_kg` |
| `src/stats.py` | Tính thống kê và vẽ biểu đồ | `report/stats.json`, `report/figures/` |
| `src/eval_sample.py` | Tạo mẫu để đánh giá thủ công | `data/graph/eval_sample.csv` |

Ontology trong `config/ontology.yaml` định nghĩa 7 loại nút và 15 loại quan hệ có thể dùng. Đồ thị hiện có dữ liệu cho 6 loại nút và 10 loại quan hệ. Mỗi cạnh lưu câu bằng chứng, URL nguồn, ngày và các thuộc tính trích xuất được.

## Cài đặt và chạy

Các lệnh dưới đây dùng PowerShell trên Windows. Tại thư mục dự án, cài thư viện Python:

```powershell
python -m pip install -r requirements.txt
```

Nếu cần thu thập bài mới, cài trình duyệt cho crawl4ai:

```powershell
crawl4ai-setup
```

### Chạy ArangoDB

Đặt mật khẩu local trước khi khởi động container. Khi chạy lại trên thư mục dữ liệu đã có, cần dùng lại mật khẩu đã đặt lúc tạo database:

```powershell
$env:ARANGO_ROOT_PASSWORD = "mat-khau-local-cua-ban"
docker compose -f docker-compose.arangodb.yml up -d
```

Giao diện ArangoDB ở `http://localhost:8530`, tài khoản mặc định là `root`.

### Thu thập bài báo

```powershell
python src/crawl.py discover
python src/crawl.py fetch --limit 60
python src/crawl.py fetch --limit 8000 --concurrency 6
```

Nên thử với số lượng nhỏ trước để kiểm tra các nguồn. Có thể chạy lại lệnh `fetch`; URL đã tải sẽ được bỏ qua. Script đọc sitemap và trang chuyên mục theo `config/seeds.yaml`, kiểm tra `robots.txt` và mặc định chờ ít nhất 1,5 giây giữa các request cùng domain.

### Xử lý dữ liệu và tạo đồ thị

```powershell
python src/preprocess.py
python src/extract.py --limit 20
python src/extract.py
python src/build_graph.py
```

Sau khi chỉnh luật trích xuất, chạy lại toàn bộ kết quả bằng:

```powershell
python src/extract.py --reset
python src/build_graph.py
```

### Nạp dữ liệu và thống kê

```powershell
python src/load_arangodb.py --wipe
python src/stats.py
```

`--wipe` xóa dữ liệu trong hai collection `entities` và `relations` của database `film_kg` trước khi nạp lại. Chỉ dùng khi muốn thay dữ liệu đồ thị hiện tại. Script đọc `nodes.csv` và `edges.csv`, rồi tạo named graph `film_kg`.

### Đánh giá mẫu

Tạo mẫu cạnh, điền cột `label` bằng `1` nếu quan hệ đúng theo bằng chứng và bài báo, hoặc `0` nếu sai. Sau đó tính precision:

```powershell
python src/eval_sample.py sample --n 300
python src/eval_sample.py score
```

## Cách trích xuất và giới hạn

`src/extract.py` dùng các mẫu câu và danh sách alias viết sẵn; không gọi API, không tải mô hình và không cần GPU. Cách này ít tốn tài nguyên, nhưng chỉ nhận ra những cách diễn đạt nằm trong luật nên có thể bỏ sót quan hệ hoặc nhận sai tên. Cần kiểm tra mẫu đầu ra và điều chỉnh luật khi cần.

`CO_MENTIONED_WITH` chỉ cho biết hai người cùng được nhắc trong một câu; không có nghĩa họ đã hợp tác. `CO_STARRED_WITH` được tạo từ những người có quan hệ `STARRED_IN` với cùng phim và cùng câu chứng cứ. Hai loại cạnh này cần được phân biệt với các quan hệ nghề nghiệp được bài báo nêu trực tiếp.

Số liệu hiện tại không đủ để kết luận độ chính xác đạt 90%. Muốn đánh giá precision cần gán nhãn thủ công cho mẫu cạnh bằng bước trên.

## Kết quả hiện tại

Ở lần chạy gần nhất, có 7.927 bài báo đã tải, 6.860 bài đã tiền xử lý và 6.276 bài có trong kết quả trích xuất. Các tệp CSV hiện tại được dựng từ những bài đã trích xuất và có **1.715 nút, 4.995 cạnh, thuộc 11 loại quan hệ**. Hai loại cạnh nhiều nhất là `CO_MENTIONED_WITH` (1.952) và `CO_STARRED_WITH` (1.732); đây là quan hệ đồng được nhắc đến hoặc cùng có bằng chứng về dàn diễn viên, không mặc nhiên xác nhận quan hệ nghề nghiệp. Có 119 cạnh được hỗ trợ bởi ít nhất hai bài. Thống kê chi tiết nằm trong `data/graph/build_report.json` và `report/stats.json`.

Đồ thị đã gần đạt 5.000 cạnh nhưng vẫn chưa đạt 2.000 nút. Đây là số liệu ban đầu; một số thực thể cần được rà soát thủ công và chưa có kết quả đo precision trên mẫu đã gán nhãn. CSV mới nhất chưa được nạp lại vào ArangoDB vì Docker Desktop không chạy trong lần cập nhật này.

## Kiểm thử

```powershell
python -m unittest discover -s tests -p "test_*.py"
```

Các kiểm thử hiện tập trung vào luật trích xuất và chuyển đổi dữ liệu cho ArangoDB. Chúng không thay thế việc kiểm tra độ chính xác trên bài báo thật.

## Lưu ý về dữ liệu

`data/raw/` bị loại khỏi Git vì chứa nội dung bài báo tải về. Khi chia sẻ dự án, chỉ nên đưa lên những dữ liệu cần thiết như mã nguồn, cấu hình, URL và các câu bằng chứng theo yêu cầu của môn học. Việc tuân thủ `robots.txt` không tự động đồng nghĩa với quyền đăng lại nội dung bài báo.
