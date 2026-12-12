/* Polar Unicode address map. Angle reads the last hexadecimal digit.
 * The six outer tracks hold Basic Latin; each inner track is an extension block. */
(() => {
  'use strict';

  const labels = ['MATH', 'PUNCT.', 'LATIN-1', 'ASCII'];
  const origin = { x: 90, y: 84 };
  const plotWidth = 180, plotHeight = 90;
  const angle = nibble => (-163 + nibble * 146 / 15) * Math.PI / 180;
  const polar = (track, nibble) => {
    const a = angle(nibble), r = 14 + track * 8;
    return { x: origin.x + Math.cos(a) * r * 1.12, y: origin.y + Math.sin(a) * r };
  };

  function position(point, index) {
    const block = point < 0x80 ? 3 : point < 0x100 ? 2 : point < 0x2200 ? 1 : 0;
    const track = block === 3 ? block + (point >> 4) - 2 : block;
    return { point, index, block, ...polar(track, point % 16) };
  }

  function span(className) {
    const element = document.createElement('span');
    element.className = className;
    return element;
  }

  function mount(codepoints) {
    const atlas = document.querySelector('[data-character-atlas]');
    const link = atlas?.closest('a');
    if (!link || atlas.childElementCount || !codepoints.length) return;
    const nodes = [...codepoints].sort((a,b) => a-b).map(position);
    const byPoint = new Map(nodes.map(node => [node.point,node]));
    const readout = span('atlas-readout');
    const letter = span('atlas-letter');
    const code = span('atlas-code');
    const block = span('atlas-block');
    const canvas = document.createElement('canvas');
    const live = span('sr-only');
    canvas.className = 'atlas-orbits';
    canvas.setAttribute('aria-hidden','true');
    live.setAttribute('aria-live','polite');
    live.setAttribute('aria-atomic','true');
    readout.setAttribute('aria-hidden','true');
    readout.append(letter,code,block);
    atlas.append(readout,canvas,live);
    link.setAttribute('aria-label',`Character atlas, ${nodes.length} code points. Open glyphs.`);
    link.setAttribute('aria-description','Use the arrow keys to inspect characters. Enter opens the character sheet.');

    const ctx = canvas.getContext('2d');
    const reduced = matchMedia('(prefers-reduced-motion: reduce)');
    const moving = () => !reduced.matches && document.documentElement.dataset.motion === 'gsap';
    let resting = byPoint.get(65) || nodes[0];
    let readoutTween;
    let active, local = false, current = [], from = [], target = [], started = 0, frame = 0;
    let scale = 1, dx = 0, dy = 0, pixelRatio = 1, colors, contours = new Map();

    function pickLinks(node) {
      const near = nodes.filter(other => other !== node)
        .sort((a,b) => (a.x-node.x)**2+(a.y-node.y)**2 - (b.x-node.x)**2-(b.y-node.y)**2)
        .slice(0,8);
      const picked = [node];
      while (picked.length < 4 && near.length) {
        picked.push(near.splice(Math.floor(Math.random()*near.length),1)[0]);
      }
      return picked;
    }

    function paint(now) {
      frame = 0;
      if (!ctx || !canvas.width || !colors || !target.length) return;
      const progress = moving() ? Math.min(1,(now-started)/175) : 1;
      const t = 1-(1-progress)**3;
      current = target.map((node,i) => ({
        x: from[i].x+(node.x-from[i].x)*t,
        y: from[i].y+(node.y-from[i].y)*t
      }));
      ctx.setTransform(1,0,0,1,0,0); ctx.clearRect(0,0,canvas.width,canvas.height);
      ctx.setTransform(scale*pixelRatio,0,0,scale*pixelRatio,dx*pixelRatio,dy*pixelRatio);
      ctx.lineJoin='round';
      // Facet the registration arcs at the hexadecimal quadrant ticks.
      const ticks = [0,3,6,9,12,15];
      ctx.beginPath();
      for (const track of [0,2,3,8]) {
        ticks.forEach((tick,i) => {
          const p=polar(track,tick);
          if (i) ctx.lineTo(p.x,p.y); else ctx.moveTo(p.x,p.y);
        });
      }
      for (const tick of [0,7.5,15]) {
        const a=polar(-.6,tick), b=polar(8.7,tick);
        ctx.moveTo(a.x,a.y); ctx.lineTo(b.x,b.y);
      }
      ctx.strokeStyle=colors.line; ctx.lineWidth=.8; ctx.globalAlpha=.73; ctx.stroke();
      for (const node of nodes) {
        const count = contours.get(node.point) || 1;
        const size = node.block === active.block ? 1.63 : 1.4;
        ctx.beginPath();
        if (count === 2) ctx.arc(node.x,node.y,size,0,Math.PI*2);
        else {
          const sides = count > 2 ? 6 : 3;
          for (let i=0;i<sides;i++) {
            const a=Math.PI/2+i*Math.PI*2/sides;
            const x=node.x+Math.cos(a)*size, y=node.y+Math.sin(a)*size;
            if (i) ctx.lineTo(x,y); else ctx.moveTo(x,y);
          }
          ctx.closePath();
        }
        ctx.globalAlpha = node.block === active.block ? .9 : .62;
        ctx.fillStyle=ctx.strokeStyle=colors.muted;
        if (count === 1) ctx.fill();
        else { ctx.lineWidth=.8; ctx.stroke(); }
      }
      const [a,b,c,d]=current;
      // The blue spoke follows the inspected low nibble, even between tracks.
      const bearing=Math.atan2(a.y-origin.y,(a.x-origin.x)/1.12);
      const unit={x:Math.cos(bearing)*1.12,y:Math.sin(bearing)};
      ctx.globalAlpha=.60;ctx.strokeStyle=colors.accent;ctx.lineWidth=.95;
      ctx.beginPath();ctx.moveTo(origin.x+unit.x*7,origin.y+unit.y*7);
      ctx.lineTo(origin.x+unit.x*82,origin.y+unit.y*82);ctx.stroke();
      ctx.beginPath();ctx.arc(origin.x+unit.x*82,origin.y+unit.y*82,1.7,0,Math.PI*2);
      ctx.fillStyle=colors.accent;ctx.globalAlpha=1;ctx.fill();
      ctx.globalAlpha=1; ctx.beginPath();
      ctx.moveTo(a.x,a.y);ctx.lineTo(b.x,b.y);ctx.lineTo(c.x,c.y);ctx.closePath();
      ctx.fillStyle=colors.accent;ctx.globalAlpha=.13;ctx.fill();
      ctx.moveTo(a.x,a.y);ctx.lineTo(d.x,d.y);
      ctx.strokeStyle=colors.accent;ctx.globalAlpha=1;ctx.lineWidth=1.25;ctx.stroke();
      for (const p of current.slice(1)) { ctx.beginPath();ctx.arc(p.x,p.y,1.8,0,Math.PI*2);ctx.fill(); }
      ctx.beginPath();
      for (let i=0;i<=6;i++) {
        const rad=i*Math.PI/3;
        const x=a.x+Math.cos(rad)*5.6, y=a.y+Math.sin(rad)*5.6;
        if (i) ctx.lineTo(x,y); else ctx.moveTo(x,y);
      }
      ctx.lineWidth=1.15;ctx.stroke();
      ctx.beginPath();ctx.arc(a.x,a.y,2.25,0,Math.PI*2);ctx.fill();
      if (progress < 1) schedule();
    }

    function schedule() {
      if (!frame && !document.hidden && canvas.clientWidth) frame=requestAnimationFrame(paint);
    }
    function refreshColors() {
      const css=getComputedStyle(atlas);
      colors={accent:css.getPropertyValue('--accent').trim(),muted:css.getPropertyValue('--muted').trim(),
        line:css.getPropertyValue('--line').trim()};
      if (!moving()) readoutTween?.cancel();
      schedule();
    }
    function resize() {
      if (!ctx) return;
      const { width, height }=canvas.getBoundingClientRect();
      if (!width || !height) return;
      pixelRatio=Math.min(devicePixelRatio||1,2);
      canvas.width=Math.round(width*pixelRatio);canvas.height=Math.round(height*pixelRatio);
      scale=Math.min(width/plotWidth,height/plotHeight);
      dx=(width-scale*plotWidth)/2;dy=(height-scale*plotHeight)/2;
      schedule();
    }
    function readContours(weight) {
      const data=window.TsingPolarData?.list(weight);
      if (data) contours=new Map(data.map(g=>[g.point,g.contours]));
      readout.style.setProperty('--atlas-weight',weight);
      schedule();
    }

    function show(node, announce=false) {
      if (active === node) return;
      if (active && moving() && typeof letter.animate === 'function') {
        readoutTween?.cancel();
        readoutTween=letter.animate([{opacity:.44,transform:'translateY(3px)'},{opacity:1,transform:'translateY(0)'}],
          {duration:130,easing:'ease-out'});
      }
      active=node;
      const space=node.point===32||node.point===160;
      letter.textContent=space?'SP':String.fromCodePoint(node.point);
      letter.toggleAttribute('data-space',space);
      code.textContent='U+'+node.point.toString(16).toUpperCase().padStart(4,'0');
      block.textContent=labels[node.block];
      target=pickLinks(node);
      from= current.length ? current : target;
      started=performance.now();
      if (announce) live.textContent=(space?'Space':letter.textContent)+', '+code.textContent;
      schedule();
    }
    function send(point) {
      document.dispatchEvent(new CustomEvent('tsing:glyph-preview',{detail:{source:'repertoire',point}}));
    }
    function inspect(node, announce=false) {
      if (local && node===active) return;
      local=true;show(node,announce);send(node.point);
    }
    function release() {
      if (!local) return;
      local=false;show(resting);send(null);
    }
    canvas.addEventListener('pointermove',event=>{
      if (event.pointerType==='touch') return;
      const rect=canvas.getBoundingClientRect();
      const x=(event.clientX-rect.left-dx)/scale, y=(event.clientY-rect.top-dy)/scale;
      let closest=nodes[0], best=Infinity;
      for (const node of nodes) {
        const distance=(node.x-x)**2+(node.y-y)**2;
        if (distance<best) {best=distance;closest=node;}
      }
      inspect(closest);
    },{passive:true});
    canvas.addEventListener('pointerleave',release);
    link.addEventListener('pointerleave',release);
    link.addEventListener('blur',release);
    link.addEventListener('keydown',event=>{
      if (event.altKey||event.ctrlKey||event.metaKey||event.shiftKey) return;
      if (event.key==='Escape') {release();return;}
      const steps={ArrowRight:1,ArrowLeft:-1,ArrowDown:16,ArrowUp:-16};
      if (!Object.hasOwn(steps,event.key)) return;
      event.preventDefault();inspect(nodes[(active.index+nodes.length+steps[event.key])%nodes.length],true);
    });
    document.addEventListener('tsing:glyph-preview',event=>{
      const detail=event.detail;
      if (!detail || detail.source==='repertoire') return;
      const node=byPoint.get(detail.point);
      if (node && detail.commit) resting=node;
      if (node) local=false;
      if (!local) show(node||resting);
    });
    document.querySelectorAll('[data-hero-weight],[data-demo-weight]').forEach(button=>{
      button.addEventListener('click',()=>readContours(Number(button.dataset.heroWeight||button.dataset.demoWeight)));
    });
    new MutationObserver(refreshColors).observe(document.documentElement,{
      attributes:true,attributeFilter:['data-scheme','data-motion']
    });
    reduced.addEventListener('change',refreshColors);
    if ('ResizeObserver' in window) new ResizeObserver(resize).observe(canvas);
    window.addEventListener('resize',resize,{passive:true});
    document.addEventListener('visibilitychange',()=>{ if (!document.hidden) schedule(); });
    const loadContours=()=>readContours(Number(document.querySelector('[data-hero-weight][aria-pressed="true"]')?.dataset.heroWeight||400));
    if (window.TsingPolarData) loadContours();
    else document.addEventListener('DOMContentLoaded',loadContours,{once:true});
    show(resting);refreshColors();resize();
  }

  window.TsingCharacterAtlas={mount};
})();
