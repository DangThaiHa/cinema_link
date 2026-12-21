# Kiểm định theo cặp thực thể

Tệp pipeline/business.tsv chứa các quan hệ kinh doanh được chọn từ bài báo với sự hỗ trợ của mô hình ngôn ngữ. Mỗi dòng ghi URL, chủ thể, loại quan hệ, đối tượng, cụm từ làm căn cứ và phạm vi. Hai tin cùng nói về một bộ ba được gộp thành một cạnh và giữ cả hai nguồn.

Gửi riêng A.csv và B.csv trong gói phiếu cùng Huong_dan.txt cho hai người chưa xem đáp án. Sau khi nhận, đặt vào results, chạy python compare_reviews.py. Kappa tính trên toàn bộ tập nhãn kèm chiều ở mỗi dòng, bỏ chiều cho quan hệ đối xứng. Đối chiếu các dòng bất đồng, thống nhất một bản đầy đủ tên final.csv, chạy python score_reviews.py final.csv. Xem final_summary.csv và final_scored.csv trong results. Đừng ghi đè mẫu bằng dự đoán.

Mẫu cố định seed 17122026. Chọn ngẫu nhiên không hoàn lại trong từng loại, rồi chọn một URL cho mỗi cạnh. Đây là kiểm định nhãn và chiều khi đã biết hai đầu, không đo số cạnh thiếu, nhận diện thực thể từ văn bản trắng hay độ chính xác giải quyết trùng tên. Để đo recall, gán nhãn tất cả quan hệ ở một tập bài giữ riêng, kể cả bài không sinh cạnh, rồi so khớp bộ ba theo URL. Không tính recall từ phiếu này.

Tệp results/review_labels.csv lưu nhãn do mô hình đề xuất sau khi đọc tiêu đề, đoạn dẫn và cặp thực thể đã đảo thứ tự. Mô hình từng tham gia chọn quan hệ bổ sung nên lượt đối chiếu này không độc lập. Mẫu gồm 141 cạnh trước khi hợp nhất mã thực thể. Có 132 trường hợp khớp, 7 trường hợp chưa rõ và 2 trường hợp khác nhãn. Dòng 44 cần phân biệt đề cử với đoạt giải. Dòng 117 cần kiểm tra chiều quan hệ. Tỷ lệ 93,62% chỉ mô tả mẫu này.
