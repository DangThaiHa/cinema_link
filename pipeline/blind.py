from graph import *
docs={x['url']:x for x in load()}
names={v['id']:v['name']for v in csv.DictReader(open(D/'pagerank.csv',encoding='utf-8-sig'))}
groups=defaultdict(list);refs=defaultdict(list)
for e in csv.DictReader(open(D/'edges.csv',encoding='utf-8-sig')):groups[e['relation']].append((e['source'],e['relation'],e['target']))
for v in csv.DictReader(gzip.open(D/'evidence.csv.gz','rt',encoding='utf-8-sig')):refs[v['source'],v['relation'],v['target']].append(v)
rng=random.Random(17122026)
sample=[]
for r in sorted(groups):
 g=groups[r];sample.extend(rng.sample(g,min(len(g),30 if r=='ACTED_IN' else 12)))
rng.shuffle(sample)
blind=[];answers=[]
for i,e in enumerate(sample,1):
 a,r,b=e;v=rng.choice(refs[e]);u=v['url'];d=docs[u]
 x,y=sorted([names[a],names[b]])
 proof=v['evidence']
 if v['method'] in ('credits','text'):
  proof=' / '.join(dict.fromkeys(row for p,_,row in d['roles'] if canon(re.sub('^Voices? of ','',p))==names[a]))
  if len(proof.split())>23:
   j=proof.find(names[a]);proof=proof[:40]+' … '+proof[max(0,j-12):j+len(names[a])+10]
 elif ' · ' in proof:proof=proof.split(' · ')[-1]
 blind.append([i,x,y,d['title'],proof,u,'','',''])
 answers.append([i,*e,names[a],names[b],len(groups[r])])
 print(i,x,y,'|',d['title'][:18],proof[:92])
write(R/'blind.csv','id A B title excerpt url relation direction note',blind)
write(R/'key.csv','id source relation target left right population',answers)
