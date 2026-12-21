import csv,gzip,json,random,math
from collections import defaultdict,Counter
from itertools import combinations
from pathlib import Path
import networkx as nx
import numpy as np
from scipy.sparse.csgraph import dijkstra
from graph import D,R,write,load,key,canon
def read(path):
 with path.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def distances(g):
 a=nx.to_scipy_sparse_array(g,format='csr',dtype='float64',weight=None)
 a.indices=a.indices.astype('int32')
 a.indptr=a.indptr.astype('int32')
 total=0.;diam=0
 for i in range(0,len(g),128):
  m=dijkstra(a,indices=np.arange(i,min(i+128,len(g))),directed=True,unweighted=True)
  total+=m.sum();diam=max(diam,int(m.max()))
 return total/(len(g)*(len(g)-1)),diam
def metrics(g):
 main=g.subgraph(max(nx.connected_components(g),key=len)).copy()
 mean,diam=distances(main);cl=nx.average_clustering(main)
 rows=[]
 for seed in range(10):
  tmp=main.copy()
  swaps=nx.connected_double_edge_swap(tmp,nswap=3*main.size(),seed=seed)
  assert dict(tmp.degree)==dict(main.degree) and nx.is_connected(tmp)
  # Random, connected, degree-preserving controls use a sample of roots.
  roots=random.Random(seed).sample(sorted(tmp),min(200,len(tmp)))
  dist=np.mean([sum(nx.single_source_shortest_path_length(tmp,x).values())/(len(tmp)-1) for x in roots])
  rows.append([seed,swaps,nx.average_clustering(tmp),float(dist),len(roots)])
 write(R/'random.csv','seed swaps clustering mean_distance roots',rows)
 c0=float(np.mean([r[2] for r in rows]));l0=float(np.mean([r[3] for r in rows]))
 return dict(actors=len(g),pairs=g.size(),components=nx.number_connected_components(g),largest=len(main),diameter=diam,mean=mean,clustering=cl,null_mean=l0,null_clustering=c0,sigma=cl/c0/(mean/l0) if c0 else None)
def compare(ds):
 rows=[]
 for d in ds:
  if d['paper']!='The Times of India' or not d['ref']:continue
  pred={(key(n),r) for n,r,t in d['roles'] if r in ('ACTED_IN','DIRECTED')}
  ref={(key(n),r)for n,r in d['ref']}
  for typ in ['PERSON','ACTED_IN','DIRECTED','ALL']:
   if typ=='PERSON':p={a for a,r in pred};q={a for a,r in ref}
   else:p={x for x in pred if x[1]==typ or typ=='ALL'};q={x for x in ref if x[1]==typ or typ=='ALL'}
   rows.append((d['url'],typ,len(p&q),len(p-q),len(q-p)))
 write(R/'comparison.csv','url kind TP FP FN',rows)
 summary=[]
 for typ in ['PERSON','ACTED_IN','DIRECTED','ALL']:
  sub=[x[2:] for x in rows if x[1]==typ];t,p,n=map(int,np.sum(sub,axis=0))
  summary.append([typ,len(sub),t,p,n,t/(t+p),t/(t+n),2*t/(2*t+p+n)])
 write(R/'scores.csv','kind articles TP FP FN precision recall F1',summary)
 print(summary)
def main():
 nodes={x['id']:x for x in read(D/'pagerank.csv')}
 g=nx.Graph();cast=defaultdict(set)
 for e in read(D/'edges.csv'):
  if e['relation']=='ACTED_IN':cast[e['target']].add(e['source'])
 for people in cast.values():
  g.add_nodes_from(sorted(people));g.add_edges_from(combinations(sorted(people),2))
 cores=nx.core_number(g)
 write(R/'actors.csv','name id degree k_core pagerank rank',[(nodes[k]['name'],k,g.degree[k],cores[k],nodes[k]['pagerank'],nodes[k]['rank']) for k in sorted(g,key=lambda k:int(nodes[k]['rank']))])
 compare(load())
 result=metrics(g)
 print(result)
 (R/'network.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':main()
