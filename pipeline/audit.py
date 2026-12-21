from graph import *
from collections import Counter
from urllib.parse import urlparse
def audit():
 docs=load()
 labels,ev=make_graph(docs)
 urls={x['url']:x for x in docs}
 assert all(urlparse(u).hostname in ['www.theguardian.com','timesofindia.indiatimes.com','indianexpress.com','thanhnien.vn','tuoitre.vn'] for u in urls)
 assert len(urls)==len(docs)==len(set(x['sha'] for x in docs))
 assert all(x['date']<='2026-12-17' and len(x['body'].split())>=120 for x in docs)
 full=set(ev)
 rule_edges={e for e,refs in ev.items() if any(m!='reviewed' for m,_,_ in refs.values())}
 stats=[]
 for title,edges in [('rules',rule_edges),('combined',full)]:
  g=nx.Graph();casts=defaultdict(set)
  for a,r,b in sorted(edges):
   if r=='ACTED_IN':casts[b].add(a)
  for v in casts.values():g.add_nodes_from(v);g.add_edges_from(combinations(v,2))
  stats.append([title,len({x for a,r,b in edges for x in (a,b)}),len(edges),len(set(r for a,r,b in edges)),len(g),g.size(),len(max(nx.connected_components(g),key=len))])
 write(R/'enrichment.csv','stage nodes edges types actors pairs largest',stats)
 print(stats,Counter(m for items in ev.values() for m,_,_ in items.values()))
 subset=random.Random(21020266).sample(sorted(ev),150)
 rows=[]
 for i,e in enumerate(subset,1):
  a,r,b=e;u=next(iter(ev[e]));method,proof,date=ev[e][u];doc=urls[u]
  if method in ('credits','text'):
   raw=next((row for person,role,row in doc['roles'] if canon(re.sub('^Voices? of ','',person))==labels[a][0]),proof)
   proof=raw if len(raw.split())<25 else proof
  rows.append([i,labels[a][0],r,labels[b][0],u,method,proof])
 write(R/'sample.csv','id source relation target url method fragment',rows)
 methods=Counter()
 for e,records in ev.items():
  for url,(method,proof,date) in records.items():
   assert url in urls and proof and date==urls[url]['date']
   methods[method]+=1
 print(methods)
if __name__=='__main__':audit()
