const $=q=>document.querySelector(q);
const field=$('input'), results=$('#results'), filter=$('#filter');
let person, page=0, request=0, searchVersion=0;
const kinds={PERSON:'Người',FILM:'Tác phẩm',ORG:'Tổ chức',AWARD:'Giải thưởng'};
const portraitCache=new Map();
const fmt=n=>n.toLocaleString('vi-VN',{maximumFractionDigits:3});
function add(parent,tag,text='',cls=''){
  const el=document.createElement(tag);
  el.textContent=text;
  el.className=cls;
  parent.append(el);
  return el;
}
function btn(parent,text,fn){
  const b=add(parent,'button',text);
  b.type='button';
  b.onclick=fn;
  return b;
}
async function get(url){
  const r=await fetch(url);
  if(!r.ok)throw Error('Không tải được dữ liệu. Hãy kiểm tra tên hoặc kết nối máy chủ.');
  return r.json();
}
function hide(){
  searchVersion++;
  results.hidden=true;
}
async function search(q,submit=false){
  const version=++searchVersion;
  try{
    const people=await get('/people?q='+encodeURIComponent(q));
    if(version!==searchVersion)return;
    if(submit&&(people.length===1||people.filter(p=>p.exact).length===1))return load(people[0].id);
    results.replaceChildren();
    if(!people.length)add(results,'small','Không tìm thấy tên phù hợp. Thử họ hoặc tên khác.');
    for(const p of people){
      const b=btn(results,p.name,()=>load(p.id));
      if(p.hint)add(b,'small',p.hint);
      if(p.aliases?.length)add(b,'small','Tên khác: '+p.aliases.join(' · '));
      add(b,'small',(p.type==='PERSON'?(p.roles.join(' · ')||'Người'):kinds[p.type])+(p.actor?' · '+p.degree+' bạn diễn':''));
    }
    results.hidden=false;
  }catch(e){$('#status').textContent=e.message}
}
field.onfocus=()=>search(field.value);
field.oninput=()=>{
  request++;
  $('#status').textContent='';
  search(field.value);
};
$('form').onsubmit=e=>{e.preventDefault();search(field.value,true)};
field.onkeydown=e=>{if(e.key==='ArrowDown'&&!results.hidden){e.preventDefault();results.querySelector('button')?.focus()}};
document.addEventListener('click',e=>{if(!e.target.closest('form'))hide()});
document.addEventListener('keydown',e=>{if(e.key==='Escape')hide()});
async function loadRanking(){
  const list=$('#leaders-list');
  try{
    const mode=$('#rank-mode').value;
    const actors=await get(mode==='all'?'/top-nodes':'/top-actors');
    if(mode!==$('#rank-mode').value)return;
    $('#leaders-title').textContent=mode==='all'?'Top 10 theo PageRank trên đồ thị gốc':'10 diễn viên có PageRank cao nhất · Hạng gốc';
    list.replaceChildren();
    actors.forEach(actor=>{
      const item=add(list,'li');
      const button=btn(item,'',()=>load(actor.id));
      add(button,'span',String(actor.rank).padStart(2,'0'),'leader-rank');
      const name=add(button,'span','','leader-name');
      add(name,'b',actor.name);
      add(name,'small',kinds[actor.type]+' · Bậc '+fmt(actor.degree));
      add(button,'span',Number(actor.pagerank).toLocaleString('vi-VN',{minimumFractionDigits:8,maximumFractionDigits:8}),'leader-score');
    });
  }catch(error){
    $('#leaders-status').textContent=error.message;
  }
}
async function load(id,push=true){
  hide();
  const version=++request;
  $('#status').textContent='Đang tải hồ sơ…';
  try{
    const data=await get('/profile?id='+encodeURIComponent(id));
    if(version!==request)return;
    person=data;
    const path='/explore?id='+encodeURIComponent(id);
    if(location.pathname+location.search!==path)history[push?'pushState':'replaceState']({},'',path);
    field.value='';field.blur();
    $('#status').textContent='';
    $('#profile').hidden=false;
    document.title=data.name+' · CinemaLink';
    $('h1').textContent=data.name;
    const words=data.name.split(/\s+/);
    $('#avatar').textContent=(words[0][0]+(words.length>1?words.at(-1)[0]:'')).toUpperCase();

    const films=new Set(data.links.filter(e=>e.kind==='FILM').map(e=>e.id));
    const roles=new Set(data.links.filter(e=>e.outgoing).map(e=>e.label));
    $('#subtitle').textContent=[...roles,films.size+' phim',...(data.cast?[data.cast.degree+' bạn diễn']:[])].join(' · ');
    if(data.type!=='PERSON')$('#subtitle').textContent=kinds[data.type]+' · '+fmt(data.links.length)+' quan hệ';
    if(data.aliases.length)$('#subtitle').textContent+=' · Tên khác: '+data.aliases.join(', ');
    $('#subtitle').textContent+=' · '+data.code;
    $('#cast').hidden=!data.cast;
    $('#chat').href='/?person='+encodeURIComponent(id);
    filter.replaceChildren(new Option('Tất cả quan hệ',''));
    data.links.forEach((e,i)=>filter.add(new Option(e.name+' · '+e.label,i)));
    page=0;
    metrics(data.base?'base':'cast');
    graph();
    relations();
    window.scrollTo(0,0);
  }catch(e){if(version===request)$('#status').textContent=e.message}
}
function metrics(view){
  for(const tab of ['base','cast']){
    $('#'+tab).classList.toggle('active',tab===view);
    $('#'+tab).setAttribute('aria-pressed',tab===view);
  }
  const m=person[view], scores=$('#scores'), table=$('#metrics');
  scores.replaceChildren();table.replaceChildren();
  if(!m){
    $('#scope').textContent=view==='base'?'Chưa có chỉ số của người này trong đồ thị.':'Chưa có quan hệ diễn xuất đủ bằng chứng để tính chỉ số bạn diễn.';
    return;
  }
  $('#scope').textContent=view==='base'?fmt(m.size)+' nút · Đồ thị từ báo chí':fmt(m.size)+' diễn viên · Chỉ tính vai diễn xuất';
  function card(title,value){
    const box=add(scores,'div','','score');
    add(box,'small',title);add(box,'b',value);
  }
  function row(key,value){
    const div=add(table,'div','','stat');
    add(div,'span',key);add(div,'b',value);
  }
  card('PageRank gốc',person.base.pagerank.toFixed(8).replace('.',','));
  card('Hạng toàn mạng','#'+fmt(person.base.rank));
  card(view==='base'?'Bậc':'Bạn diễn',fmt(m.degree));
  card('Chỉ số k-core',m.core);
  if(view==='base'){
    row('Cộng đồng Leiden','#'+m.community+' · '+fmt(m.group_size)+' nút');
    row('Bậc nội bộ / ngoài nhóm',m.inside+' / '+(m.degree-m.inside));
    row('Louvain (đối chiếu)', '#'+m.louvain);
    row('Bậc nội bộ cao nhất (Leiden)',m.leaders.join(', ')+' ('+m.max_inside+')');
    row('Cạnh vào / ra',m.incoming+' / '+m.outgoing);
  }
  row('Trung tâm bậc',fmt(m.centrality*100)+'%');
  row('Hệ số phân cụm',fmt(m.clustering));
  row('Thành phần liên thông',fmt(m.component)+' nút');
  row('Khoảng cách trung bình',m.mean===null?'—':fmt(m.mean)+' bước');
  row('Khoảng cách xa nhất',m.component===1?'—':m.eccentricity+' bước');
}
$('#base').onclick=()=>metrics('base');
$('#cast').onclick=()=>metrics('cast');
function evidence(parent,ref){
  const box=add(parent,'div','','ref');
  const url=new URL(ref.url);
  add(box,'small',ref.date+' · '+url.hostname);
  add(box,'p',ref.evidence);
  const a=add(box,'a','Mở bài báo ↗');
  a.href=url.href;a.target='_blank';a.rel='noopener';
}
function describe(box,e,p){
  const first=e.outgoing?person.name:e.name, last=e.outgoing?e.name:person.name;
  add(box,'b',first+' → '+e.label+' → '+last);
  evidence(box,e.ref);
  if(p){
    add(box,'b',p.name+' → '+p.label+' → '+e.name);
    evidence(box,p.ref);
    btn(box,'Xem hồ sơ '+p.name+' →',()=>load(p.id));
  }else btn(box,'Xem hồ sơ '+e.name+' →',()=>load(e.id));
}
function inspect(e,p){
  const detail=$('#detail');
  detail.replaceChildren();
  describe(detail,e,p);
  detail.scrollIntoView({block:'nearest',behavior:'smooth'});
}
function relations(){
  const list=$('#list');list.replaceChildren();
  for(const e of person.links){
    const d=add(list,'details');
    add(d,'summary',e.name+' · '+e.label+(e.partners.length?' · '+e.partners.length+' liên kết cùng phim':''));
    describe(d,e);
    const partners=add(d,'div','','partners'), info=add(d,'div');
    for(const p of e.partners)btn(partners,p.name+' · '+p.label,()=>{
      info.replaceChildren();
      evidence(info,p.ref);
      btn(info,'Xem hồ sơ '+p.name+' →',()=>load(p.id));
    });
  }
}
const ns='http://www.w3.org/2000/svg';
function svg(parent,tag,attrs){
  const el=document.createElementNS(ns,tag);
  for(const [key,value] of Object.entries(attrs))el.setAttribute(key,value);
  parent.append(el);
  return el;
}
function graph(){
  const net=$('#net');net.replaceChildren();
  $('#detail').textContent='Chọn một nút để xem quan hệ và nguồn báo.';
  const links=filter.value===''?person.links:[person.links[Number(filter.value)]];
  const mobile=innerWidth<=680;
  const limit=mobile?6:12;
  const pages=[[]];
  let used=0;
  for(const e of links){
    let rest=e.partners.slice();
    do{
      if(limit-used<2){pages.push([]);used=0}
      const children=rest.splice(0,limit-used);
      const weight=Math.max(2,children.length);
      pages.at(-1).push({e,children,weight});
      used+=weight;
    }while(rest.length);
  }
  page=Math.min(page,pages.length-1);
  const groups=pages[page], total=groups.reduce((n,g)=>n+g.weight,0);
  const w=mobile?420:690,h=mobile?420:450;
  const root=svg(net,'svg',{viewBox:'0 0 '+w+' '+h,'aria-label':'Mạng quan hệ của '+person.name});
  const lines=svg(root,'g',{}),dots=svg(root,'g',{});
  const center=[w/2,h/2];
  const polar=(a,r)=>[w/2+Math.cos(a)*(w/2-65)*r,h/2+Math.sin(a)*(h/2-48)*r];
  function line([x1,y1],[x2,y2],stroke){
    svg(lines,'line',{x1,y1,x2,y2,stroke,'stroke-width':2});
  }
  function node([x,y],name,color,r,click){
    const g=svg(dots,'g',{transform:'translate('+x+' '+y+')'});
    svg(g,'title',{}).textContent=name;
    if(click){
      g.setAttribute('tabindex',0);g.setAttribute('role','button');g.setAttribute('aria-label',name);
      g.onclick=click;
      g.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();click()}};
    }
    svg(g,'circle',{r:r+5,fill:color,opacity:.12});
    svg(g,'circle',{r,fill:color,stroke:'white','stroke-width':2});
    svg(g,'text',{'text-anchor':'middle',y:4,fill:'white','font-size':r>20?15:11,'font-weight':600}).textContent=name.split(/\s+/).slice(0,2).map(word=>word[0]).join('').toUpperCase();
    const label=svg(g,'text',{'text-anchor':'middle',y:r+18,fill:'#302d49',stroke:'white','stroke-width':4,'paint-order':'stroke','font-size':mobile?13:12.5,'font-weight':r>15?650:500});
    label.textContent=name;
    const max=mobile?106:124;
    if(label.getComputedTextLength()>max){
      let cutoff=name.length;
      while(cutoff>1&&label.getComputedTextLength()>max)label.textContent=name.slice(0,--cutoff)+'…';
    }
  }
  let start=0;
  const angle=i=>2*Math.PI*i/total-Math.PI/2+(groups.length===1&&groups[0].children.length<=2?Math.PI/2:0);
  for(const {e,children,weight} of groups){
    const mid=start+weight/2;
    const pos=polar(angle(mid),children.length ? .48 : .73);
    line(center,pos,'#b5aceb');
    node(pos,e.name,e.kind==='FILM'?'#0a9d8a':'#d98b20',18,()=>inspect(e));
    children.forEach((p,i)=>{
      const theta=angle(start+weight*(i+.5)/children.length);
      const point=polar(theta,1);
      const co=e.role==='ACTED_IN'&&p.role==='ACTED_IN';
      line(pos,point,co?'#bfd0f5':'#efd2ad');
      node(point,p.name,co?'#547cda':'#d98b20',14,()=>inspect(e,p));
    });
    start+=weight;
  }
  node(center,person.name,'#6746dc',25);
  $('#count').textContent=groups.length+' quan hệ trực tiếp trên trang này · '+groups.reduce((s,g)=>s+g.children.length,0)+' liên kết cùng phim';
  const controls=$('#pages');controls.replaceChildren();
  if(pages.length>1){
    btn(controls,'←',()=>{page--;graph()}).disabled=page===0;
    add(controls,'small',(page+1)+' / '+pages.length);
    btn(controls,'→',()=>{page++;graph()}).disabled=page===pages.length-1;
  }
}
filter.onchange=()=>{page=0;graph()};
matchMedia('(max-width:680px)').onchange=()=>{if(person){page=0;graph()}};
function route(){
  const id=new URLSearchParams(location.search).get('id');
  if(id)load(id,false);else search('Will Smith',true);
}
window.onpopstate=route;
$('#rank-mode').onchange=loadRanking;
loadRanking();
route();
