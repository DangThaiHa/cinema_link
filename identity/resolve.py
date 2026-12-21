import csv, gzip, hashlib, json
from collections import defaultdict,Counter
from pathlib import Path
import networkx as nx
from backend.engine import Cinema,DATA,ROOT,normalize
from backend.profiles import Profiles
raw=ROOT/'raw_identity'
results=ROOT/'results'
def read(path):
    with (gzip.open if path.suffix=='.gz' else open)(path,'rt',encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
def save(path,fields,rows):
    with (gzip.open if path.suffix=='.gz' else open)(path,'wt',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(fields.split());w.writerows(rows)
nodes={r['id']:(r['name'],r['type']) for r in read(raw/'pagerank.csv')}
refs=read(raw/'evidence.csv.gz')
rules=defaultdict(dict)
aliases=defaultdict(set)
for r in read(ROOT/'identity/identity.csv'):
    old=r['original_id']
    label=r['canonical']
    kind=nodes[old][1]
    key=kind+'-'+hashlib.sha256((old+'|'+r['variant']).encode()).hexdigest()[:24]
    assert r['url'] not in rules[old] and nodes.get(key,(label,kind))==(label,kind)
    rules[old][r['url']]=key
    nodes[key]=(label,kind)
    aliases[key].update([nodes[old][0],*r['aliases'].split('|')])
seen=set()
for r in refs:
    for field in ['source','target']:
        old=r[field]
        if old in rules:
            r[field]=rules[old][r['url']]
            seen.add((old,r['url']))
assert seen=={(k,url) for k in rules for url in rules[k]}
for old in rules:del nodes[old]
# Only reviewed spelling pairs sharing the same film and role.
credits=defaultdict(set)
for r in refs:credits[r['source']].add((r['relation'],r['target']))
for a,b in [('M Gani','M. Gani'),('Jon M Chu','Jon M. Chu'),('Gina Prince Bythewood','Gina Prince-Bythewood'),('Jean-Francois Richet','Jean-François Richet'),('Ruben Ostlund','Ruben Östlund'),('M Night Shyamalan','M. Night Shyamalan'),('Dan Kwan','Daniel Kwan')]:
    x,y=([k for k,v in nodes.items() if v==(s,'PERSON')] for s in (a,b))
    if len(x)!=1 or len(y)!=1 or not credits[x[0]]&credits[y[0]]:continue
    for r in refs:
        for field in ['source','target']:
            if r[field]==x[0]:r[field]=y[0]
    aliases[y[0]].add(a);del nodes[x[0]]
for r in read(ROOT/'identity/names.csv'):
    k=r['id']
    assert nodes[k][0]==r['canonical']
    aliases[k].update(r['aliases'].split('|'))
redirect={}
for row in read(ROOT/'identity/merges.csv'):
    a,b=row['old_id'],row['id']
    assert nodes[a]==(row['old_name'],'PERSON') and nodes[b]==(row['canonical'],'PERSON')
    redirect[a]=b
assert not set(redirect).intersection(redirect.values())
for a,b in redirect.items():
    aliases[b].update(aliases.pop(a,set()))
    aliases[b].add(nodes.pop(a)[0])
for r in refs:
    for field in ['source','target']:
        r[field]=redirect.get(r[field],r[field])
    assert r['source']!=r['target']
save(DATA/'aliases.csv','id canonical alias',[(k,nodes[k][0],a) for k in sorted(aliases) for a in sorted(aliases[k]) if a])
fields='source relation target url evidence method date'
save(DATA/'evidence.csv.gz',fields,([r[f] for f in fields.split()] for r in refs))
ev=defaultdict(list)
for r in refs:ev[r['source'],r['relation'],r['target']].append(r['url'])
save(DATA/'edges.csv','source relation target articles passages', [(*e,len(set(urls)),len(urls)) for e,urls in sorted(ev.items())])
g=nx.Graph();dg=nx.DiGraph()
for a,r,b in sorted(ev):
    g.add_edge(a,b);dg.add_edge(a,b,weight=dg.get_edge_data(a,b,{}).get('weight',0)+1)
assert set(g)==set(nodes)
pr=nx.pagerank(dg,tol=1e-13,max_iter=300)
from analysis.partition import leiden_groups
groups=leiden_groups(g,pr)
save(DATA/'pagerank.csv','rank id name type pagerank degree',[(i,k,*nodes[k],pr[k],g.degree[k]) for i,k in enumerate(sorted(pr,key=lambda k:(-pr[k],k)),1)])
save(DATA/'communities.csv','community id type name',[(i,k,nodes[k][1],nodes[k][0]) for i,group in enumerate(groups,1) for k in sorted(group)])
c=Cinema();p=Profiles(c)
save(results/'actors.csv','name id degree k_core pagerank rank',[(c.name(k),k,len(p.actors[k]),p.cores[k],pr[k],c.rank(k)) for k in sorted(p.actors,key=c.rank)])
hubs=[]
for i,group in enumerate(groups,1):
    k=min(group,key=lambda v:(-p.internal[v],c.rank(v)))
    hubs.append((i,len(group),c.name(k),p.internal[k],k))
save(results/'hubs.csv','community size hub internal_degree id',hubs)
report=dict(algorithm="Leiden",nodes=len(nodes),relations=len(ev),evidence=len(refs),groups=len(groups),actors=len(p.actors),alias_count=sum(len(v-{''}) for v in aliases.values()),split=len(rules),modularity=nx.community.modularity(g,groups))
print(report)
(results/'identity.json').write_text(json.dumps(report,indent=2))
stats=json.loads((results/'graph.json').read_text())
stats.update(nodes=len(nodes),edges=len(ev),evidence=len(refs),types=Counter(t for _,t in nodes.values()),relations=Counter(r for _,r,_ in ev),communities=len(groups),modularity=report['modularity'])
(results/'graph.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2))
save(results/'ambiguous.csv','term id canonical type context code',[(term,k,c.name(k),nodes[k][1],c.hint(k),c.code(k)) for term,ids in sorted(c.labels.items()) if len(ids)>1 for k in sorted(ids)])
