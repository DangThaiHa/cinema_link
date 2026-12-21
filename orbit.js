function orbitView(canvas, visible, groups, chain, types, svg){
  const el=id=>document.getElementById(id);
  const panel=el('network'), N=visible.length;
  const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
  const vertices=[...canvas.querySelectorAll('.vertex')];
  const badges=[...canvas.querySelectorAll('.link')];
  const lines=[...canvas.querySelectorAll('line')];
  const dense=!chain && N>10;
  const defs=svg(canvas,'defs',{});
  for(const [type,[,color]] of Object.entries(types)){
    const g=svg(defs,'radialGradient',{id:'orb-'+type,cx:'32%',cy:'25%',r:'78%'});
    for(const [offset,fill,alpha] of [[0,'#fff',.58],[.36,color,1],[1,'#14123a',.42]]){
      svg(g,'stop',{offset,'stop-color':offset===.36?color:mix(color,fill,alpha)});
    }
  }
  function mix(a,b,f){
    const channels=[1,3,5].map(i=>Math.round((1-f)*parseInt(a.slice(i,i+2),16)+f*parseInt(b.slice(i,i+2),16)));
    return 'rgb('+channels.join(',')+')';
  }

  // Keep an ordered route readable. Direct neighbors occupy a sphere around the selected entity.
  const points=visible.map((node,i)=>{
    if(chain){
      const row=Math.floor(i/3), rows=Math.ceil(N/3);
      const x=(row%2?1-i%3:i%3-1);
      return [x*1.04,(row-(rows-1)/2)*.96,.4*Math.sin(i*1.7)];
    }
    if(N===2)return [i?.78:-.78,0,i?.32:-.32];
    if(!i)return [0,0,0];
    const k=i-1,m=N-1;
    if(m<=6){
      const t=2*Math.PI*k/m+(m===3?Math.PI/2:m===4?Math.PI/4:0);
      return [Math.cos(t)*1.07,Math.sin(t),.46*Math.cos(2*t+.55)+.15*Math.sin(t)];
    }
    if(m<=16){
      const a=2*Math.PI*k/m;
      const z=.63*Math.sin(3*a+.35);
      const radius=1.04*(1-z/4.5);
      return [radius*Math.cos(a),radius*Math.sin(a),z];
    }
    const y=1-2*(k+.5)/m,r=Math.sqrt(1-y*y),a=k*Math.PI*(3-Math.sqrt(5))+.46;
    return [r*Math.cos(a),y,r*Math.sin(a)];
  });
  const layer=svg(canvas,'g',{});
  const items=vertices.map((group,i)=>{
    const [initial,label]=group.querySelectorAll('text');
    const circle=group.querySelector('circle');
    circle.setAttribute('fill','url(#orb-'+visible[i].type+')');
    circle.setAttribute('cx',0);circle.setAttribute('cy',0);
    initial.setAttribute('x',0);label.setAttribute('x',0);
    layer.append(group);
    const width=label.getComputedTextLength()+10;
    return {circle,label,initial,group,width};
  });
  badges.forEach(b=>{
    const rect=b.querySelector('rect'), text=b.querySelector('text');
    rect.setAttribute('x',-14);rect.setAttribute('y',-11);
    text.setAttribute('x',0);text.setAttribute('y',4);
  });
  const guide=svg(canvas,'g',{'pointer-events':'none',fill:'none',stroke:'#c9c4ed','stroke-width':1,'stroke-dasharray':'3 5',opacity:.65});
  canvas.prepend(guide);
  const rings=chain?[]:[0,1,2].map(()=>svg(guide,'path',{}));
  const ringPoints=rings.map((_,i)=>Array.from({length:65},(_,j)=>{
    const a=j*Math.PI/32;
    const p=[Math.cos(a),Math.sin(a),0];
    return [p[i],p[(i+1)%3],p[(i+2)%3]];
  }));

  let yaw=0,pitch=0,zoom=1,panX=0,panY=0,frame=0,hover=-1;
  const reset=()=>{yaw=pitch=panX=panY=0;zoom=1;refresh()};
  function refresh(){
    if(!frame)frame=requestAnimationFrame(render);
  }
  function render(){
    frame=0;
    const W=canvas.clientWidth,H=canvas.clientHeight;
    if(!W||!H)return;
    canvas.setAttribute('viewBox','0 0 '+W+' '+H);
    const extent=chain?Math.max(1,Math.ceil(N/3)*.48-.48):1;
    const unit=Math.min((W-90)/2.42,(H-79)/(2.36*extent))*zoom;
    const cy=Math.cos(yaw),sy=Math.sin(yaw),cx=Math.cos(pitch),sx=Math.sin(pitch);
    const distance=Math.max(4.5,extent*3);
    function project([x,y,z]){
      const u=x*cy+z*sy,v=z*cy-x*sy;
      const depth=y*sx+v*cx,k=distance/(distance-depth);
      return {x:W/2+panX+unit*u*k,y:H/2-7+panY+unit*(y*cx-v*sx)*k,z:depth,k};
    }
    const pos=points.map(project);
    rings.forEach((ring,i)=>ring.setAttribute('d',ringPoints[i].map((p,j)=>{
      const t=project(p);return (j?'L':'M')+t.x+','+t.y;
    }).join('')));
    const boxes=[];
    function reserve(x,y,w,h,force=false){
      if(!force && boxes.some(b=>Math.abs(x-b.x)*2<w+b.w && Math.abs(y-b.y)*2<h+b.h))return false;
      boxes.push({x,y,w,h});
      return true;
    }
    const order=pos.map((_,i)=>i).sort((a,b)=>pos[a].z-pos[b].z);
    const selected=items.findIndex(it=>it.group.classList.contains('chosen'));
    const focused=vertices.indexOf(document.activeElement);
    const active=i=>i===hover||i===selected||i===focused;
    for(const i of order){
      const {x,y,k,z}=pos[i],it=items[i],focus=active(i);
      const base=!chain&&!i?22:dense?Math.max(6,55/Math.sqrt(N)):chain?16:18;
      const r=clamp(base*k*Math.sqrt(zoom)*(focus?1.13:1),4,33);
      pos[i].r=r;
      it.group.setAttribute('transform','translate('+x+' '+y+')');
      it.circle.setAttribute('r',r);
      it.initial.style.fontSize=Math.min(16,r*.74)+'px';
      it.initial.setAttribute('y',Math.min(5,r*.25));
      it.initial.style.display=r<9?'none':'';
      it.group.style.opacity=focus?1:clamp(.9+.25*z,.45,1);
      reserve(x,y,2*r+4,2*r+4,true);
    }
    // Only reorder when depth changes, so keyboard focus and pointer capture stay intact.
    if(!canvas.contains(document.activeElement)&&!pointers.size){
      const byDepth=[...order].sort((a,b)=>Number(active(a))-Number(active(b)));
      byDepth.forEach((i,j)=>{if(layer.children[j]!==vertices[i])layer.insertBefore(vertices[i],layer.children[j])});
    }
    for(const i of [...order].reverse().sort((a,b)=>Number(active(b))-Number(active(a)))){
      const {x,y,r}=pos[i],it=items[i],focus=active(i);
      const offset=clamp(x,it.width/2+3,W-it.width/2-3)-x;
      const dy=y+r+24>H?-r-11:r+18;
      let ok=x>=0&&x<=W&&y>=0&&y<=H;
      let labelY=dy;
      if(ok&&!reserve(x+offset,y+dy-4,it.width,18,focus)){
        labelY=-r-11;
        ok=y+labelY>=13&&reserve(x+offset,y+labelY-4,it.width,18);
      }
      it.label.setAttribute('x',offset);
      it.label.setAttribute('y',labelY);
      it.label.style.display=ok?'':'none';
    }
    lines.forEach((line,j)=>{
      const a=pos[chain?j:0],b=pos[j+1],badge=badges[j];
      const marked=badge.classList.contains('chosen')||j+1===hover||j+1===selected;
      line.setAttribute('x1',a.x);line.setAttribute('y1',a.y);
      line.setAttribute('x2',b.x);line.setAttribute('y2',b.y);
      line.setAttribute('stroke',marked?'#6542db':dense?'#9e94ca':'#9991ca');
      line.setAttribute('stroke-width',marked?2.7:dense?1:1.8);
      line.style.opacity=marked?1:dense?clamp(.42+b.z*.32,.12,.8):.86;
      const x=(a.x+b.x)/2,y=(a.y+b.y)/2;
      const show=(!dense||marked||zoom>1.8)&&reserve(x,y,30,24);
      badge.style.display=show?'':'none';
      badge.setAttribute('transform','translate('+x+' '+y+')');
    });
    el('zoom-level').textContent=Math.round(zoom*100)+'%';
  }

  function scale(f,x=0,y=0){
    const next=clamp(zoom*f,.35,5);
    panX=x+(panX-x)*next/zoom;
    panY=y+(panY-y)*next/zoom;
    zoom=next;
    refresh();
  }
  const pointers=new Map();
  let moved=false,dragStart;
  function gesture(){
    const [a,b]=pointers.values();
    return b?{x:(a.x+b.x)/2,y:(a.y+b.y)/2,d:Math.hypot(a.x-b.x,a.y-b.y)}:a;
  }
  canvas.addEventListener('pointerdown',e=>{
    if(e.button!==0||pointers.size>=2)return;
    if(!pointers.size){moved=false;dragStart={x:e.clientX,y:e.clientY}}
    else moved=true;
    pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});
    e.target.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener('pointermove',e=>{
    if(!pointers.has(e.pointerId))return;
    const before=gesture();
    pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});
    const after=gesture();
    if(!moved&&Math.hypot(after.x-dragStart.x,after.y-dragStart.y)<4)return;
    moved=true;
    canvas.classList.add('dragging');
    const dx=after.x-before.x,dy=after.y-before.y;
    if(pointers.size===2||e.shiftKey){
      if(before.d&&after.d){
        const rect=canvas.getBoundingClientRect();
        scale(after.d/before.d,before.x-rect.left-rect.width/2,before.y-rect.top-rect.height/2);
      }
      panX+=dx;panY+=dy;
    }else{yaw+=dx*.011;pitch-=dy*.011}
    refresh();
  });
  function release(e){
    pointers.delete(e.pointerId);
    if(!pointers.size){canvas.classList.remove('dragging');refresh()}
  }
  for(const event of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(event,release);
  canvas.addEventListener('click',e=>{if(moved&&e.detail){e.stopImmediatePropagation();e.preventDefault()}},true);
  canvas.addEventListener('wheel',e=>{
    e.preventDefault();
    const rect=canvas.getBoundingClientRect();
    scale(Math.exp(-clamp(e.deltaY*(e.deltaMode?16:1),-200,200)*.002),e.clientX-rect.left-rect.width/2,e.clientY-rect.top-rect.height/2);
  },{passive:false});
  canvas.setAttribute('tabindex','0');
  canvas.addEventListener('keydown',e=>{
    switch(e.key){
      case 'ArrowLeft':yaw-=.2;break;
      case 'ArrowRight':yaw+=.2;break;
      case 'ArrowUp':pitch+=.2;break;
      case 'ArrowDown':pitch-=.2;break;
      case '+':case '=':scale(1.2);break;
      case '-':scale(1/1.2);break;
      case 'Home':reset();break;
      default:return;
    }
    e.preventDefault();refresh();
  });
  vertices.forEach((g,i)=>{
    g.onpointerenter=e=>{if(e.pointerType==='mouse'&&!pointers.size){hover=i;refresh()}};
    g.onpointerleave=()=>{if(hover===i){hover=-1;refresh()}};
    g.onfocus=g.onblur=refresh;
  });
  el('zoom-in').onclick=()=>scale(1.25);
  el('zoom-out').onclick=()=>scale(.8);
  el('reset-camera').onclick=reset;
  function expanded(){
    const b=el('expand-map');
    b.title=panel.classList.contains('wide')?'Thu gọn':'Mở rộng';
    b.setAttribute('aria-label',b.title);
  }
  el('expand-map').onclick=()=>{panel.classList.toggle('wide');panel.scrollTop=0;expanded()};
  expanded();
  const observer=new ResizeObserver(refresh);
  observer.observe(canvas);
  render();
  return {refresh,dispose(){
    observer.disconnect();
    cancelAnimationFrame(frame);
    for(const id of ['zoom-in','zoom-out','reset-camera','expand-map'])el(id).onclick=null;
  }};
}
