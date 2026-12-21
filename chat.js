const $ = selector => document.querySelector(selector);
const log = $('#log'), input = $('textarea'), scrollBox = $('#scroll');
const paths = {
  logo:'M4 4h16v13H10l-5 4v-4H4z M10 8l5 3-5 3z',
  plus:'M12 5v14M5 12h14', close:'M6 6l12 12M6 18 18 6',
  menu:'M3 6h18M3 12h13M3 18h18', send:'M12 19V5M5 12l7-7 7 7',
  arrow:'M6 18 18 6M6 6h12v12', msg:'M4 4h16v13H9l-5 4z',
  film:'M3 4h18v16H3zM8 4v16m8-16v16M3 9h5m8 0h5M3 15h5m8 0h5M8 12h8',
  star:'M12 2q0 10 10 10-10 0-10 10 0-10-10-10Q12 12 12 2Z',
  network:'M15 5a3 3 0 1 1-6 0 3 3 0 1 1 6 0M8 18a3 3 0 1 1-6 0 3 3 0 1 1 6 0M22 18a3 3 0 1 1-6 0 3 3 0 1 1 6 0M10 8l-4 7m8-7 4 7M8 18h8',
  person:'M16 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0M4 21a8 6 0 0 1 16 0',
  trash:'M4 6h16M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7'
};
function icon(name,size=18){
  const ns='http://www.w3.org/2000/svg';
  const svg=document.createElementNS(ns,'svg'),path=document.createElementNS(ns,'path');
  for(const [key,val] of Object.entries({width:size,height:size,viewBox:'0 0 24 24',fill:'none',stroke:'currentColor','stroke-width':1.8,'stroke-linecap':'round','stroke-linejoin':'round','aria-hidden':true})) svg.setAttribute(key,val);
  path.setAttribute('d',paths[name]);
  svg.append(path);
  return svg;
}
for(const [selector,id] of Object.entries({'.logo':'logo','#new':'plus','#examples':'star','#menu':'menu','#close':'close','#send':'send'})) $(selector).prepend(icon(id,20));
function add(parent,tag,text='',cls=''){
  const el=document.createElement(tag);
  el.textContent=text;
  el.className=cls;
  parent.append(el);
  return el;
}
function button(parent,text,action,cls=''){
  const el=add(parent,'button',text,cls);
  el.onclick=action;
  return el;
}
const prompts=[
  ['network','#eeeaff','#6744dc','Nối Will Smith với Ma Dong Seok qua Ngô Thanh Vân'],
  ['film','#fff1de','#bb670e','Ai đạo diễn phim Superman?'],
  ['person','#e0f7f1','#087c69','Ai sản xuất phim The Creator?'],
  ['star','#ffeaf1','#bf446f','Ai cách Johnny Trí Nguyễn xa nhất?']
];
for(const [name,bg,color,q] of prompts){
  const el=button($('#ideas'),'',()=>ask(q));
  const box=add(el,'i');
  box.style.background=bg;
  box.style.color=color;
  box.append(icon(name,21));
  add(el,'span',q);
  el.append(icon('arrow',16));
}
const key='cinemalink.press.chats.v1';
let chats=[], busy=false, current;
try {
  const saved = localStorage.getItem(key);
  const history = JSON.parse(saved ?? localStorage.getItem('cinelink.press.chats.v1') ?? '[]');
  if (Array.isArray(history)) {
    chats = history;
    if (saved === null && chats.length) localStorage.setItem(key, JSON.stringify(chats));
  }
} catch {}
function save(){
  try { localStorage.setItem(key,JSON.stringify(chats)); }
  catch { $('#note').textContent='Không thể lưu thêm vào trình duyệt. Hãy xóa bớt hội thoại cũ.'; }
}
function sidebar(){
  const history=$('#history');
  history.replaceChildren();
  if(!chats.length) add(history,'div','Chưa có cuộc trò chuyện nào.','caption');
  for(const chat of chats){
    const row=add(history,'div','',chat===current?'entry active':'entry');
    const el=button(row,'',()=>openChat(chat));
    el.append(icon('msg',16));
    add(el,'span',chat.turns[0].question);
    el.title=chat.turns[0].question;
    const del=button(row,'',()=>{
      if(busy||!confirm('Xóa cuộc trò chuyện này khỏi trình duyệt?'))return;
      chats=chats.filter(item=>item!==chat);
      save();
      if(current===chat)openChat();else sidebar();
    },'delete');
    del.append(icon('trash',15));
    del.setAttribute('aria-label','Xóa cuộc trò chuyện');
  }
  $('header strong').textContent=current.turns[0]?.question||'Cuộc trò chuyện mới';
}
function topic(node){
  current.subject=node||null;
  $('#topic').hidden=!node;
  if(node)$('#topic').textContent='Đang nói về '+node.name+'   ×';
}
function openChat(chat){
  if(busy)return;
  document.body.classList.remove('open');
  network.close();
  current=chat||{turns:[]};
  log.replaceChildren();
  log.hidden=!current.turns.length;
  $('#home').hidden=!log.hidden;
  for(const turn of current.turns){
    add(log,'div',turn.question,'user');
    render(reply(),turn.data,turn===current.turns.at(-1));
  }
  topic(current.subject);
  input.value='';
  resize();
  sidebar();
  scrollBox.scrollTop=log.hidden?0:scrollBox.scrollHeight;
}
function reply(){
  const row=add(log,'div','','bot');
  add(row,'div','','logo').append(icon('logo',19));
  const body=add(row,'div','','reply');
  add(add(body,'div','','who'),'b','CinemaLink');
  return body;
}
function contextFor(data,previous){
  if(data.chain)return data.nodes.find(n=>n.id===data.via)||data.nodes[0];
  return data.nodes.find(n=>n.id===data.context)||data.nodes[0]||previous;
}
function render(body,data,active=true){
  const text=add(body,'div','','text');
  const refs=data.sources;
  function reveal(i){
    sources.open=true;
    sections[i].open=true;
    sections[i].scrollIntoView({block:'nearest',behavior:'smooth'});
  }
  for(const part of data.answer.split(/(\[\d+\])/)){
    const i=Number(part.slice(1,-1))-1;
    if(/^\[\d+\]$/.test(part)&&refs[i])button(text,part,()=>reveal(i),'cite');
    else text.append(part);
  }
  if(data.bridge_checks?.length){
    const ok=data.bridge_checks.filter(x=>x.matched).length;
    add(body,"small", "Qwen3-4B khớp "+ok+"/"+data.bridge_checks.length+" tên trung gian. Đường đi lấy từ Neo4j.");
  }
  if(data.nodes.length){
    const show=()=>network.show(data);
    const toggle=button(body,data.chain?'Xem đường nối · '+data.steps+' bước':'Xem mạng quan hệ',show,'net-show');
    toggle.prepend(icon('network',16));
    if(active&&innerWidth>760)show();
  }
  const sections=[];
  let sources;
  if(refs.length){
    sources=add(body,'details');
    add(sources,'summary','Nguồn báo · '+new Set(refs.map(r=>r.url)).size+' bài');
    const list=add(sources,'div','','inside');
    refs.forEach((ref,i)=>{
      const section=add(list,'details');
      sections.push(section);
      const url=new URL(ref.url);
      const names=[ref.source,ref.target].map(id=>data.nodes.find(n=>n.id===id)?.name).join(' · ');
      add(section,'summary','['+(i+1)+'] '+names+' · '+url.hostname.replace(/^www\./,''));
      const content=add(section,'div','','inside');
      add(content,'small','Báo ngày '+ref.date+' · '+({oscars:'Danh sách Oscar',credits:'Dàn diễn viên và ê-kíp',text:'Vai trò trong bài',reviewed:'Đã đối chiếu',release:'Lịch chiếu',prose:'Văn bản'}[ref.method]||'Nguồn báo'));
      add(content,'b',ref.title);
      add(content,'p',ref.evidence);
      if(url.protocol==='https:'){
        const link=add(content,'a','Mở bài báo ↗');
        link.href=url.href;link.target='_blank';link.rel='noopener';
      }
    });
  }

}
function resize(){
  input.style.height='auto';
  input.style.height=Math.min(144,input.scrollHeight)+'px';
  $('#send').disabled=busy||!input.value.trim();
}
function resolve(question,subject){
  if(subject&&/(phim này|phim đó|phim ấy)/iu.test(question)&&subject.type==='PERSON'){
    for(const {data} of [...current.turns].reverse()){
      const films=data.nodes.filter(n=>n.type==='FILM');
      if(films.length)return films.length===1?films[0]:null;
    }
  }
  const last=current.turns.at(-1)?.data;
  if(!last||!subject||last.context!==subject.id)return subject;
  if(/(anh ấy|ông ấy|cô ấy|bà ấy|người đó|người này)/iu.test(question)&&subject.type==='FILM'){
    const people=last.nodes.filter(n=>n.type==='PERSON');
    return people.length===1?people[0]:null;
  }
  return subject;
}
async function ask(question,subject=current.subject,offset){
  question=question.trim();
  if(busy||!question)return;
  const target=resolve(question,subject);
  const previous=current.turns.at(-1)?.data;
  if(offset===undefined&&target&&previous?.context===target.id)offset=previous.cast_offset;
  network.close();
  busy=true;
  input.value='';resize();
  $('#home').hidden=true;log.hidden=false;
  const user=add(log,'div',question,'user');
  const body=reply();
  const waiting=add(body,'div','Đang tìm trong dữ liệu…');
  waiting.id='thinking';
  scrollBox.scrollTop=scrollBox.scrollHeight;
  let data;
  try{
    const res=await fetch('/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question,cast_offset:offset||0,context:target?.id||''})});
    if(!res.ok)throw Error();
    data=await res.json();
  }catch{
    data={answer:'Không kết nối được với máy chủ.',nodes:[],edges:[],sources:[]};
  }
  waiting.remove();
  busy=false;
  current.turns.push({question,data});
  chats=[current,...chats.filter(item=>item!==current)];
  topic(contextFor(data,target));
  save();sidebar();resize();
  render(body,data);
  scrollBox.scrollTop=Math.min(user.offsetTop-log.offsetTop+14,scrollBox.scrollHeight);
  if(innerWidth>760)input.focus({preventScroll:true});
}
$('form').onsubmit=e=>{e.preventDefault();ask(input.value)};
input.oninput=resize;
input.onkeydown=e=>{
  if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();ask(input.value)}
};
$('#topic').onclick=()=>{if(!busy){topic(null);save()}};
$('#new').onclick=()=>openChat();
$('#menu').onclick=()=>document.body.classList.add('open');
$('#veil').onclick=$('#close').onclick=()=>document.body.classList.remove('open');
document.onkeydown=e=>{if(e.key==='Escape'){if(document.body.classList.contains('open'))document.body.classList.remove('open');else if(!$('dialog').open)network.close()}};
$('#examples').onclick=()=>{
  if(busy)return;
  const dialog=$('dialog');
  const box=$('dialog .chips');
  box.replaceChildren();
  dialog.showModal();
  for(const q of [...prompts.map(item=>item[3]),'Nối Ngô Thanh Vân với Ma Dong Seok','Top 10 theo PageRank','Ai phân phối phim Barbie?'])button(box,q,()=>{dialog.close();ask(q)});
};
const lookupId=new URLSearchParams(location.search).get('person');
if(lookupId){
  openChat();
  history.replaceState({},'', '/');
  fetch('/profile?id='+encodeURIComponent(lookupId)).then(r=>r.json()).then(p=>{
    if(p.name&&!current.turns.length)ask(p.type==='PERSON'?p.name+' đã tham gia những phim nào?':'PageRank của '+p.name);
  });
}else openChat(chats[0]);
