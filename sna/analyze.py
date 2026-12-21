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
runs=[];summary=[]
for a,method in [('Louvain',g.community_multilevel),('Leiden',lambda:g.community_leiden(objective_function='modularity',n_iterations=-1)),('LPA',g.community_label_propagation)]:
    parts=[]
    for seed in range(10):
        ig.set_random_number_generator(random.Random(seed))
        p=method()
        parts.append(p.membership)
        runs.append([a,seed,len(p),p.modularity,max(p.sizes())])
    q=[r[3] for r in runs[-10:]]
    row=[a,st.mean(r[2] for r in runs[-10:]),st.mean(q),st.stdev(q),st.mean(ig.compare_communities(x,y,method='adjusted_rand') for x,y in itertools.combinations(parts,2))]
    print(row);summary.append(row)
save('runs','method seed groups Q largest',runs)
save('summary','method mean_groups mean_Q sd_Q mean_ARI',summary)
d=g.degree();k=g.coreness()
b=[x*2/((n-1)*(n-2)) for x in g.betweenness()]
comp=g.connected_components()
cl=[x*(len(comp[comp.membership[i]])-1)/(n-1) if math.isfinite(x) else 0 for i,x in enumerate(g.closeness())]
counts=[Counter(c[j] for j in g.neighbors(i)) for i in V]
pc=[1-sum((v/d[i])**2 for v in counts[i].values()) if d[i] else 0 for i in V]
for x in [d,b,cl,k,pc]:
    print([(name(i),round(x[i],5)) for i in sorted(V,key=x.__getitem__,reverse=True)[:3]])
print('actors',[(name(i),b[i],len(counts[i])) for i in sorted(actors,key=b.__getitem__,reverse=True)[:5]])
save('metrics','id name type rank pagerank actor degree degree_norm betweenness closeness core group participation neighbor_groups internal_degree',[[r['id'],name(i),r['type'],r['rank'],r['pagerank'],int(i in actors),d[i],d[i]/(n-1),b[i],cl[i],k[i],c[i],pc[i],len(counts[i]),counts[i][c[i]]] for i,r in enumerate(nodes)])
groups=[]
for group in sorted(set(c)):
    ids=[i for i in V if c[i]==group]
    cores=g.induced_subgraph(ids).coreness()
    top=sorted(zip(ids,cores),key=lambda t:(-t[1],-counts[t[0]][group],t[0]))
    groups.append([group,len(ids),max(cores),cores.count(max(cores)),name(ids[0]),' | '.join(name(i) for i,v in top if v==max(cores))[:250]])
save('cores','group size local_core core_size best_PR core_examples',groups)
def size(remove):
    h=g.copy();h.delete_vertices(list(remove))
    sizes=h.connected_components().sizes()
    return max(sizes),sum(x*(x-1)//2 for x in sizes)
L,P=size([])
print('base',L,P)
tests=[]
rng=random.Random(42)
for m in [1,10,50]:
    for label,order in [('PR',V),('degree',sorted(V,key=d.__getitem__,reverse=True)),('between',sorted(V,key=b.__getitem__,reverse=True)),('random',None)]:
        vals=[size(order[:m])] if order is not None else [size(rng.sample(V,m)) for _ in range(100)]
        l,p=map(st.mean,zip(*vals))
        row=[label,m,l,L-l,100*(1-p/P)]
        tests.append(row);print(row)
save('impact','selection removed largest lost_from_largest lost_pair_percent',tests)
cuts=[]
for i in g.articulation_points():
    if comp.membership[i]!=comp.sizes().index(L):continue
    l,p=size([i])
    cuts.append([name(i),nodes[i]['id'],L-l-1,P-p-L+1])
cuts.sort(key=lambda r:-r[-1])
save('cuts','name id detached_nodes disconnected_surviving_pairs',cuts)
print(len(cuts),cuts[:3])
