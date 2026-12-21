from backend.engine import Cinema,rows
from urllib.parse import urlparse
import gzip,csv
from backend.engine import DATA
from collections import Counter

c=Cinema()
articles={x['url']:x for x in rows('articles.csv')}
hosts={'www.theguardian.com','timesofindia.indiatimes.com','indianexpress.com','thanhnien.vn','tuoitre.vn'}
assert len(articles)==len({v['sha256'] for v in articles.values()})==5006
assert all(urlparse(u).hostname in hosts and int(v['words'])>=120 for u,v in articles.items())
edges={(x['source'],x['relation'],x['target']):int(x['passages']) for x in rows('edges.csv')}
counts=Counter()
with gzip.open(DATA/'evidence.csv.gz','rt',encoding='utf-8-sig',newline='') as f:
    for v in csv.DictReader(f):
        e=v['source'],v['relation'],v['target']
        assert e in edges and v['url'] in articles and v['evidence'].strip()
        assert v['date']==articles[v['url']]['date'] and e[0] in c.nodes and e[2] in c.nodes
        counts[e]+=1
assert counts==edges and set(edges)==set(c.refs)
print('OK',len(articles),'articles',len(c.nodes),'nodes',len(edges),'edges',sum(counts.values()),'evidence records')
