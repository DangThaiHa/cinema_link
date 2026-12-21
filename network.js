const network = (() => {
  const get = id => document.getElementById(id);
  const panel = get('network'), map = get('net-map'), info = get('net-info');
  const views = get('net-views'), caption = get('net-caption'), legend = get('net-legend');
  const types = {
    PERSON:['Người','#6849d7'], FILM:['Phim','#078478'],
    ORG:['Tổ chức','#3072c7'], AWARD:['Giải thưởng','#bb651e']
  };
  let answer, graph, nodes, page, request, selected, lastFocus, shown;
  const size = 6;
  let spatial = true, orbit;
  function clearMap(){
    orbit?.dispose();
    orbit=null;
    get('orbit-tools').hidden=get('orbit-help').hidden=true;
    map.replaceChildren();
  }
  function setMode(value){
    spatial=value;
    page=0;
    if(!spatial)panel.classList.remove('wide');
    plot();
  }
  get('view3d').onclick=()=>setMode(true);
  get('view2d').onclick=()=>setMode(false);

  function close(){
    request?.abort();
    if(!panel.hidden && panel.contains(document.activeElement))lastFocus?.focus({preventScroll:true});
    panel.hidden=true;
    panel.classList.remove('wide');
    clearMap();
  }
  get('net-close').onclick=close;

  function show(data){
    close();
    lastFocus=document.activeElement;
    panel.hidden=false;
    panel.scrollTop=0;
    answer=data;
    graph=null;
    selected=data.nodes.find(n=>n.id===data.context)||data.nodes[0];
    if(data.edges.length)draw(data);
    else around(selected);
    if(innerWidth<=760)get('net-close').focus();
  }

  async function around(node){
    request?.abort();
    const ctrl=request=new AbortController();
    selected=node;
    navigation(false);
    clearMap();legend.replaceChildren();info.replaceChildren();
    caption.textContent='Đang tải mạng của '+node.name+'…';
    try{
      const response=await fetch('/network?id='+encodeURIComponent(node.id),{signal:ctrl.signal});
      if(!response.ok)throw Error();
      const data=await response.json();
      if(!ctrl.signal.aborted)draw(data);
    }catch(e){
      if(ctrl.signal.aborted)return;
      caption.textContent='Không tải được quan hệ của '+node.name+'.';
      button(caption,'Thử lại',()=>around(node));
    }
  }

  function navigation(isAnswer){
    views.replaceChildren();
    if(answer.edges.length){
      button(views,'Theo câu trả lời',()=>{request?.abort();draw(answer)},isAnswer?'active':'');
      button(views,'Quan hệ trực tiếp',()=>around(selected),isAnswer?'':'active');
    }else if(graph && selected.id!==answer.nodes[0].id && answer.nodes.length===1){
      button(views,'Về '+answer.nodes[0].name,()=>around(answer.nodes[0]));
    }else if(answer.nodes.length>1){
      const pick=add(views,'select');
      pick.setAttribute('aria-label','Chọn thực thể');
      for(const n of answer.nodes)add(pick,'option',n.name).value=n.id;
      pick.value=selected.id;
      pick.onchange=()=>around(answer.nodes.find(n=>n.id===pick.value));
    }
  }

  function draw(data){
    graph=data;
    nodes=new Map(data.nodes.map(n=>[n.id,n]));
    page=0;
    selected=nodes.get(data.context)||data.nodes[0];
    navigation(data===answer);
    plot();
  }

  function svg(parent,tag,attrs,text){
    const el=document.createElementNS('http://www.w3.org/2000/svg',tag);
    for(const [key,value] of Object.entries(attrs))el.setAttribute(key,value);
    if(text)el.textContent=text;
    parent.append(el);
    return el;
  }
  function interactive(parent,title,click,cls){
    const group=svg(parent,'g',{role:'button',tabindex:0,'aria-label':title,class:cls});
    svg(group,'title',{},title);
    group.onclick=click;
    group.onkeydown=e=>{
      if(e.key==='Enter'||e.key===' '){e.preventDefault();click()}
    };
    return group;
  }
  function highlight(key){
    orbit?.refresh();
    for(const el of map.querySelectorAll('[data-select]'))el.classList.toggle('chosen',el.dataset.select===key);
  }
  function inspect(n){
    selected=n;
    highlight(n.id);
    info.replaceChildren();
    add(info,'div',n.name,'net-heading');
    add(info,'small',types[n.type]?.[0]||n.type);
    if(n.rank){
      add(info,'p','PageRank '+Number(n.pagerank).toFixed(8)+'  ·  Hạng '+Number(n.rank).toLocaleString('vi-VN'));
      add(info,'small','Bậc '+n.degree+'  ·  Cộng đồng Leiden '+n.community);
    }
    const actions=add(info,'div','','net-actions');
    if(graph===answer||graph.context!==n.id)button(actions,'Mở mạng',()=>around(n));
    button(actions,'Hỏi tiếp về nút này',()=>{
      if(busy)return;
      topic(n);save();
      if(innerWidth<=760)close();
      input.focus({preventScroll:true});
    });
    const link=add(actions,'a','Hồ sơ ↗');
    link.href='/explore?id='+encodeURIComponent(n.id);link.target='_blank';link.rel='noopener';
    graph.edges.forEach((e,i)=>{
      if((e.source===n.id||e.target===n.id)&&shown.has(i)){
        const peer=nodes.get(e.source===n.id?e.target:e.source);
        button(info,'['+(i+1)+'] '+e.label+' · '+peer.name,()=>evidence(i),'ref');
      }
    });
  }

  function evidence(i){
    const e=graph.edges[i],ref=graph.sources[i];
    highlight('edge'+i);
    info.replaceChildren();
    add(info,'b',nodes.get(e.source).name+' → '+e.label+' → '+nodes.get(e.target).name);
    if(ref){
      add(info,'small',ref.title+' · '+ref.date);
      add(info,'p',ref.evidence);
      if(/^https?:\/\//i.test(ref.url)){
        const link=add(info,'a','Mở bài báo ↗');
        link.href=ref.url;link.target='_blank';link.rel='noopener';
      }
    }
    button(info,'Quay lại nút',()=>inspect(selected),'back');
  }

  function plot(){
    caption.replaceChildren();clearMap();legend.replaceChildren();
    get('orbit-tools').hidden=false;
    get('orbit-help').hidden=get('camera').hidden=!spatial;
    get('view3d').setAttribute('aria-pressed',spatial);
    get('view2d').setAttribute('aria-pressed',!spatial);
    map.classList.toggle('spatial',spatial);
    map.scrollTop=0;
    const center=nodes.get(graph.context)||graph.nodes[0];
    const chain=graph.chain, count=graph.edges.length;
    const neighbors=new Map();
    graph.edges.forEach((e,i)=>{
      const id=e.source===center.id?e.target:e.source;
      if(!neighbors.has(id))neighbors.set(id,[]);
      neighbors.get(id).push(i);
    });
    const slice=spatial?[...neighbors.entries()]:[...neighbors.entries()].slice(page*size,(page+1)*size);
    const groups=chain?graph.edges.map((_,i)=>[i]):slice.map(([,ids])=>ids);
    shown=new Set(groups.flat());
    const visible=chain?graph.nodes:[center,...slice.map(([id])=>nodes.get(id))];
    const pages=Math.ceil(neighbors.size/size);
    const description=chain?graph.steps+' bước qua phim · '+count+' cạnh':center.name+' · '+count+' quan hệ';
    add(caption,'span',description);
    if(!spatial&&!chain&&pages>1){
      const prev=button(caption,'‹',()=>{page--;plot()});
      prev.disabled=!page;prev.setAttribute('aria-label','Trang trước');
      add(caption,'small',(page+1)+' / '+pages);
      const next=button(caption,'›',()=>{page++;plot()});
      next.disabled=page===pages-1;next.setAttribute('aria-label','Trang sau');
    }
    const height=chain?Math.ceil(visible.length/3)*125+22:groups.length<=2?236:368;
    const canvas=svg(map,'svg',{viewBox:'0 0 400 '+height,'aria-label':description});
    const places=visible.map((n,i)=>{
      if(spatial)return [0,0];
      if(chain){
        const row=Math.floor(i/3);
        return [65+(row%2?2-i%3:i%3)*135,52+row*125];
      }
      if(groups.length===1)return [i?309:91,106];
      if(groups.length===2)return [200+(i===1?-133:i===2?133:0),105];
      if(!i)return [200,170];
      if(groups.length===3)return [[68,75],[332,75],[200,304]][i-1];
      if(groups.length===4)return [[68,56],[332,56],[68,286],[332,286]][i-1];
      return [i%2?66:334,52+Math.floor((i-1)/2)*119];
    });
    const badges=svg(canvas,'g',{});
    groups.forEach((indices,j)=>{
      const i=indices[0],e=graph.edges[i];
      const [x,y]=places[chain?j:0], [u,v]=places[j+1];
      const line=svg(canvas,'line',{x1:x,y1:y,x2:u,y2:v,stroke:'#aea5da','stroke-width':2});
      const choose=()=>{
        if(indices.length===1)return evidence(i);
        inspect(visible[j+1]);
        add(info,'small','Chọn một trong các vai trò ở trên để mở nguồn.');
      };
      line.onclick=choose;
      const cx=(x+u)/2, cy=(y+v)/2+(u===x?8:0);
      const tag=interactive(badges,indices.length===1?e.label+' · Xem nguồn '+(i+1):indices.length+' vai trò',choose,'link');
      tag.dataset.select='edge'+i;
      svg(tag,'rect',{x:cx-14,y:cy-11,width:28,height:22,rx:9,fill:'#fff',stroke:'#ccc4ef'});
      svg(tag,'text',{x:cx,y:cy+4,'text-anchor':'middle'},indices.length===1?String(i+1):'×'+indices.length);
    });
    canvas.append(badges);
    visible.forEach((n,i)=>{
      const [x,y]=places[i],r=!chain&&!i?25:19;
      const group=interactive(canvas,n.name,()=>inspect(n),'vertex');
      group.dataset.select=n.id;
      svg(group,'circle',{cx:x,cy:y,r,fill:types[n.type]?.[1]||'#64748b',stroke:'white','stroke-width':2});
      svg(group,'text',{x,y:y+5,'text-anchor':'middle',class:'initial'},n.name.split(/\s+/).slice(0,2).map(w=>w[0]).join('').toUpperCase());
      const label=svg(group,'text',{x,y:y+r+16,'text-anchor':'middle'},n.name);
      if(label.getComputedTextLength()>116){
        let lo=1,hi=n.name.length;
        while(lo<hi){
          const mid=Math.ceil((lo+hi)/2);
          label.textContent=n.name.slice(0,mid)+'…';
          if(label.getComputedTextLength()>116)hi=mid-1;
          else lo=mid;
        }
        label.textContent=n.name.slice(0,lo)+'…';
      }
    });
    for(const kind of new Set(visible.map(n=>n.type))){
      const [name,color]=types[kind]||[kind,'#64748b'];
      add(legend,'span',name).style.setProperty('--color',color);
    }
    add(legend,'small',spatial&&groups.length>8?'Chọn nút để xem quan hệ và nguồn':groups.some(g=>g.length>1)?'× là số vai trò · Chọn cạnh để kiểm tra':'Chọn số trên cạnh để xem nguồn');
    if(spatial)orbit=orbitView(canvas,visible,groups,chain,types,svg);
    inspect(center);
  }
  return {show,close};
})();
