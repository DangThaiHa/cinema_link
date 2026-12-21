import csv
from collections import defaultdict
from pathlib import Path
from backend.engine import Cinema, rows
from backend.profiles import Profiles

def check():
    c = Cinema()
    p = Profiles(c)
    scores = {k: float(c.nodes[k]['pagerank']) for k in p.base}
    links = defaultdict(list)
    for row in rows('edges.csv'):
        links[row['source']].append(row['target'])
    lost = sum(v for k,v in scores.items() if not links[k])
    update = dict.fromkeys(scores, (0.15 + 0.85 * lost)/len(scores))
    for k, targets in links.items():
        for v in targets:
            update[v] += 0.85 * scores[k] / len(targets)
    assert sum(abs(update[k]-v) for k,v in scores.items()) < len(scores)*1e-12
    assert all(c.rank(k)==i for i,k in enumerate(sorted(scores,key=lambda k:(-scores[k],k)),1))
    results = Path(__file__).resolve().parents[1]/'results'
    with open(results/'actors.csv',encoding='utf-8-sig') as f:
        actors = list(csv.DictReader(f))
    assert [r['id'] for r in actors] == sorted(p.actors, key=c.rank)
    for r in actors:
        k = r['id']
        assert int(r['rank']) == c.rank(k) and float(r['pagerank']) == scores[k]
        assert int(r['k_core']) == p.cores[k] and int(r['degree']) == len(p.actors[k])
    with open(results/'hubs.csv',encoding='utf-8-sig') as f:
        hubs = list(csv.DictReader(f))
    for r in hubs:
        assert p.original(r['id'])['leaders'] == [r['hub']]
    print('PageRank OK', len(scores), 'nodes,', len(actors), 'actors,', len(hubs), 'hubs')

if __name__=='__main__':
    check()
