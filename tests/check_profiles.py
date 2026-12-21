from collections import deque
from math import isclose
from backend.engine import Cinema
from backend.profiles import Profiles


def verify_cores(graph, cores):
    for k in range(max(cores.values())+2):
        degree = {u:len(links) for u,links in graph.items()}
        queue = deque(u for u in degree if degree[u]<k)
        while queue:
            u = queue.popleft()
            del degree[u]
            for v in graph[u]:
                if v in degree:
                    degree[v] -= 1
                    if degree[v] == k-1:
                        queue.append(v)
        assert set(degree) == {u for u in graph if cores[u]>=k}


def check():
    cinema = Cinema()
    profiles = Profiles(cinema)
    assert all(len(links)==int(cinema.nodes[u]["degree"]) for u,links in profiles.base.items())
    verify_cores(profiles.base, profiles.base_core)
    verify_cores(profiles.actors, profiles.cores)
    ordered = sorted(profiles.base, key=cinema.rank)
    assert isclose(sum(float(cinema.nodes[k]["pagerank"]) for k in ordered), 1, abs_tol=1e-9)
    for board, keys, question in [
        (profiles.top_nodes, ordered, "Top 10 PageRank"),
        (profiles.top_actors, [k for k in ordered if k in profiles.actors], "Top 10 diễn viên theo PageRank"),
    ]:
        assert [v["id"] for v in board] == keys[:10]
        assert [v["id"] for v in cinema.ask(question)["nodes"]] == keys[:10]
        for row in board:
            profile = profiles.profile(row["id"])
            for view in (profile["base"], profile["cast"]):
                if view:
                    assert row["rank"] == view["rank"] == cinema.rank(row["id"])
                    assert row["pagerank"] == view["pagerank"] == float(cinema.nodes[row["id"]]["pagerank"])
    assert not profiles.search("zzzzzzz999")
    assert profiles.profile("unknown") is None
    van = profiles.profile(profiles.search("ngo thanh van")[0]["id"])
    assert van["base"] and van["cast"]["core"]>=3
    assert van["id"]==profiles.search("Veronica Ngo")[0]["id"]
    will = profiles.profile(profiles.search("Will Smith")[0]["id"])
    assert will["base"]["degree"]>=2 and will["cast"]["degree"]>=2
    for k in profiles.actors:
        peers = set()
        for a,r,f in profiles.credits[k]:
            if r=="ACTED_IN":
                peers.update(v for v,role,_ in profiles.credits[f] if role==r and v!=k)
        assert peers==profiles.actors[k]
    print("Profiles OK",len(profiles.base),len(profiles.actors))


if __name__ == "__main__":
    check()
