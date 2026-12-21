import csv,gzip,hashlib,json,re,unicodedata,random
from pathlib import Path
from collections import Counter,defaultdict
from itertools import combinations
import networkx as nx
from prose import prose
from osc import nominees
from parse import key,clean,name,good
D=Path('CinemaLink/data')
R=Path('CinemaLink/results')
R.mkdir(exist_ok=True)
def write(path,header,rows):
 with (gzip.open(path,'wt',encoding='utf-8-sig',newline='') if str(path).endswith('.gz') else open(path,'w',encoding='utf-8-sig',newline='')) as fp:
  w=csv.writer(fp);w.writerow(header.split());w.writerows(rows)
def load():
 picked=json.load(open('picked.json'))
 docs=sorted((json.loads(x.read_text()) for x in Path('docs').glob('*.json')),key=lambda d:(d['url'] not in picked.values(),d['url']))
 seen=set();out=[]
 for d in docs:
  if d['sha'] in seen or len(d['body'].split())<120:continue
  seen.add(d['sha']);out.append(d)
 manifest=Path("selected.txt")
 if manifest.exists():
  allowed=set(manifest.read_text().splitlines())
  out=[d for d in out if d['url'] in allowed]
 return out
def canon(s):
 s=name(s)
 return {'Amazon Prime Video':'Prime Video','Robert Downey Jr.':'Robert Downey Jr','Don Lee':'Ma Dong Seok','Veronica Ngo':'Ngô Thanh Vân','Chloe Zhao':'Chloé Zhao','Bong Joon Ho':'Bong Joon-ho','Bong Joon-Ho':'Bong Joon-ho'}.get(s,s)
def make_graph(docs):
 labels={};evidence=defaultdict(dict)
 def node(kind,v):
  v=canon(v)
  tag=unicodedata.normalize('NFC',v).casefold()
  if kind=='FILM':tag=key(v)
  ident=kind+'-'+hashlib.sha256(tag.encode()).hexdigest()[:24]
  labels.setdefault(ident,(v,kind))
  return ident
 def add(d,a,r,b,ev,method):
  if not a or not b or not ev:return
  left='ORG' if r=='DISTRIBUTED' or a=='20th Century Studios' else 'FILM' if r in ('STREAMS_ON','COMPETED_WITH') or (r=='WON_AWARD' and a in ('Oppenheimer','Parasite')) else 'PERSON'
  right={'HEADS':'ORG','STREAMS_ON':'ORG','REPLACED':'PERSON','WON_AWARD':'AWARD','NOMINATED_FOR':'AWARD'}.get(r,'FILM')
  if r in ('SIGNED_WITH','STUDIO_DEAL','ACQUIRED','ACQUIRED_RIGHTS','FINANCED'):
   left='PERSON' if r=='SIGNED_WITH' else 'ORG'
   right='FILM' if r in ('ACQUIRED_RIGHTS','FINANCED') else 'ORG'
  edge=node(left,a),r,node(right,b)
  evidence[edge].setdefault(d['url'],(method,ev,d['date']))
 picks=json.load(open('picked.json'));urls={d['url']:d for d in docs}
 for d in docs:
  for a,r,b,frag in prose(d):
   add(d,a,r,b,frag,'prose')
 for line in Path('reviewed.tsv').read_text().splitlines():
  code,a,r,b,term=line.split('|');d=urls.get(picks[code])
  if not d:continue
  text=d['body'];idx=text.find(term)
  if idx<0:print('Check evidence',code,term);continue
  words=text[:idx].split()[-4:]+text[idx:].split()[:16]
  add(d,a,r,b,' '.join(words),'reviewed')
 for line in Path('business.tsv').read_text().splitlines():
  u,a,r,b,anchor,scope=line.split('|')
  if u not in urls:continue
  d=urls[u]
  if anchor not in d['body']:raise ValueError((u,anchor))
  add(d,a,r,b,scope+' · '+anchor,'reviewed')
 for code,u in picks.items():
  if code.startswith('oscar') and u in urls:
   for a,r,b,line in nominees(urls[u]):add(urls[u],a,r,b,line,'oscars')
 years=defaultdict(list)
 for d in docs:
  film=d['film']
  if not key(film):continue
  yr=int(d['date'][:4])
  if d['roles']:years[key(film)].append(yr)
 for d in docs:
  film=d['film']
  if not key(film) or len(film)>105:continue
  yy=years[key(film)]
  if yy and max(yy)-min(yy)>1 and key(film) not in {'bright','the creator','superman','eternals','barbie','oppenheimer','parasite'}:film+=f" ({d['date'][:4]})"
  if d['paper']=='The Guardian':
   last=d['body'].splitlines()[-1]
   m=re.search(r'\bon (Netflix|Disney\+|Apple TV\+|Amazon Prime Video|Prime Video|Mubi|Hulu|Paramount\+|BBC iPlayer|Max)(?!\w)',last)
   if m and key(film) in key(last) and len(last)<300:
    add(d,film,'STREAMS_ON',m[1],' '.join(last.split()[:24]),'release')
   continue
  for person,role,row in d['roles']:
   if re.match('^Voices? of ',person):person=re.sub('^Voices? of ','',person)
   if person in {'Voices','One','Non'} or re.search(r' [a-z]$',person):continue
   if len(person.split())>3 and not any(len(w)==1 for w in person.split()):continue
   if re.match('^(?:Lead |With |Introducing |Other |Featuring |Directed |Written |The |Music |Starring |Special )',person):continue
   if ('Animation' in d['genre'] or re.search(r'cast: *voices? of',row,re.I)) and role=='ACTED_IN':role='VOICED_IN'
   add(d,person,role,film,person+' · '+role+' · '+film,'credits' if d['ref'] else 'text')
 return labels,evidence
def dump(labels,ev,docs):
 edges=sorted(ev)
 users=Counter(u for e in edges for u in ev[e])
 write(D/'articles.csv','paper title date author url sha256 words edges',[(d['paper'],d['title'],d['date'],d['author'],d['url'],d['sha'],len(d['body'].split()),users[d['url']])for d in docs])
 write(D/'edges.csv','source relation target articles passages',[(a,r,b,len(ev[a,r,b]),len(ev[a,r,b]))for a,r,b in edges])
 write(D/'evidence.csv.gz','source relation target url evidence method date',[(a,r,b,url,s,m,date)for a,r,b in edges for url,(m,s,date) in ev[a,r,b].items()])
 graph=nx.Graph();direct=nx.DiGraph()
 for a,r,b in edges:
  graph.add_edge(a,b);direct.add_edge(a,b,weight=direct.get_edge_data(a,b,{}).get('weight',0)+1)
 pr=nx.pagerank(direct,tol=1e-12,max_iter=300)
 import sys
 sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
 from analysis.partition import leiden_groups
 groups=leiden_groups(graph,pr)
 write(D/'pagerank.csv','rank id name type pagerank degree',[(i,k,*labels[k],pr[k],graph.degree[k]) for i,k in enumerate(sorted(pr,key=lambda k:(-pr[k],k)),1)])
 write(D/'communities.csv','community id type name',[(i,k,labels[k][1],labels[k][0]) for i,g in enumerate(groups,1) for k in sorted(g)])
 hubs=[]
 for i,g in enumerate(groups,1):
  sub=graph.subgraph(g);k=min(g,key=lambda k:(-sub.degree[k],-pr[k],k));hubs.append((i,len(g),labels[k][0],sub.degree[k],k))
 write(R/'hubs.csv','community size hub internal_degree id',hubs)
 stats=dict(documents=len(docs),contributing=len(users),by_source=dict(Counter(d['paper']for d in docs)),used_by_source=dict(Counter(d['paper']for d in docs if d['url'] in users)),nodes=len(labels),edges=len(edges),evidence=sum(users.values()),types=dict(Counter(t for n,t in labels.values())),relations=dict(Counter(r for a,r,b in edges)),communities=len(groups),modularity=nx.community.modularity(graph,groups),date_range=[min(d['date']for d in docs),max(d['date']for d in docs)])
 print(stats);(R/'graph.json').write_text(json.dumps(stats,indent=2,ensure_ascii=False))
if __name__=='__main__':
 docs=load();dump(*make_graph(docs),docs)
