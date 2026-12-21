import csv
from difflib import get_close_matches
import gzip
import re
import unicodedata
from collections import defaultdict, deque
from pathlib import Path
from functools import cached_property

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
ROLE = {"ACTED_IN": "Diễn viên", "DIRECTED": "Đạo diễn", "WROTE_SCREENPLAY": "Biên kịch",
        "PRODUCED": "Nhà sản xuất", "EXEC_PRODUCED": "Giám đốc sản xuất", "VOICED_IN": "Lồng tiếng"}
ROLE.update({"PROMOTED_TRAILER":"Quảng bá trailer","STREAMS_ON":"Chiếu trên",
             "HEADS":"Lãnh đạo","REPLACED":"Thay vai","WON_AWARD":"Đoạt giải"})
ROLE.update({"SIGNED_WITH":"Ký thỏa thuận","STUDIO_DEAL":"Hợp tác giữa hãng","ACQUIRED":"Mua lại hãng","ACQUIRED_RIGHTS":"Mua bản quyền","FINANCED":"Tài trợ phim"})
ROLE.update({"NOMINATED_FOR":"Được đề cử","DISTRIBUTED":"Phân phối","COMPETED_WITH":"Cạnh tranh phòng vé"})
NEIGHBORS = """
MATCH (n:FilmEntity {id:$key})-[r]-(other:FilmEntity)
RETURN startNode(r).id AS src, type(r) AS rel, endNode(r).id AS dst
"""
PAIR = """
MATCH (a:FilmEntity {id:$left})-[x]->(f:FilmEntity {kind:'FILM'})<-[y]-(b:FilmEntity {id:$right})
WHERE type(x) IN $roles AND type(y) IN $roles
RETURN a.id AS a, type(x) AS x, f.id AS film_id, type(y) AS y, b.id AS b
ORDER BY f.name, x, y
"""

def rows(name):
    with (DATA / name).open(encoding="utf-8-sig", newline="") as file:
        yield from csv.DictReader(file)

def normalize(text):
    text = unicodedata.normalize("NFD", text.casefold().replace("Đ","đ")).replace("đ","d")
    return " ".join(re.findall(r"\w+", "".join(c for c in text if not unicodedata.combining(c))))

def empty(reason):
    return dict(answer=reason, nodes=[], edges=[], sources=[])

class Cinema:
    def __init__(self, driver=None, database="neo4j", model=None):
        self.driver, self.database, self.model = driver, database, model
        self.nodes = {n["id"]: n for n in rows("pagerank.csv")}
        for row in rows("communities.csv"):
            self.nodes[row["id"]]["community"] = row["community"]
        with open(ROOT/'comparison/louvain/communities.csv',encoding='utf-8-sig') as fp:
            self.louvain={r['id']:r['community'] for r in csv.DictReader(fp)}
        with open(ROOT/'results/hubs.csv',encoding='utf-8-sig') as fp:
            self.hubs={r['community']:r for r in csv.DictReader(fp)}
        with open(ROOT/'comparison/summary.csv',encoding='utf-8-sig') as fp:
            self.methods={r['method']:r for r in csv.DictReader(fp)}
        self.names = defaultdict(list)
        self.index = defaultdict(list)
        self.adj = defaultdict(list)
        for key, node in self.nodes.items():
            name = normalize(node["name"])
            if name:
                self.names[node["type"], name].append(key)

        self.by_person = defaultdict(list)
        self.by_film = defaultdict(list)
        for e in rows("edges.csv"):
            a, r, f = e["source"], e["relation"], e["target"]
            self.adj[a].append((a,r,f))
            self.adj[f].append((a,r,f))
            if r in ROLE and self.nodes[a]["type"] == "PERSON" and self.nodes[f]["type"] == "FILM":
                self.by_person[a].append((a,r,f))
                self.by_film[f].append((a,r,f))
        self.refs = {}
        titles={v["url"]:v["title"] for v in rows("articles.csv")}
        with gzip.open(DATA/"evidence.csv.gz","rt",encoding="utf-8-sig",newline="") as file:
            for row in csv.DictReader(file):
                key = row["source"], row["relation"], row["target"]
                if row["url"].startswith("https://") and row["evidence"].strip():
                    row["title"]=titles[row["url"]]
                    row["summary"]=row.get("method") in {"text","credits","reviewed","release","prose"}
                    self.refs.setdefault(key,row)

        self.aliases = defaultdict(list)
        self.labels = defaultdict(set)
        for k,n in self.nodes.items():
            self.labels[normalize(n["name"])].add(k)
        for row in rows("aliases.csv"):
            k, alias = row["id"], row["alias"]
            if self.name(k) != row["canonical"]:
                raise ValueError("Bí danh không khớp ID: " + alias)
            self.aliases[k].append(alias)
            self.labels[normalize(alias)].add(k)
        for label, ids in self.labels.items():
            if label:
                for k in sorted(ids):
                    self.index[label.split()[0]].append((label,k))
        for k in self.nodes:
            code = self.code(k)
            self.index[code].append((code,k))

    def code(self,k):
        return "id" + k[0].lower() + k[1].lower() + k.split("-")[-1][:10]

    def hint(self,k):
        examples = sorted({self.name(other(k,e)) for e in self.adj[k]})
        kind = {"PERSON":"Người","FILM":"Phim","ORG":"Tổ chức","AWARD":"Giải thưởng"}[self.nodes[k]["type"]]
        return kind+" · "+", ".join(examples[:2])

    def resolve(self,q,hits):
        spans = defaultdict(list)
        for i,j,k in hits:
            spans[i,j].append(k)
        result = []
        for (i,j),keys in spans.items():
            if len(keys)>1:
                prefix = " ".join(q.split()[max(0,i-2):i])
                kind = "ORG" if prefix.endswith(("hang phim","hang","cong ty")) else "FILM" if prefix.endswith("phim") else "PERSON" if prefix.endswith(("dien vien","dao dien")) else None
                keys = [k for k in keys if self.nodes[k]["type"]==kind] or keys
                if len(keys)>1 and prefix in ("dien vien","dao dien"):
                    role = "ACTED_IN" if prefix=="dien vien" else "DIRECTED"
                    keys = [k for k in keys if any(r==role for _,r,_ in self.by_person[k])] or keys
            if len(keys)>1:
                options = [self.name(k)+" ("+self.hint(k)+") · "+self.code(k) for k in keys]
                return [],empty("Tên này có nhiều kết quả. Hãy thay tên trong câu hỏi bằng mã tương ứng: "+" ; ".join(options))
            result.append((i,j,keys[0]))
        return result,None

    def rank(self, key):
        return int(self.nodes[key].get("rank", len(self.nodes)+1))

    def query(self, cypher, **params):
        with self.driver.session(database=self.database) as session:
            return session.run(cypher, **params).data()

    def pairs(self, left, right, roles):
        if not self.driver:
            return [[a,b] for a in self.by_person[left] for b in self.by_person[right]
                    if a[2] == b[2] and a[1] in roles and b[1] in roles]
        paths = self.query(PAIR, left=left, right=right, roles=roles)
        result = [[(p["a"],p["x"],p["film_id"]),(p["b"],p["y"],p["film_id"])] for p in paths]
        return result

    def choose(self,question,paths):
        from llama_cpp import LlamaGrammar
        facts = []
        for i,path in enumerate(paths,1):
            facts.append(str(i) + ". " + " | ".join(
                f"{self.nodes[a]['name']} {r} {self.nodes[f]['name']} — {self.refs[a,r,f]['evidence'][:350]}"
                for a,r,f in path))
        prompt = "Choose the best documented shared film path. Return its ID only.\n" + "\n".join(facts) + "\n" + question
        allowed = " | ".join(f'"{i}"' for i in range(1,len(paths)+1))
        grammar = LlamaGrammar.from_string("root ::= "+allowed,verbose=False)
        from backend.qwen3 import complete
        choice=int(complete(self.model,prompt,5,grammar))-1
        if not 0<=choice<len(paths):raise ValueError("Invalid path ID")
        return choice

    def lookup(self, q):
        words = q.split()
        matches = []
        for i, token in enumerate(words):
            for name,key in self.index[token]:
                end = i+len(name.split())
                if name in {"the","ai","an","me","ten","via","roi","a","no","may","noi","anh","the","nay","con","va","toi","voi","ban","ma","la","top","nam","em","her","dau","co","now","den","ong","ask","dao","chi","da","nao","to","long","voi","sao","phim","love","the","us","them"} and not (i and words[i-1]=="phim" and end==len(words)):
                    continue
                if name == "hop" and end<len(words) and words[end]=="tac":
                    continue
                if name in {"the","it","if","him","war","boy","air","lee","old","you","me","us","love"}:
                    if not (i and words[i-1] in {"phim","movie","film"}) and end!=len(words):
                        continue
                if name.isdigit() and (not i or words[i-1]!="phim"):continue
                if " ".join(words[i:end]) == name:
                    matches.append((i,end,key))
        return [(i,j,k) for i,j,k in matches if not any(
            x<=i and y>=j and y-x>j-i for x,y,_ in matches)]

    def valid(self, edge):
        return edge in self.refs and edge[0] in self.nodes and edge[2] in self.nodes

    def collaborators(self,key,acting):
        roles = {"ACTED_IN"} if acting else set(list(ROLE)[:6])
        credits = [e for e in self.around(key) if e[1] in roles and e[0]==key]
        credits.sort(key=lambda e:self.rank(e[2]))
        for credit in credits:
            partners = [e for e in self.around(credit[2]) if e[1] in roles and e[0]!=key
                        and self.nodes[e[0]]["type"]=="PERSON"]
            if partners:
                partners.sort(key=lambda e:self.rank(e[0]))
                result=self.describe(credit[2],[credit]+partners[:4],1+len(partners))
                return result
        return empty("Chưa đủ bằng chứng về người cùng tham gia.")

    def around(self, key):
        if self.driver:
            edges = [(row["src"],row["rel"],row["dst"]) for row in self.query(NEIGHBORS,key=key)]
        else:
            edges = self.adj[key]
        return [e for e in edges if self.valid(e)]

    def name(self, key):
        return self.nodes[key]["name"]

    def stats(self, q, ids):
        if not ids:
            if not re.search(r"\b(top|cao nhat|dung dau|xep hang|highest)\b",q):
                return empty("Hãy nêu tên người, phim hoặc tổ chức cần tra cứu.")
            category = "ORG" if re.search(r"\b(to chuc|hang phim|nen tang|studio)\b",q) else "FILM" if "phim" in q else "AWARD" if "giai thuong" in q else None
            candidates = [n for n in self.nodes.values() if "rank" in n and (category is None or n["type"]==category)]
            if "dien vien" in q or "dao dien" in q:
                role = "DIRECTED" if "dao dien" in q else "ACTED_IN"
                candidates = [n for n in candidates if any(e[1]==role for e in self.by_person[n["id"]])]
            limit = re.search(r"top (\d+)",q)
            count = max(1,min(10,int(limit[1]))) if limit else (10 if "bang xep hang" in q else 1)
            group = sorted(candidates,key=lambda n:int(n["rank"]))[:count]
        else:
            group = [self.nodes[key] for key in ids]
        if any("rank" not in n for n in group):
            return empty("Nút bổ sung chưa có chỉ số trong lần phân tích đồ thị gốc.")
        requested = []
        if re.search(r"\bpage ?rank\b", q):
            requested.append(("PageRank", lambda n: f"{float(n['pagerank']):.8f}"))
        if not ids or re.search(r"\b(hang|xep hang)\b", q) or (
            re.search(r"\brank\b", q) and not re.search(r"\bpage rank\b", q)
        ):
            requested.append(("Hạng gốc", lambda n: str(n["rank"])))
        if re.search(r"\b(bac|degree)\b", q):
            requested.append(("Bậc", lambda n: str(n["degree"])))
        if "louvain" in q:
            requested.append(("Cộng đồng Louvain", lambda n: self.louvain.get(n["id"],"—")))
        if "leiden" in q or ("cong dong" in q and "louvain" not in q):
            requested.append(("Cộng đồng Leiden", lambda n: str(n["community"])))
        if not requested:
            requested = [
                ("PageRank", lambda n: f"{float(n['pagerank']):.8f}"),
                ("Hạng gốc", lambda n: str(n["rank"])),
                ("Bậc", lambda n: str(n["degree"])),
                ("Cộng đồng Leiden", lambda n: str(n["community"])),
            ]
        lines = []
        for i, node in enumerate(group, 1):
            values = ", ".join(f"{label} {format_value(node)}" for label, format_value in requested)
            prefix = f"{i}. {node['name']} — " if len(group) > 1 else f"{node['name']} — "
            lines.append(f"{prefix}{values}.")
        result = empty("\n".join(lines))
        result.update(method="Kết quả phân tích mạng", metric=True, nodes=group,
                      context=group[0]["id"] if len(group)==1 else "")
        return result

    @cached_property
    def local_cast_graph(self):
        return self._cast_graph(e for group in self.by_person.values()
                                for e in group if e[1] == "ACTED_IN")

    def acting_graph(self):
        if not self.driver:
            return self.local_cast_graph
        credits = self.query("""
            MATCH (a:FilmEntity {kind:'PERSON'})-[:ACTED_IN]->(f:FilmEntity {kind:'FILM'})
            RETURN a.id AS actor, f.id AS film
        """)
        return self._cast_graph((row["actor"], "ACTED_IN", row["film"]) for row in credits)

    def _cast_graph(self, edges):
        adjacent = defaultdict(set)
        for actor, role, film in edges:
            if self.valid((actor, role, film)):
                adjacent[actor].add(film)
                adjacent[film].add(actor)
        return {k: sorted(v, key=lambda x: (self.name(x), x)) for k,v in adjacent.items()}

    def shortest(self, graph, start, end):
        parents = {start: None}
        queue = deque([start])
        last_actor = None
        while queue:
            current = queue.popleft()
            if current == end:
                break
            if current != start and self.nodes[current]["type"] == "PERSON":
                last_actor = current
            for neighbor in graph[current]:
                if neighbor not in parents:
                    parents[neighbor] = current
                    queue.append(neighbor)
        if end is None:
            end = last_actor
        if end not in parents:
            return []
        chain = [end]
        while chain[-1] != start:
            chain.append(parents[chain[-1]])
        return chain[::-1]

    def actor_path(self, start, end=None, via=None):
        stops = [start, via, end] if via else [start, end]
        if len(set(stops)) != len(stops):
            return empty("Hãy chọn các diễn viên khác nhau.")
        graph = self.acting_graph()
        for key in stops:
            if key is None:
                continue
            if key not in self.nodes or self.nodes[key]["type"] != "PERSON":
                return empty("Hãy nhập tên diễn viên.")
            if key not in graph:
                return empty(f"Chưa có bằng chứng diễn xuất cho {self.name(key)} trong mạng.")
        chain = [start]
        for left, right in zip(stops, stops[1:]):
            segment = self.shortest(graph, left, right)
            if not segment:
                return empty("Chưa tìm được chuỗi bạn diễn nối các diễn viên trong dữ liệu hiện có.")
            chain.extend(segment[1:])
        steps = len(chain)//2
        if via:
            intro = f"Đường nối qua {self.name(via)} gồm {steps} bước."
        elif end is None:
            intro = f"Xa nhất từ {self.name(start)}: {self.name(chain[-1])} ({steps} bước)."
        elif steps == 1:
            intro = ""
        else:
            intro = f"Đường ngắn nhất gồm {steps-1} diễn viên trung gian và {steps} phim."
        lines = [intro] if intro else []
        links = []
        for i in range(0,len(chain)-2,2):
            a, film, b = chain[i:i+3]
            links.extend([(a,"ACTED_IN",film),(b,"ACTED_IN",film)])
            lines.append(f"{i//2+1}. {self.name(a)} [{i+1}] và {self.name(b)} [{i+2}] cùng có tên trong dàn diễn viên của {self.name(film)}.")
        checks=[]
        if self.model and steps>1:
            from backend.qwen3 import bridge
            for i in range(0,len(chain)-4,2):
                names=[self.name(k) for k in chain[i:i+5]]
                predicted=bridge(self.model,names)
                checks.append(dict(id=chain[i+2],matched=normalize(predicted)==normalize(names[2])))
        return dict(answer="\n".join(lines), nodes=[self.nodes[k] for k in chain],bridge_checks=checks,
                    edges=[dict(source=a,target=f,role=r,label=ROLE[r]) for a,r,f in links],
                    sources=[self.refs[e] for e in links], steps=steps, chain=True, via=via,
                    method=("Neo4j" if self.driver else "CSV")+" · BFS"+(" · Qwen3-4B" if checks else ""))

    def ask(self, question, context="", cast_offset=0):
        q = normalize(question)
        if not q or len(q)>300:
            return empty("Câu hỏi cần từ 1 đến 300 ký tự.")
        if q in {"chao", "hi", "hello", "xin chao", "chao ban", "chao cinemalink", "alo"}:
            return empty("Chào bạn!")
        if q in {"cam on", "cam on ban", "cam on nhe", "thanks", "thank you"}:
            return empty("Rất vui được giúp bạn.")
        if q in {"ban la ai", "ban lam duoc gi", "huong dan", "giup minh", "help"}:
            return empty("CinemaLink tra cứu vai trò, phim chung, hãng, giải thưởng và chỉ số mạng.")
        if "leiden" in q and "louvain" in q and "so sanh" in q:
            return empty(" | ".join(f"{m}: {v['groups']} cộng đồng, modularity {float(v['Q']):.6f}" for m,v in self.methods.items()))
        if re.search(r"(bao nhieu|may|so luong) (cong dong|cum)",q):
            algo="Louvain" if "louvain" in q else "Leiden"
            return empty(f"{algo} có {self.methods[algo]['groups']} cộng đồng.")
        match=re.search(r"cong dong (?:leiden )?(?:so )?(\d+)\b",q)
        if match and "louvain" not in q:
            h=self.hubs.get(match[1])
            if not h:return empty("Không tìm thấy cộng đồng Leiden này.")
            return empty(f"Cộng đồng Leiden {match[1]} có {h['size']} nút. {h['hub']} có bậc nội bộ cao nhất ({h['internal_degree']}).")
        more = q in {"con ai", "con ai nua", "con ai nua khong", "xem tiep", "ke tiep di", "con dien vien nao nua"}
        if more and context in self.nodes and self.nodes[context]["type"]=="FILM":
            q = "phim nay co nhung dien vien nao"
        else:
            cast_offset = 0
        if context in self.nodes:
            person = self.nodes[context]["type"] == "PERSON"
            if person and re.match(r"^(?:the |vay )?(?:noi|ket noi) (?:anh ay |co ay |ong ay |nguoi nay )?voi ", q):
                q = "noi " + normalize(self.name(context)) + " voi " + q.split("voi ", 1)[1]
            if person and re.fullmatch(r"(?:the |vay )?(?:anh ay |co ay |ong ay |nguoi nay )?(?:da |tung )?dong (?:nhung )?phim (?:nao|gi)(?: nua| khac)?", q):
                q = "nguoi nay dong phim nao"
        hits = self.lookup(q)
        if any(self.name(k)=="Disney" for _,_,k in hits):
            preferred="Disney+" if "disney+" in question.casefold() else "Disney"
            hits=[h for h in hits if self.name(h[2]) not in {"Disney","Disney+"} or self.name(h[2])==preferred]
        hits, clarification = self.resolve(q,hits)
        if clarification:
            return clarification
        if len(hits)==1 and re.search(r"\b(biet danh|ten khac|ten viet tat|ten chuan|bi danh)\b",q):
            k=hits[0][2]
            result = empty(self.name(k)+" — "+(", ".join(self.aliases[k]) or "Chưa có tên khác trong danh mục."))
            result.update(context=k, nodes=[self.nodes[k]])
            return result
        words = q.split()
        if any(j<len(words) and words[j].isdigit() and self.nodes[k]["type"]=="FILM" for i,j,k in hits):
            return empty("Chưa xác định được đúng phần phim bạn hỏi.")
        for i,j,_ in hits:
            words[i:j] = [""]*(j-i)
        intent = " ".join(w for w in words if w)
        ids = list(dict.fromkeys(key for _,_,key in hits))
        if len(ids)==1 and intent in {"", "phim", "dien vien", "dao dien", "hang phim", "ho so", "tra cuu", "thong tin", "thong tin ve", "mang quan he", "mang quan he cua", "do thi cua"}:
            k = ids[0]
            result = self.stats("", ids)
            if not result["nodes"]:
                result.update(context=k, nodes=[self.nodes[k]])
            return result
        if re.search(r"\b(ket hon|chong|vo cua|nguoi yeu|tuoi|sinh nam|doanh thu|kinh phi|thu lao|luong|ngay phat hanh|nam phat hanh|dong vai|bao gio|ngay nao|why|married|box office|noi dung|tom tat|nhan vat|diem imdb)\b",intent):
            return empty("Chưa có dữ liệu để trả lời câu hỏi này.")
        if re.search(r"\b(nam nao|khi nao|luc nao|thang nao|thoi diem nao|vao nam [0-9]{4})\b",intent):
            return empty("Chưa xác định được thời điểm sự kiện.")
        if re.search(r"\b(so hop dong|(?:bao nhieu|may) (?:ban )?(?:hop dong|thoa thuan)|ky may lan)\b",intent):
            return empty("Chưa có dữ liệu đếm số hợp đồng riêng biệt.")
        if re.search(r"\b(vai chinh|dien vien chinh|dong chinh)\b", intent):
            return empty("Dữ liệu chưa phân biệt vai chính và vai phụ.")
        studio_query = any(self.nodes[k]["type"]=="ORG" for k in ids) and "hop tac" in intent
        connect = re.search(
            r"\b(noi|ket noi|duong di|duong ngan nhat|lien ket|trung gian|bac cach biet|cach nhau|"
            r"bac phan cach|bac ket noi|cau noi|qua ai|connect|shortest path|degrees of separation)\b",
            intent)
        if re.search(r"\b(xa nhat|farthest)\b", intent):
            if len(hits) != 1:
                return empty("Hãy nhập tên một diễn viên.")
            return self.actor_path(ids[0])
        if connect and "noi bat" not in intent and not re.search(r"\b(noi tieng|noi ve|noi cho|noi gi)\b", intent):
            if len(ids) not in (2,3) or len(hits)!=len(ids) or any(self.nodes[k]["type"]!="PERSON" for k in ids):
                return empty("Cần tên đầy đủ của hai diễn viên.")
            if len(ids)==3:
                if re.search(r"\b(qua|via|through)\b", " ".join(words[hits[1][1]:hits[2][0]])):
                    return self.actor_path(ids[0], ids[1], ids[2])
                return self.actor_path(ids[0], ids[2], ids[1])
            if re.search(r"\b(qua|via|through)\b", intent) and not re.search(r"\b(qua (ban dien|ai|dien vien trung gian|phim|may|bao nhieu|nhieu))\b", intent):
                return empty("Chưa xác định được hai đầu đường đi và người trung gian.")
            return self.actor_path(*ids)
        if len(ids)==2 and all(self.nodes[k]["type"]=="PERSON" for k in ids) and "phim nao co ca" in intent:
            intent += " dong chung"
        if not ids and context in self.nodes and re.fullmatch(
            r"(?:(?:con|the|vay|ai|do ai|co|gom|nhung|dan|cac|la|va) )*"
            r"(?:dao dien|dien vien|bien kich|nha san xuat|ai dong|ai san xuat|ai viet kich ban|"
            r"ai long tieng|xem o dau|chieu o dau|page rank|pagerank|cong dong|dong chung voi ai|"
            r"ban dien|tham gia phim nao|ai cach xa nhat)(?: la ai| thi sao| nao| nua| vay| nhi| the| nao vay)*", q):
            ids = [context]
        if not ids and context in self.nodes and re.search(r"\b(con bien kich|con nha san xuat|con giai thuong|con trailer|phim nay|phim do|phim ay|nguoi nay|nguoi do|ong ay|ba ay|anh ay|co ay|nay thi sao|con ai|con dao dien|con dien vien|its|this film|that movie|hang nay|phim tren)\b",q):
            ids=[context]
        if re.search(r"\b(page ?rank|bang xep hang|xep hang|cong dong|chi so mang|bac cua|degree|leiden|lou[v]?ain)\b",intent):
            response=self.stats(intent,ids)
            if len(ids)==1 and "cong dong" in intent and "louvain" not in intent and re.search(r"thanh vien|bao nhieu nut|quy mo|hat nhan",intent):
                h=self.hubs[self.nodes[ids[0]]["community"]]
                response["answer"]+=f" Nhóm có {h['size']} nút. {h['hub']} có bậc nội bộ cao nhất ({h['internal_degree']})."
            return response
        missing="Chưa đủ bằng chứng trong dữ liệu để trả lời câu hỏi này."
        together = re.search(r"\b(cung|chung|hop tac|lien he|lien quan|together|both|co starred|collaborated|share)\b",intent)
        if together and len(ids) == 3:
            people = [k for k in ids if self.nodes[k]["type"] == "PERSON"]
            films = [k for k in ids if self.nodes[k]["type"] == "FILM"]
            if len(people) == 2 and len(films) == 1:
                film = films[0]
                roles = ["ACTED_IN"] if re.search(r"\b(dong chung|cung dong|ban dien|co starred|acted together)\b", intent) else list(ROLE)[:6]
                shared = {e for pair in self.pairs(*people, roles)
                          if all(e[2] == film and self.valid(e) for e in pair) for e in pair}
                if not shared:
                    return empty(missing)
                credits = sorted(shared, key=lambda e: (people.index(e[0]), roles.index(e[1])))
                return self.describe(film, credits, len(credits))
        if together and not studio_query and detect(intent)!="STUDIO_DEAL" and len(ids)!=2 and not re.search(r"\b(voi ai|ban dien|ai dong chung|ai tung dong|ai cung)\b",intent):
            return empty("Cần tên đầy đủ của hai người.")
        if not ids:
            fragment = re.split(r"\b(?:phim|movie|film|dao dien|directed)\b",q)[-1].strip()
            if len(fragment)>=5:
                matches=get_close_matches(fragment,[name for _,name in self.names],n=1,cutoff=.82)
                if matches:
                    key=next(keys[0] for (_,name),keys in self.names.items() if name==matches[0])
                    return empty(f"Chưa khớp tên. Có phải bạn muốn hỏi về {self.name(key)}?")
            return empty("Chưa tìm được tên trong mạng. Hãy nhập đầy đủ tên phim hoặc tên người, ví dụ James Gunn.")
        if len(ids)>2 or len({(i,j) for i,j,k in hits})<len(ids) and hits:
            return empty("Cần làm rõ tên. Hãy hỏi về một thực thể hoặc một cặp cụ thể.")
        kinds = [self.nodes[k]["type"] for k in ids]
        if kinds==["PERSON"] and re.search(r"\b(dong chung voi ai|ban dien|ai dong chung|ban dien|hop tac voi ai|ai cung dong|co stars of)\b",intent):
            return self.collaborators(ids[0],"hop tac" not in intent)
        if kinds==["PERSON","PERSON"] and together:
            acting = re.search(r"\b(dong chung|cung dong|ban dien|co starred|acted together)\b",intent)
            roles = ["ACTED_IN"] if acting else list(ROLE)[:6]
            paths = [path for path in self.pairs(*ids,roles) if all(self.valid(e) for e in path)]
            if not paths:
                if all(any(e[1]=="ACTED_IN" for e in self.by_person[k]) for k in ids):
                    if "lien he" in intent or "lien quan" in intent:
                        return self.actor_path(*ids)
                    return empty(missing)
                return empty(missing)
            paths.sort(key=lambda path:(self.name(path[0][2]),path))
            choice = self.choose(question,paths[:6]) if self.model else 0
            path = paths[choice]
            return self.describe(path[0][2],path,len(paths),True)
        role = "STUDIO_DEAL" if studio_query and not detect(intent) else detect(intent)
        if "co tren" in intent and set(kinds)=={"FILM","ORG"}:
            role="STREAMS_ON"
        if not role and not re.search(r"\b(vai tro|lam gi|tham gia|phim cua|phim nao|la ai|su nghiep|lien quan|du an|hop tac|thong tin|credits|worked on|co mat)\b",intent):
            return empty("Chưa xác định được thông tin cần tra cứu.")
        key=ids[0]
        edges=self.around(key)
        combined = "dao dien" in intent and re.search(r"\b(dien vien|dan sao|cast)\b",intent) and kinds==["FILM"]
        if combined:
            edges=[e for e in edges if e[1] in {"DIRECTED","ACTED_IN"}]
        elif role:
            edges=[e for e in edges if e[1]==role]
        elif "tham gia" in intent or "phim" in intent:
            edges=[e for e in edges if e[1] in {"DIRECTED","ACTED_IN","VOICED_IN","WROTE_SCREENPLAY","PRODUCED","EXEC_PRODUCED"}]

        if len(ids)==2:
            edges=[e for e in edges if ids[1] in (e[0],e[2])]
        if role=="REPLACED":
            passive = re.search(r"\b((?:ai|dien vien nao|nguoi nao) (?:da )?(?:thay|the vai)|bi .{0,10}thay|who replaced)\b",intent) and not intent.endswith("thay ai")
            edges=[e for e in edges if e[2 if passive else 0]==key]
        if not edges:
            return empty(missing)
        edges.sort(key=lambda e:(self.name(other(key,e)),e[1]))
        if combined:
            edges.sort(key=lambda e:e[1]!="DIRECTED")
        if "noi bat" in intent:
            edges.sort(key=lambda e:self.rank(other(key,e)))
        if kinds==["FILM"] and role=="ACTED_IN" and not combined and "noi bat" not in intent:
            return self.cast_page(key, edges, cast_offset)
        result = self.describe(key,edges[:5],len(edges))
        if re.search(r"\b(bao nhieu|may phim|how many)\b",intent):
            count = len({other(key,e) for e in edges})
            unit = {"PERSON":"người", "FILM":"nút phim", "ORG":"tổ chức", "AWARD":"giải thưởng"}
            targets = {self.nodes[other(key,e)]["type"] for e in edges}
            label = unit[next(iter(targets))] if len(targets)==1 else "thực thể"
            result["answer"]=f"{count} {label}."
        return result

    def cast_page(self, film, edges, offset):
        title = self.name(film)
        total = len(edges)
        if offset >= total:
            return empty(f"Không còn diễn viên nào được ghi nhận cho {title}.")
        page = edges[offset:offset+5]
        result = self.describe(film, page, total)
        names = [f"{self.name(e[0])} [{i}]" for i, e in enumerate(page, 1)]
        listing = ", ".join(names[:-1]) + " và " + names[-1] if len(names)>1 else names[0]
        prefix = "Còn: " if offset else "Diễn viên: "
        result.update(answer=prefix+listing+".", cast_offset=offset+len(page))
        return result

    def describe(self, key, edges, total, pair=False):
        title=self.name(key)
        people=[other(key,e) for e in edges]
        if pair:
            parts=[f"{self.name(e[0])} là {ROLE[e[1]].lower()} [{i}]" for i,e in enumerate(edges,1)]
            answer=f"Trong phim {title}, "+" và ".join(parts)+"."
        else:
            lines=[f"{self.name(a)} {VERB[r]} {self.name(b)} [{i}]." for i,(a,r,b) in enumerate(edges,1)]
            answer="\n".join(lines)
        return dict(answer=answer,context=key,nodes=[self.nodes[key]]+[self.nodes[k] for k in people],
                    edges=[dict(source=a,target=b,role=r,label=ROLE[r]) for a,r,b in edges],
                    sources=[self.refs[e] for e in edges],total=total,
                    method="Neo4j + Qwen3-4B" if pair and self.model else ("Neo4j" if self.driver else "CSV"))

def other(key,edge):
    return edge[2] if edge[0]==key else edge[0]

VERB = {"NOMINATED_FOR":"được đề cử","DISTRIBUTED":"phân phối phim","COMPETED_WITH":"cạnh tranh phòng vé với","DIRECTED":"là đạo diễn của","ACTED_IN":"là diễn viên trong","PRODUCED":"sản xuất",
        "EXEC_PRODUCED":"được ghi nhận ở vai trò sản xuất điều hành trong", "WROTE_SCREENPLAY":"viết kịch bản cho",
        "VOICED_IN":"lồng tiếng trong","PROMOTED_TRAILER":"quảng bá trailer cho",
        "HEADS":"được bài báo nhắc đến với vai trò lãnh đạo tại","WON_AWARD":"đoạt giải",
        "STREAMS_ON":"được bài báo giới thiệu phát trên","REPLACED":"thay vai của"}

VERB.update({"SIGNED_WITH":"đã ký thỏa thuận với","STUDIO_DEAL":"đã thỏa thuận hợp tác với","ACQUIRED":"đã mua lại","ACQUIRED_RIGHTS":"đã mua bản quyền phim","FINANCED":"đã tài trợ cho phim"})

def detect(intent):
    rules = [
        ("ACQUIRED_RIGHTS",r"ban quyen|mua quyen"),
        ("ACQUIRED",r"mua lai|thau tom"),
        ("FINANCED",r"tai tro|cap von"),
        ("STUDIO_DEAL",r"hop tac voi hang|hang nao hop tac|thoa thuan giua cac hang"),
        ("SIGNED_WITH",r"hop dong|ky voi|ky ket|ky thoa thuan|ki hop dong"),
        ("NOMINATED_FOR",r"de cu|nomination"),
        ("COMPETED_WITH",r"canh tranh|doi thu"),
        ("DISTRIBUTED",r"phan phoi|nha phat hanh|phat hanh(?! (?:trailer|doan phim|teaser))"),
        ("PROMOTED_TRAILER",r"trailer|quang ba|tung trailer|teaser"),
        ("STREAMS_ON",r"xem o dau|xem duoc o dau|xem tren|nen tang|chieu tren|chieu o dau|phat tren|stream|streaming|streams|watch"),
        ("EXEC_PRODUCED",r"san xuat dieu hanh|giam doc san xuat|executive producer"),
        ("HEADS",r"lanh dao|dung dau|chu tich|heads|chairman|dieu hanh"),
        ("WON_AWARD",r"giai thuong|doat giai|thang giai|gianh giai|nhan giai|giai gi|award|awards|won"),
        ("REPLACED",r"thay the|thay vai|the vai|thay ai|ai thay|replaced|replaces"),
        ("VOICED_IN",r"long tieng|gop giong|voiced|voice cast|voice actor"),
        ("WROTE_SCREENPLAY",r"bien kich|kich ban|chap but|screenwriter|screenplay|wrote|written by"),
        ("DIRECTED",r"dao dien|cam trich|chi dao|dung sau may quay|directed|director|direct"),
        ("PRODUCED",r"san xuat|producer|produced"),
        ("ACTED_IN",r"dan sao|dien vien|dong|dien xuat|thu vai|gop mat|cast|stars|starred|acted|actors|acting|plays")
    ]
    for role,pattern in rules:
        if re.search(r"\b(?:"+pattern+r")\b",intent):
            return role
