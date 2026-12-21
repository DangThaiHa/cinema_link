from backend.engine import Cinema
from backend.profiles import Profiles
from urllib.parse import urlsplit

cases=[
 ('Hãng nào phát hành phim Barbie?', 'Warner Bros'),
 ('Ai là nhà phát hành phim Barbie?', 'Warner Bros'),
 ('Phim nào do Netflix phát hành?', 'The Do-Over'),
 ('Ai hợp tác với A24?', 'Apple'),
 ('Ai mua lại Pixar?', 'Disney'),
 ('Disney+ mua lại hãng nào?', None),
 ('Ai mua bản quyền Beasts of No Nation?', 'Netflix'),
 ('Disney mua lại Pixar năm nào?', None),
 ('Số hợp đồng của Adam Sandler với Netflix?', None),
 ('Ai là diễn viên chính của Bright?', None),
 ('Tom Cruise ký hợp đồng với hãng nào?', 'Paramount Pictures'),
 ('Disney đã mua lại hãng nào?', 'Lucasfilm'),
 ('Netflix mua bản quyền phim nào?', 'Beasts of No Nation'),
 ('Netflix tài trợ phim nào?', 'The Do-Over'),
 ('Apple hợp tác với hãng nào?', 'A24'),
 ('A24 phân phối phim nào?', 'Moonlight'),
 ('Ai đạo diễn phim Superman?', 'James Gunn'),
 ('Ai tham gia phim Squid Game?', 'Lee Jung Jae'),
 ('Trò chơi con mực chiếu ở đâu?', 'Netflix'),
 ('Dương Tử Quỳnh đoạt giải gì?', 'Oscar'),
 ('Will Smith được đề cử giải gì?', 'Best Actor'),
 ('Diễn viên nào thay thế Bruce Willis?', 'Steve Carell'),
 ('Bong Joon-ho đạo diễn phim nào?', 'Parasite'),
 ('Johnny Trí Nguyễn và Ngô Thanh Vân có cùng tham gia phim nào?', 'Dòng máu anh hùng'),
 ('Ai là đạo diễn của The Creator?', 'Gareth Edwards'),
 ('Wicked cạnh tranh với phim nào?', 'Gladiator II'),
 ('Ai đóng phim The Creator?', 'Ngô Thanh Vân'),
 ('Ai viết kịch bản cho Parasite?', 'Han Jin-won'),
 ('Ai sản xuất phim The Creator?', '20th Century Studios'),
 ('Ai phân phối phim Barbie?', 'Warner Bros'),
 ('Barbie cạnh tranh với phim nào?', 'Oppenheimer'),
 ('Ai thay thế Johnny Depp?', 'Mads Mikkelsen'),
 ('Bright chiếu trên nền tảng nào?', 'Netflix'),
 ('Kevin Feige lãnh đạo tổ chức nào?', 'Marvel Studios'),
 ('Cillian Murphy đoạt giải gì?', 'Best Actor'),
 ('Ai đạo diễn phim Bright?', 'David Ayer'),
 ('Ngô Thanh Vân và Will Smith đóng chung phim nào?', 'Bright'),
 ('Johnny Trí Nguyễn và Ngô Thanh Vân đóng chung phim nào?', 'Dòng máu anh hùng'),
 ('Nối Will Smith với Ma Dong Seok qua Ngô Thanh Vân', 'Gemma Chan'),
 ('Nối Veronica Ngo với Don Lee', 'Gemma Chan'),
 ('Ai cách Johnny Trí Nguyễn xa nhất?', 'bước'),
 ('Top 3 phim theo PageRank','PageRank'),
 ('PageRank của Will Smith', 'PageRank'),
 ('Nối Will Smith với XYZ999', None),
 ('Ai đạo diễn phim Qzxnotreal999?', None),
 ('Will Smith sinh năm nào?', None)]
def check(c):
 failures=[]
 for q,w in cases:
  result=c.ask(q)
  if q=='Ai đóng phim The Creator?':
   seen=set()
   answers=[]
   for offset in [0,5,10]:
    if offset:result=c.ask("Còn ai nữa?",result["context"],offset)
    ids=[e['source'] for e in result['edges']]
    assert len(ids)==len(result['sources']) and not set(ids)&seen
    seen.update(ids)
    answers.append(result['answer'])
   assert len(seen)==11
   result['answer']=' '.join(answers)
  ok=w in result['answer'] if w else not result.get('edges') and not result.get('sources')
  if w and 'PageRank' not in q:ok=ok and len(result['edges'])==len(result['sources'])>0
  if not ok:failures.append((q,result['answer'][:115]))
 print('Passed',len(cases)-len(failures),'of',len(cases),failures)
 follow=c.ask('Còn diễn viên thì sao?',c.ask('Ai đạo diễn phim Superman?').get('context',''))
 assert 'David Corenswet' in follow['answer'] or 'Rachel Brosnahan' in follow['answer'],follow['answer']
 profiles=Profiles(c)
 assert profiles.profile(profiles.search('Ngo Thanh Van')[0]['id'])['cast']['degree']>=5
 print('Context and profile OK')
 director=c.ask('Ai đạo diễn phim Superman?')
 assert director['answer'].startswith('James Gunn là đạo diễn của Superman')
 assert 'Mình hỗ trợ' not in director['answer']
 rank=c.ask('PageRank của Will Smith')['answer']
 assert 'PageRank' in rank and 'hạng' not in rank and 'bậc' not in rank and 'cộng đồng' not in rank
 top=c.ask('Top 3 phim theo PageRank')['answer']
 assert len(top.splitlines())==3 and 'PageRank' in top
 assert 'The Do-Over' in top and 'The Ridiculous 6' in top
 assert 'bậc' not in top and 'cộng đồng' not in top and 'Hiển thị' not in top
 cast=c.ask('Ai đóng phim The Creator?')['answer']
 assert 'Mình tìm thấy' not in cast and 'Diễn viên:' in cast
 assert not failures
if __name__=='__main__':check(Cinema())
