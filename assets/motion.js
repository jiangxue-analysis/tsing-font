/* Progressive motion for Tsing. The type itself is never scaled or split. */
(() => {
  'use strict';

  const root = document.documentElement;
  const gsap = window.gsap;
  const ScrollTrigger = window.ScrollTrigger;

  if (!gsap || !ScrollTrigger) {
    root.dataset.motion = 'unavailable';
    return;
  }

  async function fontsSettled() {
    if (!document.fonts) return;
    let timeout;
    await Promise.race([
      document.fonts.ready.catch(() => {}),
      new Promise((resolve) => { timeout = window.setTimeout(resolve, 800); })
    ]);
    window.clearTimeout(timeout);
  }

  async function initialize() {
    await fontsSettled();
    let media;
    let disposeActive = () => {};

    try {
      gsap.registerPlugin(ScrollTrigger);
      media = gsap.matchMedia();
      media.add({
        reduced: '(prefers-reduced-motion: reduce)',
        standard: '(prefers-reduced-motion: no-preference)'
      }, (context) => {
        root.dataset.motion = context.conditions.reduced ? 'reduced' : 'gsap';
        root.dataset.motionState = 'ready';
        if (context.conditions.reduced) return;

        const removals = [];
        const entrances = new Map();
        const replayButton = document.getElementById('replay-motion');
        let disposed = false;
        let ready = false;
        let refreshTimer;
        let sampleTween;
        let layoutObserver;

        // Install cleanup before any animation or listener can fail partway
        // through setup. Both the media context and error fallback use it.
        function dispose() {
          if (disposed) return;
          disposed = true;
          window.clearTimeout(refreshTimer);
          for (const remove of removals) remove();
          if (layoutObserver) layoutObserver.disconnect();
          if (replayButton) replayButton.hidden = true;
          entrances.clear();
        }
        disposeActive = dispose;

        function listen(target, event, callback, options) {
          if (!target) return;
          target.addEventListener(event, callback, options);
          removals.push(() => target.removeEventListener(event, callback, options));
        }

        function refreshLayout() {
          window.clearTimeout(refreshTimer);
          refreshTimer = window.setTimeout(() => {
            // Safe refresh defers measurement until native scrolling stops.
            // A forced refresh temporarily resets scroll offsets and can
            // interrupt an anchor's smooth scroll after a resize/font load.
            if (!disposed) ScrollTrigger.refresh(true);
          }, 140);
        }

        const hero = document.querySelector('.hero');
        const word = document.querySelector('.hero-word');
        const scan = document.querySelector('.hero-scan');
        const frame = document.querySelector('.hero-frame');
        const sample = document.getElementById('live-sample');
        const heroDetails = gsap.utils.toArray('.hero-topline > span, .hero-coordinate, .hero-bottom > *, .type-facts > div');

        function inView(element) {
          const box = element.getBoundingClientRect();
          return box.top < window.innerHeight * 0.94 && box.bottom > 0;
        }

        function hasFocus(element) {
          const active = document.activeElement;
          return active && active !== document.body && active !== replayButton && element.contains(active);
        }

        function playEntrance(element, force = false) {
          const entry = entrances.get(element);
          if (!entry || hasFocus(element) || (!force && entry.timeline.isActive())) return;
          // The whole text line moves together. No glyph width/height or
          // letter spacing is animated, so the font stays true to its design.
          if (sampleTween && element.contains(sample)) sampleTween.progress(1);
          entry.timeline.invalidate().restart();
        }

        function registerEntrance(element, timeline, triggerElement = element) {
          entrances.set(element, { timeline });
          ScrollTrigger.create({
            trigger: triggerElement,
            start: 'top 92%',
            end: 'bottom 8%',
            onEnter: () => { if (ready) playEntrance(element); },
            onEnterBack: () => { if (ready) playEntrance(element); }
          });
        }

        if (hero && word) {
          const intro = gsap.timeline({ paused: true, defaults: { ease: 'power3.out', immediateRender: false } });
          intro.fromTo(word, {
            y: 28,
            clipPath: 'inset(0 100% 0 0)'
          }, {
            y: 0,
            clipPath: 'inset(0 0 0% 0)',
            duration: 1.35,
            clearProps: 'transform,clipPath'
          }, 0);

          if (scan && frame) {
            intro.fromTo(scan, { x: 0, opacity: 0.95 }, {
              x: () => frame.clientWidth,
              opacity: 0.95,
              ease: 'power3.out',
              duration: 1.35
            }, 0).to(scan, { opacity: 0, duration: 0.22 }, 1.2);
          }

          intro.fromTo(heroDetails, { y: 24, opacity: 0.18 }, {
            y: 0,
            opacity: 1,
            duration: 0.85,
            stagger: 0.065,
            clearProps: 'transform,opacity'
          }, 0.24);
          registerEntrance(hero, intro, frame || word);
        }

        const revealTargets = gsap.utils.toArray('.section-heading, .try-panel, .character-sheet, .usage-grid, .download-inner');
        for (const element of revealTargets) {
          const timeline = gsap.timeline({ paused: true, defaults: { ease: 'power3.out', immediateRender: false } });
          // Keep controls and the replay button stationary. The heading and
          // sample form distinct layers instead of fading a whole page at once.
          let parts;
          if (element.matches('.section-heading')) parts = element.querySelectorAll('.section-index, h2, p');
          else if (element.matches('.try-panel')) parts = element.querySelectorAll('.try-controls, .live-sample, .stage-bottom');
          else parts = element.children;
          timeline.fromTo(parts, { y: 28, opacity: 0.12 }, {
            y: 0,
            opacity: 1,
            duration: 0.88,
            stagger: 0.12,
            clearProps: 'transform,opacity'
          });
          registerEntrance(element, timeline);
        }

        function finishContaining(target) {
          if (!(target instanceof Element)) return;
          if (target === replayButton) return;
          for (const [element, entry] of entrances) {
            if (element === target || element.contains(target) || target.contains(element)) {
              entry.timeline.progress(1).pause();
            }
          }
        }

        // Keyboard use is immediate; pointer/hash navigation can still show a
        // short entrance. Offscreen anchors wait for their ScrollTrigger.
        listen(document, 'focusin', (event) => finishContaining(event.target));
        function revealHash() {
          let id;
          try { id = decodeURIComponent(window.location.hash.slice(1)); } catch (_) { return; }
          const target = id === 'main' ? hero : document.getElementById(id);
          if (!target) return;
          for (const element of entrances.keys()) {
            if ((target === element || target.contains(element)) && inView(element)) playEntrance(element);
          }
        }
        listen(window, 'hashchange', revealHash);
        listen(replayButton, 'click', () => {
          const section = replayButton.closest('section');
          for (const element of entrances.keys()) {
            if (section && section.contains(element) && inView(element)) playEntrance(element, true);
          }
        });

        context.add('arrowFeedback', (arrow, active) => {
          const diagonal = arrow.textContent.trim() === '↗';
          const upward = arrow.textContent.trim() === '↑';
          gsap.to(arrow, {
            x: active && diagonal ? 3 : 0,
            y: active ? (diagonal || upward ? -3 : 3) : 0,
            duration: active ? 0.2 : 0.3,
            ease: 'power2.out',
            overwrite: true
          });
        });

        for (const arrow of document.querySelectorAll('a [aria-hidden="true"], button [aria-hidden="true"]')) {
          if (!['↗', '↓', '↑'].includes(arrow.textContent.trim())) continue;
          const control = arrow.closest('a, button');
          gsap.set(arrow, { display: 'inline-block' });
          listen(control, 'pointerenter', (event) => {
            if (event.pointerType !== 'touch') context.arrowFeedback(arrow, true);
          });
          listen(control, 'pointerleave', () => context.arrowFeedback(arrow, control.matches(':focus-visible')));
          listen(control, 'focus', () => context.arrowFeedback(arrow, true));
          listen(control, 'blur', () => context.arrowFeedback(arrow, false));
        }

        context.add('sampleEntrance', () => {
          if (!sample) return;
          if (sampleTween) sampleTween.kill();
          sampleTween = gsap.fromTo(sample, { y: 20, opacity: 0.16 }, {
            y: 0,
            opacity: 1,
            duration: 0.62,
            ease: 'power2.out',
            clearProps: 'transform,opacity'
          });
          refreshLayout();
        });
        listen(document, 'click', (event) => {
          if (!(event.target instanceof Element)) return;
          // site.js updates the sample first; animate its whole line afterwards.
          if (event.target.closest('[data-sample], #reset-sample')) context.sampleEntrance();
        });
        listen(document.getElementById('sample-input'), 'input', () => {
          // No animated typing, including when a preset is still settling.
          finishContaining(document.getElementById('sample-input'));
          if (sampleTween) sampleTween.progress(1);
        });
        for (const detail of document.querySelectorAll('.character-sheet')) listen(detail, 'toggle', refreshLayout);
        if (document.fonts) listen(document.fonts, 'loadingdone', refreshLayout);
        listen(window, 'resize', refreshLayout, { passive: true });

        // Font loads, text wrapping, and expanding character sheets move later
        // sections. Observe layout only; transforms do not cause a refresh loop.
        if ('ResizeObserver' in window) {
          let lastSize = '';
          layoutObserver = new ResizeObserver((entries) => {
            const box = entries[0].contentRect;
            const size = `${Math.round(box.width)}:${Math.round(box.height)}`;
            if (size !== lastSize) { lastSize = size; refreshLayout(); }
          });
          layoutObserver.observe(document.body);
        }
        ready = true;
        if (replayButton) replayButton.hidden = false;
        // A direct #try visit deserves the same introduction as scrolling to
        // it. Startup content stays readable until this short animation begins.
        for (const element of entrances.keys()) {
          if (inView(element)) playEntrance(element);
        }
        refreshLayout();

        // matchMedia reverts every GSAP style/tween on preference changes;
        // remove our listeners and observers alongside that automatic cleanup.
        return dispose;
      });
    } catch (error) {
      disposeActive();
      if (media) media.revert();
      root.dataset.motion = 'unavailable';
      root.dataset.motionState = 'static';
      // Fonts, controls, downloads, and readable content remain functional.
      console.warn('Tsing motion is unavailable; showing the static page.', error);
    }
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', initialize, { once: true });
  else initialize();
})();
