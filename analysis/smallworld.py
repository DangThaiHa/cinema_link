import igraph as ig,random,json,statistics,csv
from backend.profiles import Profiles
from backend.engine import Cinema
c=Cinema()
a=Profiles(c).actors
ids={k:i for i,k in enumerate(sorted(a))}
g=ig.Graph(len(ids),[(ids[u],ids[v]) for u in ids for v in sorted(a[u]) if u<v])
parts=g.connected_components()
h=parts.giant()
def measure(x):
    return x.average_path_length(),x.transitivity_avglocal_undirected(mode='zero')
dist,cl=measure(h)
rows=[]
for seed in range(10):
    ig.set_random_number_generator(random.Random(seed))
    z=h.copy()
    for i in range(3):
        old=z.copy()
        z.rewire(n=z.ecount())
        if not z.is_connected():z=old
    assert z.degree()==h.degree() and z.is_connected() and set(z.get_edgelist())!=set(h.get_edgelist())
    rows.append((seed,*measure(z)))
with open('results/random.csv','w') as f:
    w=csv.writer(f);w.writerow(['seed','mean_distance','clustering']);w.writerows(rows)
dl,cc=map(statistics.mean,zip(*(r[1:] for r in rows)))
counts=[int(v) for _,_,v in h.path_length_hist().bins()]
out=dict(actors=len(a),pairs=g.ecount(),components=len(parts),largest=h.vcount(),largest_edges=h.ecount(),diameter=len(counts),distance_counts=counts,mean=dist,clustering=cl,null_mean=dl,null_clustering=cc,sigma=(cl/cc)/(dist/dl),reachable=sum(i*(i-1) for i in parts.sizes())/len(a)/(len(a)-1),mean_connected=g.average_path_length(),core=max(g.coreness()))
print(out)
open('results/network.json','w').write(json.dumps(out,indent=2))
