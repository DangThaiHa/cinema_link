from backend.engine import Cinema,normalize,rows
from backend.profiles import Profiles
c=Cinema()
p=Profiles(c)
assert len({c.code(k) for k in c.nodes})==len(c.nodes)
for a in rows('aliases.csv'):
    assert a['id'] in c.labels[normalize(a['alias'])]
for term,name in [('RDJ','Robert Downey Jr'),('The Rock','Dwayne Johnson'),('SRK','Shah Rukh Khan'),('WB','Warner Bros'),('Veronica Ngo','Ngô Thanh Vân'),('Don Lee','Ma Dong Seok'),('Chris Nolan','Christopher Nolan'),('EEAAO','Everything Everywhere All at Once'),('Dan Kwan','Daniel Kwan')]:
    user=p.search(term)[0]
    assert user['name']==name and term in p.profile(user['id'])['aliases']
    assert name in c.ask('Tên khác của '+term)['answer']
for title in ['Beast (2022)','Garudan','Little Hearts','Drishyam 3','Berlin','Accused','Maria']:
    exact=[r for r in p.search(title) if r['exact']]
    assert len(exact)==2,title
    assert 'nhiều kết quả' in c.ask('Ai đạo diễn '+title)['answer']
    for row in exact:
        assert row['name'] in c.ask('PageRank '+c.code(row['id']))['answer']
assert 'Baltasar' in c.ask('Ai đạo diễn Beast Mỹ?')['answer']
assert 'Nelson' in c.ask('Ai đạo diễn Beast 2022 Ấn Độ?')['answer']
assert not set(e[2] for e in c.by_person[p.search('Idris Elba')[0]['id']]) & set(e[2] for e in c.by_person[p.search('Vijay')[0]['id']])
for kind in ['PERSON','ORG','FILM']:
    a,b=[k for k,n in c.nodes.items() if n['type']==kind][:2]
    assert c.resolve('abc',[(0,1,a),(0,1,b)])[1]
print('Identity OK',len(c.nodes))
