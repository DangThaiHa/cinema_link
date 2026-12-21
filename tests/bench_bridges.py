import csv,random,sys,time
from llama_cpp import Llama
from backend.engine import Cinema
from backend.qwen3 import FILE,bridge
c=Cinema()
rng=random.Random(141)
people=sorted(k for k,v in c.by_person.items() if sum(r=='ACTED_IN' for a,r,f in v)>=2)
rng.shuffle(people)
tests=[]
for k in people:
    films=sorted({f for _,r,f in c.by_person[k] if r=='ACTED_IN'})
    if len(films)<2:continue
    a,b=rng.sample(films,2)
    first,second=[sorted({u for u,r,_ in c.by_film[f] if r=='ACTED_IN' and u!=k}) for f in [a,b]]
    if not first or not second or set(first)&set(second):continue
    left=[rng.choice(first),k];right=[k,rng.choice(second)]
    rng.shuffle(left);rng.shuffle(right)
    tests.append((k,left,right))
    if len(tests)==50:break
def run(old):
    model=Llama(model_path=str(FILE.with_name('qwen.gguf') if old else FILE),n_ctx=8192,n_threads=2,n_threads_batch=2,verbose=False,seed=42)
    rows=[]
    for k,left,right in tests:
        a,b,d,e=map(c.name,left+right)
        prompt=f"Film A cast: {a}, {b}. Film B cast: {d}, {e}. Which name appears in both lists? Output only the name."
        t=time.monotonic()
        if old:
            out=model.create_chat_completion(messages=[dict(role='user',content=prompt)],temperature=0,max_tokens=24)['choices'][0]['message']['content'].strip()
        else:
            from backend.qwen3 import complete
            out=complete(model,prompt)
        rows.append([k,a,b,d,e,c.name(k),out,int(out==c.name(k)),time.monotonic()-t])
    model.close()
    print('old' if old else 'new',sum(x[-2] for x in rows),len(rows),round(sum(x[-1] for x in rows)/len(rows),3))
    with open('results/bridge_'+('05b' if old else '4b')+'.csv','w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow('id A1 A2 B1 B2 expected reply exact seconds'.split());w.writerows(rows)
run('--old' in sys.argv)
