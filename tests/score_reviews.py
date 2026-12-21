from pathlib import Path
from collections import Counter,defaultdict
import csv
R=Path('results')
def read(name):return list(csv.DictReader(open(R/name,encoding='utf-8-sig')))
def save(name,rows):
 with open(R/name,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
codes=dict(zip('pgsavwhtrlndcmxf','PRODUCED DIRECTED STREAMS_ON ACTED_IN VOICED_IN WON_AWARD SIGNED_WITH STUDIO_DEAL ACQUIRED_RIGHTS HEADS NOMINATED_FOR DISTRIBUTED COMPETED_WITH ACQUIRED REPLACED FINANCED'.split()))
codes.update(wd='WROTE_SCREENPLAY DIRECTED',gp='DIRECTED PRODUCED',ap='ACTED_IN PRODUCED',fd='FINANCED DISTRIBUTED')
bl=read('blind.csv')
def validate(rows):
 expected={v['id']:v for v in bl}
 valid=set(' '.join(codes.values()).split())|{'NONE','?'}
 if len(rows)!=len(bl) or {x['id'] for x in rows}!=set(expected):
  raise ValueError('Thiếu hoặc trùng mã mẫu')
 for v in rows:
  original=expected[v['id']]
  tags=v['relation'].split()
  if (any(v[k]!=original[k] for k in ('A','B','url')) or v['direction'] not in ('AB','BA')
      or not tags or not set(tags)<=valid or (set(tags)&{'?','NONE'} and len(tags)!=1)):
   raise ValueError('Kiểm tra phiếu ở mã '+v['id'])
 return rows
def regenerate():
 import copy
 bl=copy.deepcopy(read('blind.csv'))
 for row,k in zip(bl,(R/'annotations.txt').read_text().split(),strict=True):
  row.update(relation=codes.get(k.strip('-'),'?'),direction='BA' if k.startswith('-') else 'AB',note='Chỉ ghi Actor hoặc chưa rõ bản lồng tiếng' if k=='?' else '')
 save('review_labels.csv',bl)
def score(filename):
 results=[];stats=defaultdict(Counter)
 labels={x['id']:x for x in validate(read(filename))}
 assert len(labels)==len(bl)
 for e in read('key.csv'):
  v=labels[e['id']];r=e['relation']
  assert v['direction'] in ('AB','BA') and v['relation']
  assert {v['A'],v['B']}=={e['left'],e['right']}
  ok=r in v['relation'].split() and (v[v['direction'][0]]==e['left'] or r in ('COMPETED_WITH','STUDIO_DEAL'))
  state='unknown' if v['relation']=='?' else 'yes' if ok else 'no'
  stats[r][state]+=1;stats[r]['N']=int(e['population'])
  results.append(dict(**v,prediction=r,subject=e['left'],status=state))
 rows=[]
 for r,c in sorted(stats.items()):
  size=sum(c[k]for k in ['yes','no','unknown'])
  rows.append(dict(relation=r,population=c['N'],sample=size,yes=c['yes'],no=c['no'],unknown=c['unknown'],weight=c['N']/size))
 save(filename[:-4]+'_scored.csv',results);save(filename[:-4]+'_summary.csv',rows)
 print(Counter(x['status'] for x in results),sum(x['yes']*x['weight']for x in rows)/sum(x['population'] for x in rows))
 for x in results:
  if x['status']!='yes':print(x['id'],x['A'],x['B'],x['prediction'],x['relation'])
if __name__=='__main__':
 import sys
 if len(sys.argv)==1:regenerate()
 score(sys.argv[1] if len(sys.argv)>1 else 'review_labels.csv')
