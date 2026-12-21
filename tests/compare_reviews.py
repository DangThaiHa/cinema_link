from tests.score_reviews import read,save,score,bl,validate
from collections import Counter
def labels(f):
 rows=validate(read(f))
 assert len(rows)==len(bl)
 out={}
 for v in rows:
  assert v['direction'] in ('AB','BA') and v['relation']
  out[v['id']]=tuple(sorted((k,'*' if k in ('?','NONE','COMPETED_WITH','STUDIO_DEAL') else v['direction']) for k in v['relation'].split()))
 assert set(out)=={v['id']for v in bl}
 return out
a,b=labels('A.csv'),labels('B.csv')
diff=[dict(id=i,A_vote=str(a[i]),B_vote=str(b[i])) for i in a if a[i]!=b[i]]
n=len(a)
ca,cb=Counter(a.values()),Counter(b.values())
pe=sum(ca[k]*cb[k] for k in ca)/n**2
po=1-len(diff)/n
print('Agreement',po,'Cohen kappa',(po-pe)/(1-pe) if pe<1 else 'undefined')
from tests.score_reviews import R
if diff:save('disagreements.csv',diff)
else:(R/'disagreements.csv').unlink(missing_ok=True)
