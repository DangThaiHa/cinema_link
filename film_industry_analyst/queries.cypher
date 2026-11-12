// Truy vấn tham khảo cho Neo4j Browser; không dùng với ArangoDB hiện tại.

// 1. Số cạnh theo loại quan hệ
MATCH ()-[r]->() RETURN type(r) AS relation, count(r) AS n ORDER BY n DESC;

// 2. Diễn viên bị thay thế do bê bối
MATCH (a:Person)-[r:REPLACED_BY]->(b:Person)
WHERE r.scandal = true
RETURN a.name AS bi_thay_the, b.name AS thay_the_boi, r.film AS phim, r.reason AS ly_do, r.sources[0] AS nguon
LIMIT 25;

// 3. Hãng / nền tảng ký hợp đồng với nhiều ngôi sao nhất
MATCH (p:Person)-[r:SIGNED_WITH]->(s)
RETURN s.name AS hang, labels(s) AS loai, count(DISTINCT p) AS so_nguoi
ORDER BY so_nguoi DESC LIMIT 10;

// 4. Các cặp phim cạnh tranh phòng vé (cạnh vô hướng)
MATCH (f1:Film)-[r:BOX_OFFICE_RIVAL]-(f2:Film)
WHERE f1.id < f2.id
RETURN f1.name, f2.name, r.n_docs AS so_bai, r.first_date AS tu_ngay
ORDER BY so_bai DESC LIMIT 25;

// 5. Giải thưởng / liên hoan phim có nhiều người & phim đoạt giải nhất
MATCH (x)-[r:WON_AWARD]->(a:Award)
RETURN a.name AS giai, count(x) AS so_lan, collect(DISTINCT x.name)[..5] AS vi_du
ORDER BY so_lan DESC LIMIT 10;

// 6. Đạo diễn làm việc nhiều nhất với từng hãng
MATCH (d:Person)-[:DIRECTED]->(f:Film)-[:PRODUCED_BY]->(s)
RETURN s.name AS hang, d.name AS dao_dien, count(f) AS so_phim
ORDER BY so_phim DESC LIMIT 20;

// 7. Cặp diễn viên đóng chung nhiều phim nhất
MATCH (a:Person)-[:STARRED_IN]->(f:Film)<-[:STARRED_IN]-(b:Person)
WHERE a.id < b.id
RETURN a.name, b.name, count(f) AS so_phim, collect(f.name)[..4] AS phim
ORDER BY so_phim DESC LIMIT 20;

// 8. Đường đi ngắn nhất giữa 2 người (đổi tên cho phù hợp dữ liệu của bạn)
MATCH (a:Person {name: "Song Joong-ki"}), (b:Person {name: "Tom Holland"})
MATCH p = shortestPath((a)-[*..6]-(b))
RETURN p;

// 9. Ego-network của một hãng phim
MATCH (s:Studio {name: "Marvel Studios"})-[*1..2]-(x) RETURN s, x LIMIT 150;

// ===== Graph Data Science (đã bật plugin trong docker-compose) =====
CALL gds.graph.project('kg', 'Entity', {ALL: {type: '*', orientation: 'UNDIRECTED'}});

// 10. PageRank toàn mạng
CALL gds.pageRank.stream('kg') YIELD nodeId, score
RETURN gds.util.asNode(nodeId).name AS name, gds.util.asNode(nodeId).type AS type, round(score, 4) AS pagerank
ORDER BY pagerank DESC LIMIT 20;

// 11. Phát hiện cộng đồng (Louvain)
CALL gds.louvain.stream('kg') YIELD nodeId, communityId
WITH communityId, collect(gds.util.asNode(nodeId).name) AS members
RETURN communityId, size(members) AS size, members[..8] AS sample
ORDER BY size DESC LIMIT 10;

// 12. Betweenness (người/hãng "cầu nối")
CALL gds.betweenness.stream('kg') YIELD nodeId, score
RETURN gds.util.asNode(nodeId).name AS name, gds.util.asNode(nodeId).type AS type, round(score, 1) AS bc
ORDER BY bc DESC LIMIT 15;
