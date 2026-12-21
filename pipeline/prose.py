import re
from parse import name,good,key
PERSON=r"[A-Z][\w'’\-]+ [A-Z][\w'’\-]+"
COMPANY=r"(?:[A-Z][\w]+ (?:Studios|Pictures|Entertainment)|Netflix|Disney|Warner Bros|Sony|Universal|Paramount|A24|Pixar)"
RULES=[
 ('HEADS',rf"\b({COMPANY})(?:’s|'s)? (?:president|chairman|chief executive|CEO),? ({PERSON})(?=,|\.| –| was| has| said)",True),
 ('HEADS',rf"\b({PERSON}),? (?:the )?(?:president|chairman|chief executive|CEO) of ({COMPANY})(?=,|\.| –| was| has| said)",False),
 ('REPLACED',rf"\b({PERSON}) (?:has been confirmed to |will |has )?replace[ds]? ({PERSON})(?= in | as | on )",False),
 ('REPLACED',rf"\b({PERSON}) (?:will )take over the role of [^.!?\n]{{1,65}}? from ({PERSON})(?= in | as | on )",False),
 ('REPLACED',rf"\b({PERSON}) thay thế ({PERSON})(?= đóng| trong| vào vai)",False),
 ('DISTRIBUTED',rf"\b([A-Z][\w-]+)[’']s (?:US |UK )?distributor, ({COMPANY})(?=,|\.| )",True)]
def prose(d):
 text=d['body']
 for r,pattern,reverse in RULES:
  for m in re.finditer(pattern,text):
   a,b=map(name,m.groups())
   if reverse:a,b=b,a
   if r=='DISTRIBUTED' and key(b) not in key(d['title']):continue
   if r=='REPLACED' and not re.search(r'\b(film|movie|role|cast|phim|vai)\b',text,re.I):continue
   yield a,r,b,m[0]
 directors={n for n,r,_ in d['roles'] if r=='DIRECTED'}
 for director in directors:
  m=re.search(r'(?i:written and directed by|writer-director|director and writer)\s+'+re.escape(director)+r'\b',text)
  if m:yield director,'WROTE_SCREENPLAY',d['film'],m[0]
