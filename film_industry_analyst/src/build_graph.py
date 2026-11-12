"""Kiểm tra quan hệ, hợp nhất thực thể và ghi các CSV của đồ thị.

Đọc dữ liệu đã trích xuất cùng ontology và alias; tạo nodes.csv, edges.csv,
build_report.json và entity_merge_report.csv trong data/graph.
"""
import argparse
import csv
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

import yaml
from rapidfuzz import fuzz
from unidecode import unidecode

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / "data" / "extracted" / "extractions.jsonl"
DOCS = ROOT / "data" / "processed" / "docs.jsonl"
G = ROOT / "data" / "graph"
ONTO = yaml.safe_load((ROOT / "config" / "ontology.yaml").read_text(encoding="utf-8"))["relations"]
ALIASES = yaml.safe_load((ROOT / "config" / "aliases.yaml").read_text(encoding="utf-8"))

SUFFIX = {"jr", "sr", "ii", "iii", "iv"}
STOP = {"the", "a", "an", "of", "and", "for", "in", "on", "to", "film", "movie", "part"}


# Chuẩn hóa tên và văn bản
def norm(s: str) -> str:
    s = unidecode(s or "").lower().replace("&", " and ")
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def key_of(name: str, etype: str) -> str:
    if etype == "FILM":
        name = re.sub(r"\(\s*(19|20)\d{2}\s*\)", "", name)
    k = norm(name)
    return re.sub(r"^(the|a|an)\s+", "", k)


def person_tokens(key: str):
    return [t for t in key.split() if t not in SUFFIX]


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", norm(s)).strip("-")[:60] or "x"


ALIAS_LOOKUP = {}   # key -> (canonical, type)
for _t, _d in ALIASES.items():
    for canon, als in _d.items():
        for form in [canon, *(als or [])]:
            ALIAS_LOOKUP[key_of(form, _t)] = (canon, _t)


class UF:
    def __init__(self):
        self.p = {}

    def find(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[rb] = ra


# Các hàm kiểm tra quan hệ
def name_grounded(name: str, etype: str, tset: set, tnorm: str) -> bool:
    k = key_of(name, etype)
    if not k:
        return False
    if k in tnorm:
        return True
    toks = [t for t in k.split() if t not in STOP and len(t) >= 2]
    if not toks:
        return False
    hit = sum(t in tset for t in toks)
    return hit >= math.ceil(len(toks) / 2)


def in_evidence(name: str, etype: str, ev_norm: str) -> bool:
    k = key_of(name, etype)
    toks = [t for t in k.split() if t not in STOP and len(t) >= 2]
    return bool(k) and (k in ev_norm or (bool(toks) and any(f" {t} " in f" {ev_norm} " for t in toks)))


# Xây dựng đồ thị
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true", help="cả head và tail đều phải xuất hiện trong câu evidence")
    ap.add_argument("--min-docs", type=int, default=1, help="chỉ giữ cạnh xuất hiện trong >= N bài khác nhau")
    a = ap.parse_args()
    G.mkdir(parents=True, exist_ok=True)

    docs = {}
    for l in DOCS.open(encoding="utf-8"):
        d = json.loads(l)
        tn = norm(f"{d.get('title', '')} {d['text']}")
        docs[d["doc_id"]] = {"lang": d["lang"], "tnorm": tn, "tset": set(tn.split()), "url": d["url"],
                             "published": d.get("published")}

    rej = Counter()
    cands = []        # quan hệ qua V1-V4
    n_raw = 0
    for l in EXT.open(encoding="utf-8"):
        e = json.loads(l)
        doc = docs.get(e["doc_id"])
        if not doc:
            continue
        for r in e.get("relations", []):
            n_raw += 1
            if r.get("relation") not in ONTO:
                rej["V1_unknown_relation"] += 1
                continue
            if r.get("certainty") != "confirmed":
                rej["V1_rumor"] += 1
                continue
            ev = norm(r.get("evidence", ""))
            if len(ev) < 15 or not (ev in doc["tnorm"] or fuzz.partial_ratio(ev, doc["tnorm"]) >= 90):
                rej["V2_evidence_not_grounded"] += 1
                continue
            if doc["lang"] == "en":
                if not all(name_grounded(r[s], r[f"{s}_type"], doc["tset"], doc["tnorm"])
                           for s in ("head", "tail") if r[f"{s}_type"] in ("PERSON", "FILM")):
                    rej["V3_name_not_in_text"] += 1
                    continue
                hh = in_evidence(r["head"], r["head_type"], ev)
                tt = in_evidence(r["tail"], r["tail_type"], ev)
                if (a.strict and not (hh and tt)) or not (hh or tt):
                    rej["V4_endpoints_not_in_evidence"] += 1
                    continue
            cands.append((e, r))

    # Hợp nhất các cách viết khác nhau của cùng một thực thể.
    mentions = defaultdict(set)            # (surface, llm_type) -> doc_ids
    for e, r in cands:
        for s in ("head", "tail"):
            mentions[(r[s].strip(), r[f"{s}_type"])].add(e["doc_id"])

    cid_of = {}                             # (surface, llm_type) -> cluster id
    uf_keys = defaultdict(set)              # type -> keys
    for (surf, t) in mentions:
        k = key_of(surf, t)
        if k in ALIAS_LOOKUP:
            canon, at = ALIAS_LOOKUP[k]
            cid_of[(surf, t)] = ("A", at, canon)
        else:
            uf_keys[t].add(k)

    uf = UF()
    for t, keys in uf_keys.items():
        b_compact, b_sorted, b_fl = defaultdict(list), defaultdict(list), defaultdict(list)
        for k in keys:
            uf.find((t, k))
            b_compact[k.replace(" ", "")].append(k)
            if t == "PERSON":
                toks = person_tokens(k)
                b_sorted[tuple(sorted(toks))].append(k)
                if len(toks) >= 2:
                    b_fl[(toks[0], toks[-1])].append(k)
        for grp in list(b_compact.values()) + list(b_sorted.values()):
            for k2 in grp[1:]:
                uf.union((t, grp[0]), (t, k2))
        for grp in b_fl.values():           # shorter ⊂ longer
            for i in range(len(grp)):
                for j in range(i + 1, len(grp)):
                    si, sj = set(person_tokens(grp[i])), set(person_tokens(grp[j]))
                    if si <= sj or sj <= si:
                        uf.union((t, grp[i]), (t, grp[j]))
    for (surf, t) in mentions:
        if (surf, t) not in cid_of:
            cid_of[(surf, t)] = ("U", t, uf.find((t, key_of(surf, t)))[1])

    clusters = defaultdict(lambda: {"forms": Counter(), "docs": set()})
    for (surf, t), docset in mentions.items():
        c = clusters[cid_of[(surf, t)]]
        c["forms"][surf] += len(docset)
        c["docs"] |= docset

    ent_id, ent = {}, {}
    used_slugs = Counter()
    for cid, c in clusters.items():
        etype = cid[1]
        canon = cid[2] if cid[0] == "A" else sorted(c["forms"].items(), key=lambda x: (-x[1], -len(x[0])))[0][0]
        sl = f"{etype.lower()}:{slug(canon)}"
        used_slugs[sl] += 1
        if used_slugs[sl] > 1:
            sl += f"-{used_slugs[sl]}"
        ent_id[cid] = sl
        ent[sl] = {"id": sl, "name": canon, "type": etype,
                   "aliases": sorted({f for f in c["forms"] if f != canon})[:10], "docs": c["docs"]}

    # Tạo cạnh sau khi đã ánh xạ thực thể.
    edges = {}
    for e, r in cands:
        h = ent_id[cid_of[(r["head"].strip(), r["head_type"])]]
        t = ent_id[cid_of[(r["tail"].strip(), r["tail_type"])]]
        ht, tt = ent[h]["type"], ent[t]["type"]
        spec = ONTO[r["relation"]]
        if h == t:
            rej["V5_self_loop"] += 1
            continue
        if ht not in spec["head"] or tt not in spec["tail"]:
            rej["V5_type_violation"] += 1
            continue
        if not spec["directed"] and h > t:
            h, t = t, h
        k = (h, r["relation"], t)
        ed = edges.setdefault(k, {"src": h, "rel": r["relation"], "dst": t, "docs": set(), "urls": [], "evid": [],
                                  "attrs": defaultdict(set), "dates": []})
        if e["doc_id"] not in ed["docs"]:
            ed["docs"].add(e["doc_id"])
            ed["urls"].append(e["url"])
            if e.get("published"):
                ed["dates"].append(e["published"])
        if r["evidence"] not in ed["evid"]:
            ed["evid"].append(r["evidence"])
        for ak, av in (r.get("attrs") or {}).items():
            if av not in (None, "", False):
                ed["attrs"][ak].add(str(av))

    edges = {k: v for k, v in edges.items() if len(v["docs"]) >= a.min_docs}

    # Chỉ giữ các nút có ít nhất một cạnh.
    deg = Counter()
    for v in edges.values():
        deg[v["src"]] += 1
        deg[v["dst"]] += 1
    nodes = [n for n in ent.values() if deg[n["id"]] > 0]

    with (G / "nodes.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["id", "name", "type", "aliases", "n_docs", "degree"])
        for n in sorted(nodes, key=lambda x: -deg[x["id"]]):
            w.writerow([n["id"], n["name"], n["type"], " | ".join(n["aliases"]), len(n["docs"]), deg[n["id"]]])
    with (G / "edges.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["src", "dst", "rel", "n_docs", "first_date", "last_date", "attrs_json", "evidence_json", "sources_json"])
        for v in edges.values():
            w.writerow([v["src"], v["dst"], v["rel"], len(v["docs"]),
                        min(v["dates"]) if v["dates"] else "", max(v["dates"]) if v["dates"] else "",
                        json.dumps({k: sorted(s) for k, s in v["attrs"].items()}, ensure_ascii=False),
                        json.dumps(v["evid"][:3], ensure_ascii=False), json.dumps(v["urls"][:5])])
    with (G / "entity_merge_report.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["canonical", "type", "n_forms", "forms"])
        for n in ent.values():
            if n["aliases"]:
                w.writerow([n["name"], n["type"], len(n["aliases"]) + 1, " | ".join(n["aliases"])])

    report = {
        "relations_raw": n_raw, "relations_after_filters": len(cands), "rejected": dict(rej),
        "nodes": len(nodes), "edges": len(edges),
        "nodes_by_type": dict(Counter(n["type"] for n in nodes)),
        "edges_by_rel": dict(Counter(v["rel"] for v in edges.values())),
        "edges_supported_by_2plus_docs": sum(1 for v in edges.values() if len(v["docs"]) >= 2),
        "entities_merged": sum(1 for n in ent.values() if n["aliases"]),
    }
    (G / "build_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
