"""Tính thống kê từ CSV của đồ thị và lưu kết quả vào thư mục report."""
import json
import random
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
G = ROOT / "data" / "graph"
REP = ROOT / "report"
FIG = REP / "figures"
FIG.mkdir(parents=True, exist_ok=True)
random.seed(1)


def top(series_dict, names, k=10):
    return [{"name": names[n], "value": round(v, 5) if isinstance(v, float) else v}
            for n, v in sorted(series_dict.items(), key=lambda x: -x[1])[:k]]


def main():
    nodes = pd.read_csv(G / "nodes.csv", encoding="utf-8-sig").fillna("")
    edges = pd.read_csv(G / "edges.csv", encoding="utf-8-sig").fillna("")
    names = dict(zip(nodes["id"], nodes["name"]))
    types = dict(zip(nodes["id"], nodes["type"]))

    MG = nx.MultiDiGraph()
    for r in nodes.itertuples():
        MG.add_node(r.id, name=r.name, type=r.type)
    for r in edges.itertuples():
        MG.add_edge(r.src, r.dst, key=r.rel, rel=r.rel, n_docs=r.n_docs)
    U = nx.Graph(MG)                                   # đồ thị vô hướng đơn
    S = {}

    # Thống kê cơ bản
    S["n_nodes"], S["n_edges"] = MG.number_of_nodes(), MG.number_of_edges()
    S["nodes_by_type"] = dict(Counter(types.values()))
    S["edges_by_relation"] = dict(Counter(edges["rel"]))
    S["n_relation_types_used"] = len(S["edges_by_relation"])
    S["edges_supported_by_2plus_docs"] = int((edges["n_docs"] >= 2).sum())
    S["density_undirected"] = round(nx.density(U), 6)
    degs = dict(U.degree())
    S["avg_degree"] = round(sum(degs.values()) / max(1, len(degs)), 3)
    S["max_degree"] = max(degs.values())
    S["median_degree"] = float(pd.Series(list(degs.values())).median())
    S["top_degree_overall"] = top(degs, names, 15)
    S["top_degree_by_type"] = {
        t: top({n: d for n, d in degs.items() if types[n] == t}, names, 10) for t in S["nodes_by_type"]}

    # Thành phần liên thông
    comps = sorted(nx.connected_components(U), key=len, reverse=True)
    S["n_components"] = len(comps)
    S["largest_component_nodes"] = len(comps[0])
    S["largest_component_pct"] = round(100 * len(comps[0]) / U.number_of_nodes(), 2)
    giant = U.subgraph(comps[0])
    S["avg_clustering"] = round(nx.average_clustering(U), 4)
    if giant.number_of_nodes() <= 5000:
        src = random.sample(list(giant.nodes), min(100, giant.number_of_nodes()))
        L = [l for s in src for l in nx.single_source_shortest_path_length(giant, s).values() if l > 0]
        S["giant_avg_path_len_sampled"] = round(sum(L) / max(1, len(L)), 3)
        S["giant_diameter_lower_bound"] = max(L) if L else 0

    # Đồ thị người-người dựa trên các quan hệ tham gia cùng phim.
    film_people = defaultdict(set)
    for r in edges.itertuples():
        if r.rel in ("STARRED_IN", "DIRECTED", "WROTE"):
            film_people[r.dst].add(r.src)
    W = Counter()
    for ppl in film_people.values():
        if 2 <= len(ppl) <= 40:
            for a, b in combinations(sorted(ppl), 2):
                W[(a, b)] += 1
    P = nx.Graph()
    P.add_weighted_edges_from([(a, b, w) for (a, b), w in W.items()])
    S["person_graph"] = {"nodes": P.number_of_nodes(), "edges": P.number_of_edges()}
    if P.number_of_nodes() > 0:
        pr = nx.pagerank(P, weight="weight")
        S["person_graph"]["pagerank_top10"] = top(pr, names, 10)
        k = min(300, P.number_of_nodes())
        bc = nx.betweenness_centrality(P, k=k, seed=1)
        S["person_graph"]["betweenness_top10"] = top(bc, names, 10)
        comm = nx.community.louvain_communities(P, weight="weight", seed=1)
        comm = sorted(comm, key=len, reverse=True)
        S["person_graph"]["n_communities"] = len(comm)
        S["person_graph"]["modularity"] = round(nx.community.modularity(P, comm, weight="weight"), 4)
        pdeg = dict(P.degree(weight="weight"))
        S["person_graph"]["top_communities"] = [
            {"size": len(c), "members": [names[n] for n in sorted(c, key=lambda x: -pdeg[x])[:8]]}
            for c in comm[:6]]

    # Một số loại quan hệ riêng của đề tài
    for rel in ("REPLACED_BY", "SIGNED_WITH", "BOX_OFFICE_RIVAL"):
        sub = edges[edges["rel"] == rel].head(8)
        S[f"examples_{rel}"] = [{"src": names[r.src], "dst": names[r.dst], "n_docs": int(r.n_docs),
                                 "attrs": json.loads(r.attrs_json)} for r in sub.itertuples()]

    (REP / "stats.json").write_text(json.dumps(S, ensure_ascii=False, indent=2), encoding="utf-8")

    # Vẽ biểu đồ
    rc = pd.Series(S["edges_by_relation"]).sort_values()
    plt.figure(figsize=(8, 5)); rc.plot.barh(color="#3b6ea5")
    plt.title("Số cạnh theo loại quan hệ"); plt.xlabel("Số cạnh"); plt.tight_layout()
    plt.savefig(FIG / "edges_by_relation.png", dpi=160); plt.close()

    nc = pd.Series(S["nodes_by_type"]).sort_values()
    plt.figure(figsize=(7, 4)); nc.plot.barh(color="#c06a3b")
    plt.title("Số nút theo loại thực thể"); plt.xlabel("Số nút"); plt.tight_layout()
    plt.savefig(FIG / "nodes_by_type.png", dpi=160); plt.close()

    dc = Counter(degs.values())
    xs, ys = zip(*sorted(dc.items()))
    plt.figure(figsize=(6, 4.5)); plt.loglog(xs, ys, "o", ms=4, color="#3b6ea5")
    plt.title("Phân phối bậc (log-log)"); plt.xlabel("Bậc"); plt.ylabel("Số nút"); plt.tight_layout()
    plt.savefig(FIG / "degree_distribution.png", dpi=160); plt.close()

    print(json.dumps({k: v for k, v in S.items() if not k.startswith(("top_", "examples_"))},
                     ensure_ascii=False, indent=2)[:4000])
    print(f"\nĐã ghi {REP/'stats.json'} và hình trong {FIG}")


if __name__ == "__main__":
    main()
