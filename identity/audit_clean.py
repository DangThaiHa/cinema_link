from backend.engine import *
from collections import Counter
from itertools import combinations
from pathlib import Path
from difflib import SequenceMatcher
def read(path):
    return list(csv.DictReader(open(path,encoding='utf-8-sig')))
c=Cinema()
base={r['id']:r for r in read('raw_identity/pagerank.csv')}
merge=read('identity/merges.csv')
old=defaultdict(set)
with gzip.open('raw_identity/evidence.csv.gz','rt',encoding='utf-8-sig') as f:
    for r in csv.DictReader(f):
        old[r['source']].add((r['relation'],r['target'],r['url']))
def audit(row):
    a,b=row['old_id'],row['id']
    common={(r,t) for r,t,u in old[a]}&{(r,t) for r,t,u in old[b]}
    return ['same_credit' if common else 'name_context', ' | '.join(sorted({base[t]['name'] for _,t in common})), ' | '.join(sorted({u for _,_,u in old[a]})), ' | '.join(sorted({u for _,_,u in old[b]}))]
with open('results/audit.csv','w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow([*merge[0],'basis','common_titles','urls_old','urls_kept'])
    for row in merge:w.writerow([*row.values(),*audit(row)])
print(Counter(audit(r)[0] for r in merge))
assert all(sum(c.nodes[k]['type']=='PERSON' for k in v)<=1 for v in c.labels.values())
assert all(k in c.nodes for k in (r['id'] for r in merge))
assert all(r['old_id'] not in c.nodes for r in merge)
assert len(read('results/review92.csv'))==92
assert len(c.refs)==len(list(rows('edges.csv')))
assert sum(int(e['passages']) for e in rows('edges.csv'))==19817
assert len(read('analysis/metrics.csv'))==len(c.nodes)
assert len(read('analysis/leiden_groups.csv'))==len(c.nodes)
assert len(read('analysis/runs.csv'))==30
assert len(set(c.code(k) for k in c.nodes))==len(c.nodes)
assert len(read('results/actors.csv'))==6614
s=defaultdict(list)
for k in c.nodes:
    if k.startswith('PERSON'):s[normalize(c.name(k)).replace(' ','')].append(k)
with open('results/keep_separate.csv','w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['key','id','name','examples'])
    for token,ks in s.items():
        if len(ks)>1:
            for k in ks:w.writerow([token,k,c.name(k),c.hint(k)])
print('compact',sum(len(v)>1 for v in s.values()))
