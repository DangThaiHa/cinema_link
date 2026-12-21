from backend.qwen3 import complete
from app import connect,ROOT
from backend.engine import Cinema
from tests.test_press import check
import time,json
c=connect(ROOT/'models/Qwen3-4B-Q4_K_M.gguf')
print(c.query("MATCH (n:FilmEntity) RETURN count(n) AS nodes,count(DISTINCT n.community) AS groups,count(DISTINCT n.louvain) AS baseline"))
print(c.query("MATCH ()-[r]->() RETURN count(r) AS links, count(DISTINCT type(r)) AS types,sum(size(r.urls)) AS evidence"))

for q in ['Ngô Thanh Vân và Gemma Chan đóng chung phim gì?','Nối Ngô Thanh Vân với Dhanush','Nối Idris Elba với Vijay','Nối Ngô Thanh Vân với Dhanush qua Gemma Chan']:
 t=time.monotonic()
 r=c.ask(q)
 print(q,r.get('method'),round(time.monotonic()-t,2),r['answer'])
 assert r['edges'] and len(r['edges'])==len(r['sources'])
 for e,s in zip(r['edges'],r['sources']):
  assert c.query("MATCH (a:FilmEntity {id:$a})-[r]->(b:FilmEntity {id:$b}) WHERE type(r)=$role AND any(i IN range(0, size(r.urls)-1) WHERE r.urls[i]=$url AND r.evidence[i]=$ev) RETURN count(r) AS n",a=e['source'],b=e['target'],role=e['role'],url=s['url'],ev=s['evidence'])[0]['n']==1
 print('verified',len(r['edges']),len(set(x['url'] for x in r['sources'])))
 if not r.get('chain'):continue
 chain=r['nodes']
 if not r.get('via'):
  length=c.query("MATCH (a:FilmEntity {id:$a}), (b:FilmEntity {id:$b}), p=shortestPath((a)-[:ACTED_IN*..40]-(b)) RETURN length(p) AS hops",a=chain[0]['id'],b=chain[-1]['id'])[0]['hops']
  assert length==2*r['steps']
  print('Neo4j shortest',length)
 for i in range(0,len(chain)-2,2):
  a,f,b=chain[i:i+3]
  paths=c.pairs(a['id'],b['id'],['ACTED_IN'])
  assert paths
  j=0 if len(paths)==1 else c.choose(f"Which film connects {a['name']} and {b['name']}?",paths[:6])
  print("hop",i//2+1,len(paths),c.name(paths[j][0][2]),paths[j][0][2]==f['id'])
 for i in range(1,len(chain)-3,2):
  names=[x['name'] for x in chain[i-1:i+4]]
  prompt=f"Film A cast: {names[0]}, {names[2]}. Film B cast: {names[2]}, {names[4]}. Which name appears in both lists? Output only the name."
  out=complete(c.model,prompt)
  print('actor',names[2],repr(out),out==names[2])
c.driver.close()
