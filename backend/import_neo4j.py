import csv
from backend.engine import ROOT
import os,getpass,re
from neo4j import GraphDatabase
from backend.engine import rows
from collections import defaultdict

def connect_db():
    return GraphDatabase.driver(os.getenv('NEO4J_URI','bolt://localhost:7687'),auth=(os.getenv('NEO4J_USER','neo4j'),os.getenv('NEO4J_PASSWORD') or getpass.getpass('Neo4j password: ')))

def load(driver,db):
    nodes=list(rows('pagerank.csv'))
    aliases=defaultdict(list)
    for row in rows('aliases.csv'):aliases[row['id']].append(row['alias'])
    for node in nodes:node['aliases']=aliases[node['id']]
    with open(ROOT/'comparison/louvain/communities.csv',encoding='utf-8-sig') as fp:
        control={r['id']:int(r['community']) for r in csv.DictReader(fp)}
    for x in nodes:x['louvain']=control[x['id']]
    groups={x['id']:int(x['community']) for x in rows('communities.csv')}
    for x in nodes:x.update(community=groups[x['id']],degree=int(x['degree']),rank=int(x['rank']),pagerank=float(x['pagerank']))
    by_type=defaultdict(list)
    edges=list(rows('edges.csv'))
    expected={(x['source'],x['relation'],x['target']) for x in edges}
    for x in edges:
        assert re.fullmatch('[A-Z_]+',x['relation'])
        by_type[x['relation']].append(x)
    from backend.engine import DATA
    import gzip
    refs=defaultdict(list)
    with gzip.open(DATA/'evidence.csv.gz','rt',encoding='utf-8-sig',newline='') as fp:
        for row in csv.DictReader(fp):
            refs[row['source'],row['relation'],row['target']].append(row)
    def transaction(tx):
        if tx.run('MATCH (n) RETURN count(n) AS n').single()['n']:
            raise RuntimeError('Hãy chọn cơ sở dữ liệu trống. Không ghi đè dữ liệu đã có.')
        tx.run('UNWIND $rows AS x CREATE (:FilmEntity {id:x.id, name:x.name, aliases:x.aliases, kind:x.type, community:x.community, algorithm:"Leiden", louvain:x.louvain, degree:x.degree, pagerank:x.pagerank, rank:x.rank})',rows=nodes).consume()
        for rel,items in by_type.items():
            for x in items:
                records=refs[x['source'],rel,x['target']]
                x.update(urls=[v['url'] for v in records],evidence=[v['evidence'] for v in records],dates=[v['date'] for v in records],methods=[v['method'] for v in records])
            for i in range(0,len(items),1000):
                query='UNWIND $rows AS x MATCH (a:FilmEntity {id:x.source}), (b:FilmEntity {id:x.target}) CREATE (a)-[:'+rel+' {urls:x.urls,evidence:x.evidence,dates:x.dates,methods:x.methods}]->(b)'
                tx.run(query,rows=items[i:i+1000]).consume()
        result=tx.run('MATCH (a:FilmEntity)-[r]->(b:FilmEntity) RETURN count(r) AS edges,count(DISTINCT type(r)) AS kinds').single().data()
        assert result['edges']==sum(map(len,by_type.values()))
        print('Nodes',len(nodes),result)
    with driver.session(database=db) as session:
        existing=session.run('MATCH (a:FilmEntity)-[r]->(b:FilmEntity) RETURN a.id AS source,type(r) AS relation,b.id AS target').data()
        if existing:
            actual={(x['source'],x['relation'],x['target']) for x in existing}
            if len(existing)==len(expected) and actual==expected:
                print('Database already contains the expected CinemaLink graph; skipping import.')
                return
            raise RuntimeError('Cần cơ sở dữ liệu trống hoặc đã nhập đúng bộ dữ liệu CinemaLink hiện tại.')
        session.run('CREATE CONSTRAINT cine_id IF NOT EXISTS FOR (n:FilmEntity) REQUIRE n.id IS UNIQUE').consume()
        session.execute_write(transaction)
if __name__=='__main__':
    with connect_db() as driver:load(driver,os.getenv('NEO4J_DATABASE','neo4j'))
