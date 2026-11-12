"""Tạo mẫu cạnh để gán nhãn thủ công và tính precision.

Sau khi chạy lệnh sample, điền cột label: 1 nếu cạnh đúng theo bài báo và
bằng chứng, 0 nếu sai. Lệnh score tính precision và khoảng tin cậy Wilson.
Mẫu được lấy theo từng loại quan hệ để có đại diện cho các loại cạnh.
"""
import argparse
import json
import math
import random
from collections import Counter
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
G = ROOT / "data" / "graph"
SAMPLE = G / "eval_sample.csv"


def wilson(k, n, z=1.96):
    if n == 0:
        return (0, 0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(c - h, 4), round(c + h, 4)


def sample(n, seed):
    random.seed(seed)
    nodes = pd.read_csv(G / "nodes.csv", encoding="utf-8-sig").fillna("")
    edges = pd.read_csv(G / "edges.csv", encoding="utf-8-sig").fillna("")
    nm = dict(zip(nodes["id"], nodes["name"]))
    edges["edge_id"] = range(len(edges))
    per_rel = {}
    rels = edges["rel"].unique()
    base = min(15, n // max(1, len(rels)))
    for rel in rels:
        sub = edges[edges["rel"] == rel]
        k = min(len(sub), max(base, round(n * len(sub) / len(edges))))
        per_rel[rel] = sub.sample(k, random_state=seed)
    out = pd.concat(per_rel.values())
    rows = []
    for r in out.itertuples():
        ev = json.loads(r.evidence_json)
        rows.append({"edge_id": r.edge_id, "head": nm[r.src], "relation": r.rel, "tail": nm[r.dst],
                     "evidence": ev[0] if ev else "", "url": json.loads(r.sources_json)[0],
                     "attrs": r.attrs_json, "label": "", "note": ""})
    pd.DataFrame(rows).to_csv(SAMPLE, index=False, encoding="utf-8-sig")
    print(f"Đã tạo {len(rows)} dòng -> {SAMPLE}. Hãy điền cột label (1/0).")


def score():
    df = pd.read_csv(SAMPLE, encoding="utf-8-sig").fillna("")
    df = df[df["label"].astype(str).str.strip() != ""].copy()
    df["y"] = df["label"].astype(str).str.strip().str.lower().isin(["1", "y", "yes", "true", "đúng", "dung"]).astype(int)
    edges = pd.read_csv(G / "edges.csv", encoding="utf-8-sig")
    total = Counter(edges["rel"])
    n, k = len(df), int(df["y"].sum())
    lo, hi = wilson(k, n)
    print(f"Đã gán nhãn {n} cạnh | đúng {k} | precision (mẫu) = {k / n:.2%}  CI95% = [{lo:.2%}, {hi:.2%}]")
    # Trọng số theo tỷ lệ từng loại quan hệ trong toàn bộ đồ thị.
    g = df.groupby("relation")["y"].agg(["sum", "count"])
    wp = sum(total[r] * (row["sum"] / row["count"]) for r, row in g.iterrows()) / sum(total[r] for r in g.index)
    print(f"Precision có trọng số theo phân bố loại quan hệ = {wp:.2%}\n")
    g["precision"] = (g["sum"] / g["count"]).round(3)
    g["n_edges_in_graph"] = [total[r] for r in g.index]
    print(g.sort_values("precision").to_string())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("sample")
    s.add_argument("--n", type=int, default=300)
    s.add_argument("--seed", type=int, default=42)
    sp.add_parser("score")
    a = ap.parse_args()
    sample(a.n, a.seed) if a.cmd == "sample" else score()
