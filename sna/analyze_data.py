import igraph as ig,random,csv,statistics as st,itertools,math
from collections import Counter
def read(file):
    return list(csv.DictReader(open(('../data/' if file in ['edges','pagerank','communities'] else '')+file+'.csv',encoding='utf-8-sig')))
def save(file,header,rows):
    with open(file+'.csv','w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(header.split());w.writerows(rows)
nodes=read('pagerank')
ix={r['id']:i for i,r in enumerate(nodes)}
n=len(nodes)
V=range(n)
edges=read('edges')
actors={ix[e['source']] for e in edges if e['relation']=='ACTED_IN'}
g=ig.Graph(n,[(ix[e['source']],ix[e['target']]) for e in edges]).simplify()
def name(i):return nodes[i]['name']
ref={r['id']:int(r['community']) for r in read('communities')}
c=[ref[r['id']] for r in nodes]
print(g.summary(),len(set(c)),g.modularity(c))
