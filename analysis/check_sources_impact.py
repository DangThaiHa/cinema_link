import csv
import gzip
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import networkx as nx

DATA = Path(__file__).resolve().parents[1] / "data"


def measure(records, actors):
    triples = {(r["source"], r["relation"], r["target"]) for r in records}
    casts = defaultdict(set)
    for person, role, film in triples:
        if role == "ACTED_IN":
            casts[film].add(person)
    graph = nx.Graph()
    graph.add_nodes_from(actors)
    for cast in casts.values():
        graph.add_edges_from(combinations(cast, 2))
    sizes = list(map(len, nx.connected_components(graph)))
    pairs = sum(n * (n - 1) for n in sizes)
    return len(triples), graph.size(), max(sizes), pairs / len(actors) / (len(actors) - 1)


def main():
    with (DATA / "articles.csv").open(encoding="utf-8-sig", newline="") as f:
        papers = {r["url"]: r["paper"] for r in csv.DictReader(f)}
    with gzip.open(DATA / "evidence.csv.gz", "rt", encoding="utf-8-sig", newline="") as f:
        records = list(csv.DictReader(f))
    actors = {r["source"] for r in records if r["relation"] == "ACTED_IN"}
    print("Excluded | relations | pairs | largest component | reachable")
    for omitted in [set(), *({p} for p in sorted(set(papers.values()))), {"Thanh Niên", "Tuổi Trẻ"}]:
        kept = (r for r in records if papers[r["url"]] not in omitted)
        total, pairs, largest, reach = measure(kept, actors)
        print(", ".join(sorted(omitted)) or "None", total, pairs, largest, f"{reach:.2%}", sep=" | ")
    total, pairs, largest, reach = measure((r for r in records if r["method"] != "reviewed"), actors)
    print("Reviewed", total, pairs, largest, f"{reach:.2%}", sep=" | ")


if __name__ == "__main__":
    main()
