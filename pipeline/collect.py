import hashlib, time, re, json, gzip, subprocess, sys, concurrent.futures as cf
from pathlib import Path
from urllib.parse import urljoin
from bs4 import BeautifulSoup
TOI='https://timesofindia.indiatimes.com'
IE='https://indianexpress.com'
G='https://www.theguardian.com'
def get(url):
 p=Path('raw')/(hashlib.sha256(url.encode()).hexdigest()+'.gz')
 p.parent.mkdir(exist_ok=True)
 if p.exists():return gzip.decompress(p.read_bytes()).decode('utf8','replace')
 time.sleep(.4)
 out=subprocess.run(['curl','-fsSL','--max-time','17','--compressed',url],capture_output=True)
 if out.returncode or len(out.stdout)<8000:return ''
 p.write_bytes(gzip.compress(out.stdout,2))
 return out.stdout.decode('utf8','replace')
def listpage(url):
 text=get(url)
 if url.startswith(TOI):
  html=BeautifulSoup(text,'html.parser')
  for div in html.select('.FIL_right'):
   a=div.find('a',href=True)
   if a and div.h3 and '/movie-review/' in a['href']:
    yield dict(url=urljoin(url,a['href']),film=div.h3.get_text(strip=True),cast=[x.get_text(strip=True) for x in div.select('.castnames_wrapper a')],info=div.get_text(' ',strip=True),index=url)
 elif url.startswith(IE):
  for link in dict.fromkeys(re.findall('href="(https://indianexpress.com/article/entertainment/movie-review/[^"?#]+/)"',text)):
   yield dict(url=link,index=url)
 else:
  for link in dict.fromkeys(re.findall('href="(/film/20[0-9]{2}/[a-z]{3}/[0-9]{2}/[^"#?]*review[^"#?]*)"',text)):
   yield dict(url=G+link,index=url)
def index(site):
 if site=='toi':urls=[TOI+'/entertainment/'+lang+'/movie-reviews'+('/'+str(i) if i>1 else '') for i in range(1,56) for lang in ['english','hindi','tamil']]
 if site=='ie':urls=[IE+'/section/entertainment/movie-review/'+('page/'+str(i)+'/' if i>1 else '') for i in range(1,151)]
 if site=='g':urls=[G+'/film+tone/reviews?page='+str(i) for i in range(1,145)]
 seen=set()
 with cf.ThreadPoolExecutor(4) as ex,open(site+'.jsonl','w') as f:
  for items in ex.map(lambda u:list(listpage(u)),urls):
   for x in items:
    if x['url'] not in seen:seen.add(x['url']);print(json.dumps(x,ensure_ascii=False),file=f)
   f.flush()
if __name__=='__main__':index(sys.argv[1])
