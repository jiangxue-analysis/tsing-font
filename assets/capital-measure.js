(() => {
  'use strict';

  function mount() {
    const figure = document.querySelector('.capital-measure');
    const plot = figure?.querySelector('.measure-plot');
    const next = figure?.querySelector('.measure-next');
    const key = figure?.querySelector('.measure-key');
    const font = window.TsingPolarData;
    if (!plot || !next || !key || !font) return;

    const sets = ['IAW', 'COQ', 'TVY'];
    const fullScale = 1.5;
    const previewEvent = 'tsing:glyph-preview';
    let weight = Number(document.querySelector('[data-hero-weight][aria-pressed="true"]')?.dataset.heroWeight || 400);
    let setIndex = 0;
    let pinned = null, preview = null, hovered = null, focused = null;
    let lastPublished = null;

    const output = document.createElement('output');
    output.className = 'sr-only';
    output.setAttribute('aria-live', 'polite');
    output.setAttribute('aria-atomic', 'true');
    figure.append(output);

    const scale = document.createElement('span');
    scale.className = 'measure-scale';
    for (const tick of ['0', '1.5']) {
      const label = document.createElement('span');
      label.textContent = tick;
      scale.append(label);
    }
    key.firstElementChild.replaceWith(scale);
    key.setAttribute('aria-label', 'Advance width scale, zero to one and a half em');
    key.dataset.scaled = '';
    plot.setAttribute('role', 'group');
    plot.setAttribute('aria-label', 'Compare capital advance widths on the same scale');
    next.hidden = false;
    next.textContent = 'NEXT';

    function part(name) {
      const element = document.createElement('span');
      element.className = 'measure-' + name;
      element.setAttribute('aria-hidden', 'true');
      return element;
    }

    const rows = Array.from({length:3}, (_,index) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'measure-row';
      const glyph = part('glyph'), track = part('track'), value = part('reading');
      const strand = part('strand'), marker = part('marker');
      track.append(strand, marker);
      button.append(glyph,track,value);

      function inspectRow(event) {
        if (event.pointerType === 'touch' || hovered === index) return;
        hovered = index;
        publishInspection();
      }
      button.addEventListener('pointerenter', inspectRow);
      button.addEventListener('pointermove', inspectRow, {passive:true});
      button.addEventListener('pointerleave', () => { hovered = null; publishInspection(); });
      button.addEventListener('focus', () => { focused = index; publishInspection(); });
      button.addEventListener('blur', () => { focused = null; publishInspection(); });
      button.addEventListener('click', () => {
        const point = rows[index].point;
        preview = null;
        pinned = point;
        render();
        publish(point, true);
      });
      return {button,glyph,marker,value,point:null,weight:null};
    });
    plot.replaceChildren(...rows.map(row => row.button));
    plot.dataset.lines = '';

    function publish(point,commit=false) {
      if (point === lastPublished && !commit) return;
      lastPublished = point;
      document.dispatchEvent(new CustomEvent(previewEvent, {detail:{source:'measure',point,commit}}));
    }

    function updateFocus() {
      const current = hovered ?? (preview === null ? focused : null);
      const external = preview ?? pinned;
      const externalRow = external === null ? -1 : rows.findIndex(row => row.point === external);
      const active = current ?? (externalRow < 0 ? 2 : externalRow);
      rows.forEach((row,index) => {
        row.button.toggleAttribute('data-active', index === active);
        row.button.setAttribute('aria-pressed', String(pinned !== null && row.point === pinned));
      });
    }

    function publishInspection() {
      const i = hovered ?? focused;
      preview = i === null ? null : rows[i].point;
      render();
      publish(preview);
    }

    function render() {
      const capitals = new Map(font.list(weight).filter(g => g.group === 'upper').map(g => [g.point,g]));
      const points = Array.from(sets[setIndex], letter => letter.codePointAt(0));
      const inspect = preview ?? pinned;
      if (capitals.has(inspect) && !points.includes(inspect)) points[1] = inspect;
      plot.style.setProperty('--measure-weight', weight);

      rows.forEach((row,i) => {
        const glyph = capitals.get(points[i]);
        if (row.point === glyph.point && row.weight === weight) return;
        if (row.point !== null) row.button.dataset.turn = row.button.dataset.turn === 'a' ? 'b' : 'a';
        row.point = glyph.point;
        row.weight = weight;
        const em = glyph.advance.toFixed(3).replace(/(\.\d{2})0$/, '$1');
        row.button.dataset.advance = em;
        row.button.setAttribute('aria-label', 'Locate ' + glyph.char + ', advance width ' + em + ' em');
        row.glyph.textContent = glyph.char;
        row.value.textContent = em;
        row.marker.dataset.contours = Math.min(glyph.contours,3);
        plot.style.setProperty('--p' + i, (glyph.advance / fullScale * 100).toFixed(4) + '%');
      });
      next.setAttribute('aria-label', 'Show widths for ' + Array.from(sets[(setIndex+1)%sets.length]).join(', '));
      updateFocus();
    }

    next.addEventListener('click', () => {
      pinned = null; preview = null;
      setIndex = (setIndex+1)%sets.length;
      render();
      output.textContent = rows.map(r => r.glyph.textContent + ', ' + r.value.textContent + ' em').join('. ');
    });
    document.addEventListener(previewEvent, event => {
      const detail = event.detail;
      if (!detail || detail.source === 'measure') return;
      lastPublished = null;
      if (detail.point !== null) hovered = null;
      const point = Number.isInteger(detail.point) && detail.point >= 65 && detail.point <= 90 ? detail.point : null;
      if (detail.commit) { pinned = point; preview = null; }
      else preview = point;
      render();
    });

    for (const button of document.querySelectorAll('[data-hero-weight], [data-demo-weight]')) {
      button.addEventListener('click', () => {
        const value = Number(button.dataset.heroWeight || button.dataset.demoWeight);
        if (value === weight || !font.weights.includes(value)) return;
        weight = value;
        render();
      });
    }
    render();
  }

  if (document.readyState === 'complete') mount();
  else document.addEventListener('DOMContentLoaded', mount, {once:true});
})();
