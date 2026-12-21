import re,json,hashlib,gzip
from pathlib import Path
from lxml import html
from parse import clean,good,name

def nominees(d):
 url=d['url']
 raw=Path('raw')/(hashlib.sha256(url.encode()).hexdigest()+'.gz')
 if not raw.exists():return
 tree=html.fromstring(gzip.decompress(raw.read_bytes()).decode())
 for br in tree.xpath('//br'):br.tail='\n'+(br.tail or '')
 year=d['date'][:4];category=''
 for p in tree.xpath('//article//h2|//article//p'):
  if p.tag=='h2':category=clean(p.text_content());continue
  lines=[clean(s) for s in p.text_content().strip().splitlines() if clean(s)]
  if year=='2023' and lines:category=lines.pop(0)
  if not re.fullmatch('Best (?:supporting )?(?:actor|actress|director|directing)(?: in a (?:leading|supporting) role)?',category,re.I):continue
  if not any('WINNER' in s for s in lines):continue
  job='DIRECTED' if 'direct' in category else 'ACTED_IN'
  label='Director' if job=='DIRECTED' else ('Supporting ' if 'supporting' in category else '')+('Actress' if 'actress' in category else 'Actor')
  award=f'Oscar {year} – Best {label}'
  for line in lines:
   value=re.sub(r'\s*[-–_]\s*WINNER!?$','',line)
   if year=='2022':
    m=re.fullmatch(r'(.+?)\s*\((.+)\)',value)
    if not m:continue
    who,title=m.groups()
    if who=="Drive My Car" and year=="2022":who,title=title,who
   elif year=='2023' and ', ' in value:who,title=value.split(', ',1)
   elif year=='2024' and ' – ' in value:
    who,title=value.split(' – ',1)
    if job=='DIRECTED':title,who=who,title
   else:continue
   for person in who.split(' and '):
    if not good(name(person)) or not title:continue
    yield name(person),job,name(title),line
    yield name(person),'NOMINATED_FOR',award,line
    if 'WINNER' in line:yield name(person),'WON_AWARD',award,line
if __name__=='__main__':
 for k,url in json.load(open('picked.json')).items():
  if k.startswith('oscar'):
   d=json.loads((Path('docs')/(hashlib.sha256(url.encode()).hexdigest()+'.json')).read_text())
   a=list(nominees(d));print(k,len(a),[v[:3:2] for v in a if v[1]=='DIRECTED'],[v[0] for v in a if v[1]=='WON_AWARD'])
