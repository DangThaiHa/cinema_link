import argparse
import getpass
import json
import os
import webbrowser
from urllib.parse import urlsplit, parse_qs
from backend.profiles import Profiles
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock

query_lock = Lock()
from backend.engine import Cinema, ROOT

FRONTEND = ROOT / "frontend"

def connect(model_path):
    from backend.qwen3 import verify
    verify(model_path)
    from neo4j import GraphDatabase
    from llama_cpp import Llama
    password = os.getenv("NEO4J_PASSWORD") or getpass.getpass("Neo4j password: ")
    driver = GraphDatabase.driver(os.getenv("NEO4J_URI","bolt://localhost:7687"),
                                  auth=(os.getenv("NEO4J_USER","neo4j"),password))
    driver.verify_connectivity()
    model = Llama(model_path=str(model_path), n_ctx=8192, n_threads=2, n_threads_batch=2, verbose=False, seed=42)
    cinema = Cinema(driver,os.getenv("NEO4J_DATABASE","neo4j"),model)
    records = cinema.query("MATCH (a:FilmEntity)-[r]->(b:FilmEntity) RETURN a.id AS a, type(r) AS rel, b.id AS b")
    if len(records) != len(cinema.refs) or {(x["a"],x["rel"],x["b"]) for x in records} != set(cinema.refs):
        driver.close()
        raise RuntimeError("Đồ thị Neo4j khác bản CSV. Hãy nhập dữ liệu hiện tại vào cơ sở dữ liệu trống.")
    return cinema

class Handler(BaseHTTPRequestHandler):
    def send(self, data, code=200, mime="text/html"):
        html = isinstance(data,bytes)
        body = data if html else json.dumps(data,ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type",(mime if html else "application/json")+"; charset=utf-8")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlsplit(self.path)
        params = parse_qs(url.query)
        if url.path == "/explore":
            self.send((FRONTEND/"explore.html").read_bytes())
        elif url.path == "/explore.js":
            self.send((FRONTEND/"explore.js").read_bytes(), mime="text/javascript")
        elif url.path == "/people":
            self.send(profiles.search(params.get("q", [""])[0][:120]))
        elif url.path == "/top-nodes":
            self.send(profiles.top_nodes)
        elif url.path == "/top-actors":
            self.send(profiles.top_actors)
        elif url.path == "/network":
            network = profiles.network(params.get("id", [""])[0])
            self.send(network or {"error":"Không tìm thấy mạng quan hệ."}, 200 if network else 404)
        elif url.path in ("/network.js", "/network.css", "/orbit.js"):
            mime = "text/css" if url.path.endswith(".css") else "text/javascript"
            self.send((FRONTEND/url.path[1:]).read_bytes(), mime=mime)
        elif url.path == "/profile":
            person = profiles.profile(params.get("id", [""])[0])
            self.send(person or {"error":"Không tìm thấy thực thể này."}, 200 if person else 404)
        elif url.path == "/":
            self.send((FRONTEND/"index.html").read_bytes())
        elif self.path == "/chat.js":
            self.send((FRONTEND/"chat.js").read_bytes(), mime="text/javascript")
        elif self.path == "/mode":
            self.send({"name":"Neo4j + Qwen3-4B" if engine.driver else "Dữ liệu CSV cục bộ"})
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path != "/ask" or self.headers.get_content_type() != "application/json":
            return self.send_error(400)
        try:
            size = int(self.headers.get("Content-Length","0"))
            if not 0 < size <= 4096:
                raise ValueError
            payload = json.loads(self.rfile.read(size))
            question = payload["question"]
            offset = payload.get("cast_offset", 0)
            if type(offset) is not int or offset < 0 or not isinstance(question,str):
                raise ValueError
        except (ValueError, KeyError, TypeError):
            return self.send_error(400)
        try:
            with query_lock:
                answer = engine.ask(question, str(payload.get("context","")), offset)
            self.send(answer)
        except Exception as error:
            print(error)
            self.send({"error":"Không thể truy vấn. Kiểm tra cửa sổ Python và kết nối Neo4j."},503)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live",action="store_true")
    parser.add_argument("--open",action="store_true")
    parser.add_argument("--model",default=ROOT/"models/Qwen3-4B-Q4_K_M.gguf")
    args = parser.parse_args()
    engine = connect(args.model) if args.live else Cinema()
    profiles = Profiles(engine)
    with ThreadingHTTPServer(("127.0.0.1",8765),Handler) as server:
        print("http://127.0.0.1:8765",flush=True)
        if args.open:
            webbrowser.open("http://127.0.0.1:8765")
        try:
            server.serve_forever()
        finally:
            if engine.driver:
                engine.driver.close()
