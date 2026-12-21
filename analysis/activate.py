import csv,json
from collections import Counter,defaultdict
from backend.engine import ROOT,DATA,rows
from backend.profiles import core_numbers
def read(path):
    with open(ROOT/path,encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def write(path,header,lines):
    with open(ROOT/path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(header.split());w.writerows(lines)
nodes={r['id']:r for r in rows('pagerank.csv')}
g=defaultdict(set)
for r in rows('edges.csv'):
    a,b=r['source'],r['target']
    g[a].add(b);g[b].add(a)
base=read('comparison/louvain/communities.csv')
old={r['id']:int(r['community']) for r in base}
part=read('analysis/leiden_groups.csv')
group={r['id']:int(r['leiden']) for r in part}
assert set(group)==set(old)==set(g)==set(nodes)
def quality(labels):
    degree=Counter()
    for k in g:degree[labels[k]]+=len(g[k])
    m=sum(degree.values())
    return sum(labels[k]==labels[v] for k in g for v in g[k])/m-sum((d/m)**2 for d in degree.values())
q=quality(group)
best=max((r for r in read('analysis/runs.csv') if r['method']=='Leiden'),key=lambda r:float(r['Q']))
assert abs(q-float(best['Q']))<1e-9
groups=defaultdict(set)
for k,v in group.items():groups[v].add(k)
write('data/communities.csv','community id type name',[(group[k],k,nodes[k]['type'],nodes[k]['name']) for k in sorted(g,key=lambda k:(group[k],k))])
metrics=read('comparison/louvain/metrics.csv')
assert {r['id'] for r in metrics}==set(g)
for r in metrics:
    k=r['id'];counts=Counter(group[v] for v in g[k])
    r.update(group=group[k],neighbor_groups=len(counts),internal_degree=counts[group[k]],participation=1-sum((n/len(g[k]))**2 for n in counts.values()))
write('analysis/metrics.csv',' '.join(metrics[0]),[r.values() for r in metrics])
hubs=[];cores=[]
for i,ids in sorted(groups.items()):
    sub={k:g[k]&ids for k in ids}
    core=core_numbers(sub)
    rank=lambda k:int(nodes[k]['rank'])
    order=lambda k:(-len(sub[k]),rank(k))
    hub=min(ids,key=order)
    hubs.append([i,len(ids),nodes[hub]['name'],len(sub[hub]),hub])
    h=max(core.values());deep=sorted([k for k in ids if core[k]==h],key=order)
    cores.append([i,len(ids),h,len(deep),nodes[min(ids,key=rank)]['name'],' | '.join(nodes[k]['name'] for k in deep[:10])])
write('results/hubs.csv','community size hub internal_degree id',hubs)
write('analysis/cores.csv','group size local_core core_size best_PR core_examples',cores)
for file,key in [('graph','communities'),('identity','groups')]:
    path=ROOT/'results'/(file+'.json')
    obj=json.loads(path.read_text());obj.update({key:len(groups)},algorithm='Leiden',seed=int(best['seed']),modularity=q)
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2))
write('comparison/summary.csv','method seed groups Q largest',[['Leiden',best['seed'],len(groups),q,max(map(len,groups.values()))],['Louvain',42,len(set(old.values())),quality(old),max(Counter(old.values()).values())]])
print(hubs[:4],q,quality(old))
