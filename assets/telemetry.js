/* Advance widths in the 1000-unit em of the Tsing Text 1.010 Regular TTF. */
(() => {
  'use strict';
  const uppercase = [[250, 1], [1080, 1], [1200, 22], [1255, 1], [1380, 1]];
  const lowercase = [[320, 1], [416, 1], [496, 1], [644, 1], [664, 1], [684, 1],
    [884, 5], [904, 1], [924, 12], [1244, 1], [1284, 1]];
  const emUnits = 1000;
  const lettersPerSeries = 26;

  function groupWidths(source, binCount, size, binWidth) {
    const bins = Array(binCount).fill(0);
    // Multiply before dividing so exact bin boundaries stay in the upper bin.
    for (const [advance, frequency] of source) {
      const index = Math.floor(advance * size / (emUnits * binWidth));
      bins[index] += frequency;
    }
    return bins;
  }

  const plots = {
    width: {
      ticks: ['0', '0.8', '1.6 EM'],
      series: [
        { label: 'UPPERCASE', bins: groupWidths(uppercase, 16, 1, 0.1) },
        { label: 'LOWERCASE', bins: groupWidths(lowercase, 16, 1, 0.1) }
      ]
    },
    size: {
      ticks: ['0', '20', '40 PX'],
      series: [
        { label: '16 PX', bins: groupWidths(uppercase, 20, 16, 2) },
        { label: '24 PX', bins: groupWidths(uppercase, 20, 24, 2) }
      ]
    }
  };

  const charts = [...document.querySelectorAll('.about-charts canvas[data-chart]')]
    .map(canvas => ({ canvas, ctx: canvas.getContext('2d'), plot: plots[canvas.dataset.chart] }))
    .filter(chart => chart.ctx && chart.plot);
  if (!charts.length) return;

  function draw({ canvas, ctx, plot }, colors) {
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    if (!width || !height) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const pixelWidth = Math.round(width * dpr);
    const pixelHeight = Math.round(height * dpr);
    if (canvas.width !== pixelWidth || canvas.height !== pixelHeight) {
      canvas.width = pixelWidth;
      canvas.height = pixelHeight;
    }
    ctx.setTransform(pixelWidth / width, 0, 0, pixelHeight / height, 0, 0);
    ctx.clearRect(0, 0, width, height);
    ctx.font = '500 9px "Tsing Text", sans-serif';

    const left = 1;
    const right = width - 1;
    const span = right - left;
    const rowHeight = (height - 18) / 2;
    plot.series.forEach(({ label, bins }, row) => {
      const top = row * rowHeight;
      const baseline = Math.round(top + rowHeight - 3);
      const barHeight = Math.max(1, baseline - top - 15);
      const step = span / bins.length;
      const gap = Math.min(3, step * 0.16);
      ctx.fillStyle = colors.line;
      ctx.fillRect(left, baseline, span, 1);
      ctx.fillStyle = row === 0 ? colors.primary : colors.secondary;
      ctx.textAlign = 'left';
      ctx.fillText(label, left, top + 10);
      bins.forEach((count, index) => {
        if (!count) return;
        const h = barHeight * count / lettersPerSeries;
        ctx.fillRect(left + index * step + gap / 2, baseline - h, step - gap, h);
      });
      ctx.fillStyle = colors.text;
      ctx.textAlign = 'right';
      ctx.fillText('MAX ' + Math.max(...bins), right, top + 10);
    });

    ctx.fillStyle = colors.text;
    plot.ticks.forEach((value, index) => {
      const x = left + span * index / 2;
      ctx.textAlign = ['left', 'center', 'right'][index];
      ctx.fillRect(Math.min(right - 1, x), height - 20, 1, 4);
      ctx.fillText(value, x, height - 2);
    });
  }

  let frame = 0;
  function redraw() {
    if (frame) return;
    frame = requestAnimationFrame(() => {
      frame = 0;
      const css = getComputedStyle(document.documentElement);
      const colors = {
        primary: css.getPropertyValue('--accent').trim(),
        secondary: css.getPropertyValue('--ink').trim(),
        text: css.getPropertyValue('--muted').trim(),
        line: css.getPropertyValue('--line').trim()
      };
      charts.forEach(chart => draw(chart, colors));
    });
  }

  const resize = new ResizeObserver(redraw);
  charts.forEach(({ canvas }) => resize.observe(canvas));
  new MutationObserver(redraw).observe(document.documentElement, {
    attributes: true, attributeFilter: ['data-scheme', 'data-theme']
  });
  window.addEventListener('resize', redraw);
  document.fonts?.load('500 9px "Tsing Text"', '0123456789').then(redraw, redraw);
  redraw();
})();
