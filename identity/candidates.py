from backend.engine import *
from difflib import SequenceMatcher
from itertools import combinations
c=Cinema();pairs=defaultdict(set)
for f,es in c.by_film.items():
 for e,h in combinations(es,2):
  a,r,_=e;b,s,_=h
  if r!=s or a==b:continue
  x,y=[normalize(c.name(i)).replace(' ','') for i in [a,b]]
  if x!=y and SequenceMatcher(None,x,y).ratio()>.86:
   pairs[tuple(sorted([c.name(a),c.name(b)]))].add((c.name(f),r,c.refs[e]['url']==c.refs[h]['url']))
for i,t in enumerate(sorted(pairs)):print(i,'/'.join(t),'!' if any(x[2] for x in pairs[t]) else '')
