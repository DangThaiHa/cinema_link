from collections import defaultdict
from itertools import combinations
from heapq import heappop, heappush
import random
from backend.engine import Cinema

def distance(graph,start,end):
    queue=[(0,start)]
    seen=set()
    while queue:
        cost,node=heappop(queue)
        if node==end:
            return cost
        if node not in seen:
            seen.add(node)
            for neighbor in graph[node]-seen:
                heappush(queue,(cost+1,neighbor))
    return None

def compare():
    engine=Cinema()
    graph=defaultdict(set)
    actors=set()
    for edges in engine.by_film.values():
        cast=[e[0] for e in edges if e[1]=="ACTED_IN" and engine.valid(e)]
        actors.update(cast)
        for a,b in combinations(cast,2):
            graph[a].add(b)
            graph[b].add(a)
    rng=random.Random(42)
    people=sorted(actors)
    connected=0
    for _ in range(100):
        a,b=rng.sample(people,2)
        expected=distance(graph,a,b)
        result=engine.actor_path(a,b)
        assert result.get("steps")==expected,(engine.name(a),engine.name(b))
        connected+=int(expected is not None)
    print("100/100 OK",connected,"connected,",100-connected,"disconnected")

if __name__=="__main__":
    compare()
