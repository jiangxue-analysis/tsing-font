/* Polar atlas of Tsing's visible characters. Sectors group glyphs by use.
 * Within a sector, angle follows Unicode order and advance width. Squared
 * distance beyond the center aperture is proportional to the filled ink area.
 */
(() => {
  'use strict';
  const canvas = document.getElementById('plate-canvas');
  const data = window.TsingPolarData;
  if (!canvas || !data) return;
  let ctx;
  try { ctx = canvas.getContext('2d'); } catch { return; }
  if (!ctx) return;

  const root = document.documentElement;
  const stage = canvas.parentElement;
  const label = document.getElementById('plate-label');
  const readout = document.getElementById('plate-index');
  const announcement = document.getElementById('atlas-announcement');
  const presets = [...document.querySelectorAll('[data-plate]')];
  const palette = document.getElementById('scheme-dialog');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const tau = Math.PI*2;
  const rad = degrees => degrees*Math.PI/180;
  const clamp = (n,min=0,max=1) => Math.max(min,Math.min(max,n));
  const ease = n => 1-(1-clamp(n))**3;
  const endTime = 1300;
  const groups = [
    {key:'upper', name:'CAPITALS', from:-207, to:-112, chunks:3},
    {key:'lower', name:'LOWERCASE', from:-105, to:-1, chunks:3},
    {key:'digit', name:'NUMERALS', from:5, to:45, chunks:1},
    {key:'symbol', name:'SYMBOLS', from:50, to:147, chunks:4}
  ];
  const layouts = new Map();
  let weight = Number(document.querySelector('[data-hero-weight][aria-pressed="true"]')?.dataset.heroWeight || 400);
  let chosen = 65, hover = null, external = null, cursor = null, info = null;
  let width=0, height=0, dpr=1, frame=0, visible=true;
  let start=null, elapsed=endTime, waiting=!location.hash && root.dataset.boot==='pending';
  let scanTimer=0, scanStep=-1, alternate=false, blue, tones;
  const strip=document.createElement('canvas');
  const stripContext=strip.getContext('2d');
  const scanFrames=[
    {upper:.32, lower:.61, shift:.065, duration:95},
    {upper:.21, lower:.69, shift:-.08, mirror:.46, duration:100},
    {upper:.38, lower:.56, shift:.043, duration:125},
    {upper:.27, lower:.64, shift:-.017, duration:160}
  ];
  let route=null, previousRoute=null, routeChanged=0, lastMove=null;
  let pagePreview=false, playbackIndex=0;
  let playbackTimer=0, lastEdgePulse=-Infinity;
  const heldPointers=new Set();
  let activeTouches=0;
  const resumeDelay=220, letterDuration=720;
  const edgeDrawDuration=2600, edgeRestDuration=800;
  const traceDuration = 170;
  const moving = () => !reduced.matches && !['paused','reduced','unavailable'].includes(root.dataset.motion)
    && root.dataset.motionState !== 'static';

  function layout(w) {
    if (layouts.has(w)) return layouts.get(w);
    const glyphs=data.list(w);
    const sorted=glyphs.map(g=>g.ink).sort((a,b)=>a-b);
    const domain=Math.ceil(sorted[sorted.length-1]*10)/10;
    const distance = ink => Math.sqrt(.026 + .78*ink/domain);
    const nodes=[], wedges=[], captions=[];
    for (const group of groups) {
      const members=glyphs.filter(g=>g.group===group.key);
      const total=members.reduce((sum,g)=>sum+g.advance,0);
      const span=group.to-group.from;
      let advance=0;
      const local=members.map(g => {
        const angle=rad(group.from+span*(advance+g.advance/2)/total);
        advance+=g.advance;
        const radius=distance(g.ink);
        return {...g,angle,radius,x:Math.cos(angle)*radius,y:Math.sin(angle)*radius};
      });
      for (let j=0; j<group.chunks; j++) {
        const lo=Math.floor(local.length*j/group.chunks), hi=Math.floor(local.length*(j+1)/group.chunks);
        const a=lo ? (local[lo-1].angle+local[lo].angle)/2 : rad(group.from-1);
        const b=hi<local.length ? (local[hi-1].angle+local[hi].angle)/2 : rad(group.to+1);
        const edge=clamp(Math.max(...local.slice(lo,hi).map(n=>n.radius))+.065,.58,.98);
        wedges.push({a,b,edge,group:group.key});
      }
      nodes.push(...local);
      captions.push({name:group.name,angle:rad((group.from+group.to)/2),
        radius:Math.min(.97, Math.max(.79,...local.map(n=>n.radius+.105)))});
    }
    const quartile=p=>distance(sorted[Math.round((sorted.length-1)*p)]);
    const byPoint=new Map(nodes.map(n=>[n.point,n]));
    const capitals=nodes.filter(node=>node.group==='upper');
    const result={nodes,byPoint,capitals,wedges,captions,lo:quartile(.25),hi:quartile(.75)};
    layouts.set(w,result);
    return result;
  }

  function arc(x,y,r,a=0,b=tau) { ctx.beginPath(); ctx.arc(x,y,r,a,b); }
  function line(x,y,ex,ey) { ctx.beginPath(); ctx.moveTo(x,y); ctx.lineTo(ex,ey); }
  function stroke(color,alpha=1,size=1,dashes=[]) {
    ctx.strokeStyle=color; ctx.globalAlpha=alpha; ctx.lineWidth=size; ctx.setLineDash(dashes); ctx.stroke();
    ctx.globalAlpha=1; ctx.setLineDash([]);
  }
  function fill(color,alpha=1,rule='nonzero') {
    ctx.fillStyle=color; ctx.globalAlpha=alpha; ctx.fill(rule); ctx.globalAlpha=1;
  }
  function text(value,x,y,size,color,align='center') {
    ctx.font='500 '+size+'px "Tsing Text", sans-serif'; ctx.textAlign=align; ctx.textBaseline='middle';
    ctx.fillStyle=color; ctx.fillText(value,x,y);
  }
  function symbol(n,x,y,r,emphasis) {
    const size=n.contours===1 ? clamp(r*.019,2.6,6) : clamp(r*(.018+n.advance*.011),3.6,10.5);
    if (n.contours===2) arc(x,y,size);
    else {
      const sides=n.contours===1 ? 3 : 6;
      ctx.beginPath();
      for (let i=0;i<sides;i++) {
        const a=i*tau/sides+(sides===3 ? Math.PI/2 : 0);
        const px=x+Math.cos(a)*size, py=y+Math.sin(a)*size;
        if (i) ctx.lineTo(px,py); else ctx.moveTo(px,py);
      }
      ctx.closePath();
    }
    if (n.contours===1) fill(blue,emphasis);
    else {
      ctx.save();
      ctx.globalCompositeOperation='destination-out';
      fill('#000',emphasis);
      ctx.restore();
      stroke(blue,emphasis,Math.max(.95,r*.0042));
    }
    return size;
  }

  // Choose once per pointer gesture, so the network holds still while being read.
  function traceFrom(point, force=false) {
    if ((route?.point ?? null)===point && !force) return;
    if (point!==null && route?.point!==point) pulseFrame();
    previousRoute=moving()?route:null;
    route=null;
    if (point!==null) {
      const atlas=layout(weight), origin=atlas.byPoint.get(point);
      if (origin) {
        const candidates=atlas.nodes.map(node=>({node,d:Math.hypot(node.x-origin.x,node.y-origin.y)}))
          .filter(({d})=>d>.075).sort((a,b)=>a.d-b.d).slice(0,14);
        const pick=()=>candidates.splice(Math.floor(Math.random()*candidates.length),1)[0].node;
        const a=pick(), b=pick(), c=pick();
        route={point, edges:[[origin,a],[a,b],[origin,c]]};
      }
    }
    routeChanged=performance.now();
    schedule();
  }
  function drawTrace(bundle,r,progress,alpha) {
    if (!bundle || alpha<=0) return;
    bundle.edges.forEach(([a,b],i)=>{
      const span=ease((progress-i*.11)/(1-i*.11));
      if (span<=0) return;
      const x=(a.x+(b.x-a.x)*span)*r, y=(a.y+(b.y-a.y)*span)*r;
      line(a.x*r,a.y*r,x,y);
      stroke(blue,alpha*(i===0?.84:.59),i===0?1.35:1);
      if (span>.995) {
        arc(x,y,clamp(r*.031,4,9));
        stroke(blue,alpha*.60,.85);
      }
    });
  }

  function captionPositions(atlas,r,size) {
    if (atlas.captionWidth===width && atlas.positions) return atlas.positions;
    ctx.font='500 '+size+'px "Tsing Text", sans-serif';
    atlas.positions=atlas.captions.map(caption=>{
      const half=ctx.measureText(caption.name).width/2;
      let best=Infinity, position;
      for (const offset of [0,.10,-.10,.20,-.20]) {
        for (const delta of [0,.04,-.04,.08,-.08]) {
          const angle=caption.angle+offset, radius=clamp(caption.radius+delta,.72,1.02)*r;
          const x=clamp(Math.cos(angle)*radius,-width/2+half+7,width/2-half-7);
          const y=Math.sin(angle)*radius;
          let cost=Math.abs(delta)*5+Math.abs(offset);
          for (const n of atlas.nodes) {
            const dx=Math.max(Math.abs(n.x*r-x)-half-3,0);
            const dy=Math.max(Math.abs(n.y*r-y)-size*.6,0);
            const margin=n.contours===1 ? r*.021 : r*.032;
            cost+=Math.max(0,margin+3-Math.hypot(dx,dy));
          }
          if (cost<best) { best=cost; position={name:caption.name,x,y}; }
        }
      }
      return position;
    });
    atlas.captionWidth=width;
    return atlas.positions;
  }

  // Copy only the affected rows from the freshly drawn atlas, including their alpha.
  function displaceStrip(top, thickness, offset, mirrored=false) {
    const w=canvas.width, y=Math.round(canvas.height*top), h=Math.max(1,Math.round(canvas.height*thickness));
    stripContext.clearRect(0,0,w,h);
    stripContext.drawImage(canvas,0,y,w,h,0,0,w,h);
    ctx.save();
    ctx.setTransform(1,0,0,1,0,0);
    ctx.clearRect(0,y,w,h);
    ctx.translate(Math.round(offset*w),y);
    if (mirrored) { ctx.translate(w,h); ctx.scale(-1,-1); }
    ctx.drawImage(strip,0,0,w,h,0,0,w,h);
    ctx.restore();
  }
  function drawScan() {
    const step=scanFrames[scanStep];
    if (!step || !stripContext) return;
    const h=Math.ceil(canvas.height*.075);
    if (strip.width!==canvas.width || strip.height!==h) { strip.width=canvas.width; strip.height=h; }
    const offset=alternate?step.shift:-step.shift;
    displaceStrip(step.upper,.064,offset);
    displaceStrip(step.lower,.045,-offset*.8);
    if (step.mirror) displaceStrip(step.mirror,.028,offset*.4,true);
  }

  function draw(now) {
    frame=0;
    if (!visible || document.hidden || !width || !height) return;
    if (start!==null) {
      elapsed=moving()?Math.min(endTime,now-start):endTime;
      if(elapsed>=endTime) start=null;
    }
    const t=waiting?0:elapsed;
    const cx=width*.5, cy=height*.48, r=Math.min(width,height)*.445;
    const atlas=layout(weight);
    const selected=atlas.byPoint.get(hover??external??chosen);
    const inspecting=hover!==null || external!==null;
    const transition=moving()?clamp((now-routeChanged)/traceDuration):1;
    const fade=ease(t/600), reveal=ease((t-100)/1050);
    ctx.setTransform(dpr,0,0,dpr,0,0);
    ctx.clearRect(0,0,width,height);

    ctx.save(); ctx.translate(cx,cy);
    // Variable sector boundaries follow the outermost glyphs in each Unicode run.
    for (const sector of atlas.wedges) {
      const inner=r*.24;
      ctx.beginPath(); ctx.arc(0,0,sector.edge*r,sector.a,sector.b);
      ctx.arc(0,0,inner,sector.b,sector.a,true); ctx.closePath();
      fill(tones.muted,(inspecting&&sector.group===selected.group ? .09:.035)*fade);
      stroke(tones.subtle,.22*fade,.8);
    }
    for (const scale of [.25,.5,.75,1]) {
      arc(0,0,r*scale); stroke(tones.subtle,.39*fade,.7,[1,4]);
    }
    for (const a of [0,Math.PI/2,-Math.PI/4]) {
      const x=Math.cos(a)*r*1.12, y=Math.sin(a)*r*1.12;
      line(-x,-y,x,y); stroke(tones.subtle,.28*fade,.65,[1,4]);
    }

    // The hatched belt spans the first and third quartiles of actual ink area.
    ctx.save();
    ctx.beginPath(); ctx.arc(0,0,atlas.hi*r,0,tau); ctx.arc(0,0,atlas.lo*r,0,tau,true); ctx.clip('evenodd');
    ctx.fillStyle=blue; ctx.globalAlpha=.044*fade; ctx.fillRect(-r,-r,2*r,2*r); ctx.globalAlpha=1;
    ctx.beginPath();
    const pitch=clamp(width*.009,3.2,6.5);
    for (let x=-r*3; x<r; x+=pitch) { ctx.moveTo(x,r); ctx.lineTo(x+2*r,-r); }
    stroke(blue,.18*fade,1.05); ctx.restore();
    for (const s of [atlas.lo,atlas.hi]) { arc(0,0,s*r); stroke(blue,.42*fade,.85,[2,4]); }

    if (selected && reveal>.6) {
      const dx=Math.cos(selected.angle), dy=Math.sin(selected.angle);
      line(dx*r*.18,dy*r*.18,dx*r,dy*r);
      stroke(blue,inspecting?.49:.23,.75,[2,4]);
    }
    drawTrace(previousRoute,r,1,(1-transition)*reveal);
    drawTrace(route,r,transition,reveal);
    for (let i=0;i<atlas.nodes.length;i++) {
      const n=atlas.nodes[i];
      const alpha=clamp(reveal*1.36-.36*i/atlas.nodes.length);
      const gain=inspecting&&n.group!==selected.group ? .57 : 1;
      symbol(n,n.x*r,n.y*r,r,alpha*gain*(n.contours===1?.97:.86));
    }

    // Short labels sit on the margins of their sectors, beyond the marker field.
    if (fade>.8) {
      const size=clamp(width*.017,6.8,12);
      for (const caption of captionPositions(atlas,r,size)) {
        text(caption.name,caption.x,caption.y,size,tones.muted);
      }
    }
    if (selected && reveal>.55) {
      const x=selected.x*r, y=selected.y*r;
      const s=clamp(r*.044,6,15);
      arc(x,y,s); stroke(blue,.98,1.2);
      arc(x,y,s+3.5); stroke(blue,.46,.8,[1,3]);
      if (cursor) {
        const px=(cursor.x-.5)*width, py=(cursor.y-.48)*height;
        line(x,y,px,py); stroke(blue,.65,.85,[2,3]);
        line(px-3.5,py,px+3.5,py); stroke(tones.ink,.85,.8);
        line(px,py-3.5,px,py+3.5); stroke(tones.ink,.85,.8);
      }
      const short=selected.char;
      const dir=x>r*.50 ? -1 : 1;
      const lift=y<-r*.56 ? 1 : -1;
      const x1=x+dir*(s+6), y1=y+lift*(s+5);
      ctx.beginPath(); ctx.moveTo(x+dir*s*.72,y+lift*s*.72); ctx.lineTo(x1,y1); ctx.lineTo(x1+dir*8,y1);
      stroke(blue,.84,.9);
      const fontSize=clamp(width*.026,10,17);
      ctx.font='500 '+fontSize+'px "Tsing Text", sans-serif';
      const tw=ctx.measureText(short).width;
      const tx=x1+dir*(12+tw/2);
      ctx.save(); ctx.globalCompositeOperation='destination-out';
      ctx.textAlign='center'; ctx.textBaseline='middle'; ctx.lineWidth=3;
      ctx.strokeStyle='#000'; ctx.strokeText(short,tx,y1); ctx.restore();
      text(short,tx,y1,fontSize,tones.ink);
    }
    ctx.restore();
    drawScan();
    if (selected && info!==selected) {
      label.textContent=selected.char+' / U+'+selected.point.toString(16).padStart(4,'0').toUpperCase();
      readout.textContent='INK '+selected.ink.toFixed(3)+' EM²';
      info=selected;
    }
    canvas.dataset.ready='true';
    if (transition>=1) previousRoute=null;
    if (start!==null || (transition<1 && (route||previousRoute))) schedule();
  }

  function schedule() {
    if (!frame && visible && !document.hidden) frame=requestAnimationFrame(draw);
  }
  function stopScan() {
    clearTimeout(scanTimer);
    if (scanStep<0) return;
    scanStep=-1; delete stage.dataset.scan; schedule();
  }
  function advanceScan() {
    if (scanStep===scanFrames.length-1) { stopScan(); return; }
    scanStep++;
    schedule();
    scanTimer=setTimeout(advanceScan,scanFrames[scanStep].duration);
  }
  function scan() {
    stopScan();
    if (!moving() || !visible || root.dataset.screen!=='top' || document.hidden || palette?.open || root.dataset.menu==='open') return;
    alternate=!alternate; stage.dataset.scan=alternate?'a':'b';
    advanceScan();
  }
  function settle() {
    stopScan(); waiting=false; start=null; elapsed=endTime; schedule();
  }
  function enter() {
    if (!moving() || document.hidden) { settle(); return; }
    waiting=false; elapsed=0; start=performance.now();
    stopScan(); scanTimer=setTimeout(scan,250);
    pulseFrame(); schedule();
  }
  function broadcast(point,commit=false) {
    document.dispatchEvent(new CustomEvent('tsing:glyph-preview',{detail:{source:'polar',point,commit}}));
  }
  function motionAvailable() {
    return !document.hidden && root.dataset.boot==='done' && root.dataset.motion==='gsap'
      && moving() && root.dataset.menu!=='open' && !palette?.open;
  }
  function canAnimateHome() {
    return visible && root.dataset.screen==='top' && motionAvailable();
  }
  function pulseFrame(chapterChange=false) {
    const now=performance.now();
    if (!motionAvailable()) return;
    if (!chapterChange && (!visible || root.dataset.screen!=='top')) return;
    if (now-lastEdgePulse<edgeDrawDuration+(chapterChange?0:edgeRestDuration)) return;
    root.dataset.edgePulse=root.dataset.edgePulse==='a'?'b':'a';
    lastEdgePulse=now;
  }
  function armPlayback(delay=resumeDelay) {
    clearTimeout(playbackTimer);
    if (canPlay()) playbackTimer=setTimeout(playNext,delay);
  }
  function canPlay() { return !activeTouches && !heldPointers.size && canAnimateHome(); }
  function playNext() {
    if (!canPlay()) return;
    const {capitals}=layout(weight);
    playbackIndex=(playbackIndex+1)%capitals.length;
    pagePreview=false;
    previewCapital(capitals[playbackIndex].point);
    armPlayback(letterDuration);
  }
  function pin(point) {
    chosen=point;
    const index=layout(weight).capitals.findIndex(node=>node.point===point);
    if (index>=0) playbackIndex=index;
    for (const button of presets) {
      button.setAttribute('aria-pressed',String(button.dataset.plate.codePointAt(0)===point));
    }
  }
  function setChosen(point,announce=false) {
    pagePreview=false;
    pin(point);
    hover=null; external=null; cursor=null; lastMove=null;
    traceFrom(chosen,true);
    broadcast(chosen,true);
    scan();
    if (announce) {
      const g=layout(weight).nodes.find(n=>n.point===point);
      announcement.textContent=g.char+', '+g.contours+' contours, ink area '+g.ink.toFixed(3)+' square em.';
    }
    schedule();
  }
  function nearest(event) {
    const rect=canvas.getBoundingClientRect();
    const px=event.clientX-rect.left, py=event.clientY-rect.top;
    const r=Math.min(width,height)*.445;
    const x=(px-width*.5)/r, y=(py-height*.48)/r;
    const length=Math.hypot(x,y);
    if (length<.16 || length>1.02) return null;
    let distance=Infinity, best=null;
    for(const n of layout(weight).nodes) {
      const d=(n.x-x)**2+(n.y-y)**2;
      if(d<distance) {distance=d;best=n;}
    }
    return {node:best,x:px/width,y:py/height};
  }
  function clearHover() {
    pagePreview=false;
    const hadHover=hover!==null;
    hover=null; cursor=null; lastMove=null;
    traceFrom(external);
    if (hadHover) broadcast(null);
    schedule();
  }
  function previewCapital(point) {
    hover=point; external=null; cursor=null; lastMove=null;
    traceFrom(point,true); broadcast(point);
  }
  function moveOnPage(event) {
    const {capitals}=layout(weight);
    const columns=Math.ceil(capitals.length/2);
    const column=clamp(Math.floor(event.clientX/innerWidth*columns),0,columns-1);
    const row=event.clientY<innerHeight/2 ? 0 : 1;
    const point=capitals[Math.min(row*columns+column,capitals.length-1)].point;
    if (!pagePreview || hover!==point) previewCapital(point);
    pagePreview=true;
  }
  document.addEventListener('pointermove',event=>{
    if (event.pointerType==='mouse' && !event.buttons) heldPointers.delete(event.pointerId);
    armPlayback();
    if (event.pointerType==='touch' || event.buttons || root.dataset.screen!=='top' || document.hidden) return;
    if (event.target.closest('.boot-screen,dialog[open]')) { if (pagePreview) clearHover(); return; }
    // These targets publish their exact glyph through the shared preview event.
    if (event.target.closest('.atlas-orbits,.measure-row')) return;
    const hit=event.target===canvas && width && height ? nearest(event) : null;
    if (!hit) { moveOnPage(event); return; }
    pagePreview=false;
    const changed=hover!==hit.node.point;
    hover=hit.node.point; external=null; cursor=hit;
    const now=performance.now();
    const travelled=lastMove?Math.hypot((hit.x-lastMove.x)*width,(hit.y-lastMove.y)*height):Infinity;
    if (changed || (travelled>=18 && now-routeChanged>=100)) {
      traceFrom(hover,true); lastMove=hit;
    }
    if (changed) broadcast(hover);
    schedule();
  },{passive:true});
  document.addEventListener('pointerdown',event=>{
    heldPointers.add(event.pointerId); clearTimeout(playbackTimer);
  },{capture:true,passive:true});
  function releasePointer(event) {
    heldPointers.delete(event.pointerId); armPlayback();
  }
  window.addEventListener('pointerup',releasePointer,{capture:true,passive:true});
  window.addEventListener('pointercancel',releasePointer,{capture:true,passive:true});
  // Native scrolling can cancel a pointer long before the finger lifts.
  for (const type of ['touchstart','touchend','touchcancel']) {
    document.addEventListener(type,event=>{
      activeTouches=event.touches.length;
      armPlayback();
    },{capture:true,passive:true});
  }
  window.addEventListener('scroll',()=>armPlayback(),{passive:true});
  for (const type of ['wheel','focusin','keydown','click']) {
    document.addEventListener(type,()=>armPlayback(letterDuration),{capture:true,passive:true});
  }
  document.documentElement.addEventListener('pointerleave',clearHover);
  window.addEventListener('blur',()=>{ activeTouches=0; heldPointers.clear(); clearHover(); armPlayback(); });
  document.addEventListener('keydown',event=>{
    if (event.key==='Escape' && pagePreview) clearHover();
  });
  canvas.addEventListener('blur',clearHover);
  canvas.addEventListener('click',event=>{
    if(!event.detail) return;
    const hit=nearest(event);
    if(hit) setChosen(hit.node.point,true);
  });
  canvas.addEventListener('keydown',event=>{
    if(event.key==='Escape') { clearHover(); return; }
    if(!['ArrowLeft','ArrowUp','ArrowRight','ArrowDown'].includes(event.key) || event.ctrlKey || event.metaKey || event.altKey) return;
    event.preventDefault();
    const list=layout(weight).nodes;
    const i=list.findIndex(n=>n.point===(hover??external??chosen));
    const step=event.key==='ArrowLeft'||event.key==='ArrowUp'?-1:1;
    setChosen(list[(list.length+i+step)%list.length].point,true);
  });
  for(const button of presets) button.addEventListener('click',()=>setChosen(button.dataset.plate.codePointAt(0)));
  document.addEventListener('tsing:glyph-preview',event=>{
    const {source,point,commit}=event.detail||{};
    if (source!=='repertoire' && source!=='measure') return;
    if (point!==null) { pagePreview=false; hover=null; cursor=null; lastMove=null; }
    external=layout(weight).byPoint.has(point)?point:null;
    if (commit && external!==null) { pin(external); scan(); }
    // Whitespace belongs to the repertoire, but has no ink to plot.
    traceFrom(hover??external);
    schedule();
  });
  for(const button of document.querySelectorAll('[data-hero-weight],[data-demo-weight]')) button.addEventListener('click',()=>{
    const next=Number(button.dataset.heroWeight||button.dataset.demoWeight);
    if(!data.weights.includes(next)||weight===next) return;
    weight=next; clearHover(); traceFrom(external??chosen,true); schedule();
  });
  function appearance() {
    const style=getComputedStyle(stage);
    const token=name=>style.getPropertyValue(name).trim();
    blue=token('--atlas-blue');
    tones={ink:token('--ink'),muted:token('--muted'),subtle:token('--subtle')};
    if(!moving()||(waiting&&root.dataset.boot==='done')) settle();
    else schedule();
  }
  function resize() {
    const box=canvas.getBoundingClientRect();
    if(!box.width||!box.height) return;
    width=box.width; height=box.height; dpr=Math.min(devicePixelRatio||1,2);
    canvas.width=Math.round(width*dpr); canvas.height=Math.round(height*dpr); schedule();
  }
  document.addEventListener('tsing:dial-start',enter);
  document.addEventListener('tsing:dial-finish',()=>{clearHover();settle();});
  document.addEventListener('tsing:screenchange',event=>{
    if (event.detail.previous && event.detail.id!=='top') pulseFrame(true);
  });
  function syncPlayback() {
    if (!motionAvailable() || (root.dataset.screen==='top' && !visible)) {
      delete root.dataset.edgePulse;
      lastEdgePulse=-Infinity;
      if (palette?.open || root.dataset.menu==='open') stopScan();
    }
    armPlayback(letterDuration);
  }
  new MutationObserver(appearance).observe(root,{attributes:true,attributeFilter:['data-scheme','data-theme','data-motion','data-motion-state','data-boot']});
  const playbackObserver=new MutationObserver(syncPlayback);
  playbackObserver.observe(root,{attributes:true,attributeFilter:['data-screen','data-boot','data-motion','data-menu']});
  if (palette) playbackObserver.observe(palette,{attributes:true,attributeFilter:['open']});
  reduced.addEventListener('change',appearance);
  if ('ResizeObserver' in window) new ResizeObserver(resize).observe(canvas);
  window.addEventListener('resize',resize,{passive:true});
  document.fonts?.addEventListener('loadingdone',()=>{
    for (const atlas of layouts.values()) atlas.positions=null;
    schedule();
  });
  if('IntersectionObserver' in window) new IntersectionObserver(([entry])=>{
    visible=entry.isIntersecting;
    if(visible) schedule();
    else { cancelAnimationFrame(frame);frame=0; clearHover(); stopScan(); }
    syncPlayback();
  }).observe(canvas);
  document.addEventListener('visibilitychange',()=>{
    if(document.hidden) {activeTouches=0;heldPointers.clear();cancelAnimationFrame(frame);frame=0;clearHover();settle();}
    else schedule();
    syncPlayback();
  });
  canvas.tabIndex=0; appearance(); resize(); armPlayback(letterDuration);
})();
