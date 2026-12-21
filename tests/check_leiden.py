import csv
from backend.engine import Cinema,ROOT,rows
from backend.profiles import Profiles
def load(path):
    with open(ROOT/path,encoding='utf-8-sig') as f:return list(csv.DictReader(f))
c=Cinema()
p=Profiles(c)
assert len(p.groups)==249 and len(set(c.louvain.values()))==227
for r in load('analysis/leiden_groups.csv'):
    k=r['id']
    assert c.nodes[k]['community']==r['leiden'] and c.louvain[k]==r['original']
    assert len(p.groups[r['leiden']])==int(r['size'])
for r in load('analysis/metrics.csv'):
    k=r['id']
    assert c.nodes[k]['community']==r['group'] and int(r['internal_degree'])==p.internal[k]
    assert float(r['pagerank'])==float(c.nodes[k]['pagerank'])
assert 'Leiden 4' in c.ask('Netflix thuộc cộng đồng nào?')['answer']
assert 'Louvain 9' in c.ask('Louvain của Netflix')['answer']
print('Leiden and Louvain OK',len(c.nodes))
