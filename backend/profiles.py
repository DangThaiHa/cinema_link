from functools import lru_cache
from collections import Counter, defaultdict, deque
from heapq import heapify, heappop, heappush
from backend.engine import rows, other, normalize, ROLE


def core_numbers(graph):
    degree = {u: len(v) for u, v in graph.items()}
    queue = [(d, u) for u, d in degree.items()]
    heapify(queue)
    cores = {}
    while queue:
        d, u = heappop(queue)
        if u in cores:
            continue
        cores[u] = d
        for v in graph[u]:
            if degree[v] > d and v not in cores:
                degree[v] -= 1
                heappush(queue, (degree[v], v))
    return cores


def measures(graph, key, cores):
    near = graph[key]
    degree = len(near)
    triangles = sum(len(graph[v] & near) for v in near)//2
    distance = {key: 0}
    queue = deque([key])
    while queue:
        u = queue.popleft()
        for v in graph[u]:
            if v not in distance:
                distance[v] = distance[u]+1
                queue.append(v)
    size = len(distance)
    return dict(size=len(graph), degree=degree, core=cores[key], component=size,
                clustering=2*triangles/(degree*(degree-1)) if degree>1 else 0,
                centrality=degree/(len(graph)-1), eccentricity=max(distance.values()),
                mean=sum(distance.values())/(size-1) if size>1 else None)


class Profiles:
    def __init__(self, cinema):
        self.c = cinema
        self.base = {k:set() for k,n in cinema.nodes.items() if "rank" in n}
        self.incoming, self.outgoing = Counter(), Counter()
        for e in rows("edges.csv"):
            a,b = e["source"], e["target"]
            self.base[a].add(b)
            self.base[b].add(a)
            self.incoming[b] += 1
            self.outgoing[a] += 1
        self.base_core = core_numbers(self.base)
        self.groups = defaultdict(list)
        self.internal = {}
        for k, neighbors in self.base.items():
            group = cinema.nodes[k]["community"]
            self.groups[group].append(k)
            self.internal[k] = sum(cinema.nodes[v]["community"]==group for v in neighbors)

        self.credits = {k: [e for e in edges if cinema.valid(e)] for k, edges in cinema.adj.items()}
        self.actors = {}
        for film in cinema.by_film:
            cast = {a for a,r,f in self.credits[film] if r=="ACTED_IN" and f==film}
            for a in cast:
                self.actors.setdefault(a,set()).update(cast-{a})
        self.cores = core_numbers(self.actors)
        order = sorted(self.base, key=cinema.rank)
        def ranking(keys):
            return [dict(id=k, name=cinema.name(k), type=cinema.nodes[k]["type"],
                         rank=cinema.rank(k), pagerank=float(cinema.nodes[k]["pagerank"]),
                         degree=len(self.base[k])) for k in keys[:10]]
        self.top_nodes = ranking(order)
        self.top_actors = ranking([k for k in order if k in self.actors])
        self.people = []
        for k,n in cinema.nodes.items():
            if not self.credits.get(k):
                continue
            roles = sorted({ROLE[e[1]] for e in self.credits[k] if e[0]==k})
            self.people.append(dict(id=k, name=n["name"], actor=k in self.actors,
                                    type=n["type"], roles=roles, degree=len(self.actors.get(k,()))))
        self.people.sort(key=lambda p:(cinema.rank(p["id"]),p["name"]))

        self.search_index = [
            (p, cinema.code(p["id"]), normalize(p["name"]),
             tuple(normalize(a) for a in cinema.aliases.get(p["id"], ())))
            for p in self.people
        ]
        self.profile = lru_cache(maxsize=128)(self.profile)

    def search(self, query):
        term = normalize(query)
        if not term:
            return self.people[:12]
        exact = self.c.labels.get(term, set())
        if "+" in query:
            exact = {k for k in exact if "+" in self.c.name(k)}
        # Within each bucket the original PageRank order is preserved.
        buckets = [[], [], [], []]
        for person, code, name, aliases in self.search_index:
            matched = person["id"] in exact or term == code
            index = (0 if matched else 2) + int(not name.startswith(term))
            if len(buckets[index]) == 12:
                continue
            if matched or term in name or any(term in a for a in aliases):
                buckets[index].append(person)
        matches = []
        for index, bucket in enumerate(buckets):
            for person in bucket[:12-len(matches)]:
                k = person["id"]
                matches.append(dict(person, exact=index < 2,
                                    aliases=self.c.aliases.get(k, []), hint=self.c.hint(k)))
        return matches

    def original(self, k):
        n = self.c.nodes[k]
        group = self.groups[n["community"]]
        top = max(self.internal[v] for v in group)
        leaders = [self.c.name(min((v for v in group if self.internal[v]==top), key=self.c.rank))]
        return dict(**measures(self.base,k,self.base_core), pagerank=float(n["pagerank"]), rank=int(n["rank"]),
                    community=n["community"], louvain=self.c.louvain.get(k), group_size=len(group), inside=self.internal[k],
                    leaders=leaders, max_inside=top, incoming=self.incoming[k], outgoing=self.outgoing[k])

    def network(self, k):
        if not self.credits.get(k):
            return None
        c = self.c
        edges = sorted(self.credits[k], key=lambda e: (c.rank(other(k, e)), e[1], other(k, e)))
        nodes = dict.fromkeys([k] + [other(k, e) for e in edges])
        return dict(context=k, nodes=[c.nodes[v] for v in nodes],
                    edges=[dict(source=a, target=b, role=r, label=ROLE[r]) for a,r,b in edges],
                    sources=[c.refs[e] for e in edges])

    def profile(self, k):
        c = self.c
        if k not in c.nodes or not self.credits.get(k):
            return None
        base = self.original(k) if k in self.base else None
        cast = None
        if k in self.actors:
            cast = dict(**measures(self.actors,k,self.cores), pagerank=base["pagerank"], rank=base["rank"])
        links = []
        for edge in self.credits[k]:
            v = other(k,edge)
            item = dict(id=v, name=c.name(v), kind=c.nodes[v]["type"], role=edge[1],
                        label=ROLE[edge[1]], outgoing=edge[0]==k, ref=c.refs[edge], partners=[])
            if item["kind"]=="FILM" and c.nodes[k]["type"]=="PERSON":
                for pair in self.credits[v]:
                    u,r,f = pair
                    if u!=k and f==v and c.nodes[u]["type"]=="PERSON":
                        item["partners"].append(dict(id=u,name=c.name(u),role=r,label=ROLE[r],ref=c.refs[pair]))
                item["partners"].sort(key=lambda p:(p["role"]!="ACTED_IN", p["name"]))
            links.append(item)
        links.sort(key=lambda e:(e["role"]!="ACTED_IN",e["name"]))
        return dict(id=k,aliases=c.aliases[k],code=c.code(k),name=c.name(k),type=c.nodes[k]["type"],base=base,cast=cast,links=links)
